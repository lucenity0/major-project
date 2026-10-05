"""Distribution-preserving counterfactual replacement (P14), as specified in interventions/CANDIDATE_SPEC.md.

For an original sample x and a target modality m, the counterfactual replaces the raw pooled representation r_m(x)
with r_m(c) of a naturally occurring TRAINING sample c. Candidate selection uses only:
- training-sample labels (CH-SIMS unimodal annotations as semantic supervision, SR5),
- metadata of the original (source video id, token count, clip duration, degenerate-visual flag), and
- frozen train-only probe predictions of the original's unimodal sentiment attributes.
It never reads the original's own labels, so validation/test labels cannot leak into selection (SR2).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from sklearn.linear_model import Ridge

MODALITIES = ("text", "audio", "visual")
LABEL_KEY = {"text": "T", "audio": "A", "visual": "V"}
STAGES = ("S1_same_video", "S2_cross_video", "S3_same_video_no_nontarget_match", "S4_cross_video_no_nontarget_match",
          "S5_relaxed_nuisance")


def fit_probe(z_train: np.ndarray, y_train: np.ndarray, z_valid: np.ndarray, y_valid: np.ndarray,
              alphas: list[float]) -> tuple[Ridge, dict[str, Any]]:
    """Ridge probe z_m -> unimodal label; alpha chosen on validation MSE (train/validation only)."""
    scores = {}
    for a in alphas:
        model = Ridge(alpha=a).fit(z_train, y_train)
        scores[a] = float(np.mean((model.predict(z_valid) - y_valid) ** 2))
    best = min(alphas, key=lambda a: (scores[a], a))
    model = Ridge(alpha=best).fit(z_train, y_train)
    pv = model.predict(z_valid)
    return model, {"alpha": best, "valid_mse": scores, "valid_pearson": float(np.corrcoef(pv, y_valid)[0, 1])}


@dataclass
class Pool:
    """The candidate pool: usable training rows only."""
    index: np.ndarray            # row indices into the full arrays
    video: np.ndarray            # source video id per pool row
    labels: dict[str, np.ndarray]  # "T", "A", "V" training labels per pool row
    tokens: np.ndarray
    duration: np.ndarray
    degenerate: np.ndarray       # visual_degenerate flag


class CandidateSelector:
    def __init__(self, z: dict[str, np.ndarray], pool: Pool, sigma: dict[str, float], delta: float, epsilon: float,
                 ratio_bounds: tuple[float, float] = (0.5, 2.0)) -> None:
        self.z, self.pool, self.sigma = z, pool, sigma
        self.delta, self.epsilon = delta, epsilon
        self.lo, self.hi = ratio_bounds
        self.pool_z = {m: np.asarray(z[m][pool.index], dtype=np.float64) for m in MODALITIES}

    def select(self, row: int, modality: str, video: str, tokens: int, duration: float,
               predicted: dict[str, float], exclude: set[int]) -> dict[str, Any]:
        """Choose the counterfactual candidate for original `row` (an index into the full arrays).

        predicted: frozen-probe estimates of the original's T/A/V attributes (never its labels).
        exclude: full-array row indices that may not be chosen (the original itself and identical duplicates).
        """
        p = self.pool
        key = LABEL_KEY[modality]
        s_m = predicted[key]
        direction = -1.0 if s_m > 0 else 1.0  # flip to the opposite side of the estimated attribute (0 -> +1)
        attribute = p.labels[key] * direction >= self.delta - 1e-9                      # H2
        if modality == "text":                                                          # H3
            nuisance = (p.tokens >= self.lo * tokens) & (p.tokens <= self.hi * tokens)
        else:
            nuisance = (p.duration >= self.lo * duration) & (p.duration <= self.hi * duration)
            if modality == "visual":
                nuisance &= p.degenerate == 0
        nontarget = np.ones(len(p.index), dtype=bool)                                   # H4
        for k in ("T", "A", "V"):
            if k != key:
                nontarget &= np.abs(p.labels[k] - predicted[k]) <= self.epsilon + 1e-9
        same_video = p.video == video
        allowed = ~np.isin(p.index, list(exclude))
        stages = [
            (STAGES[0], allowed & attribute & nuisance & nontarget & same_video),
            (STAGES[1], allowed & attribute & nuisance & nontarget),
            (STAGES[2], allowed & attribute & nuisance & same_video),
            (STAGES[3], allowed & attribute & nuisance),
            (STAGES[4], allowed & attribute),
        ]
        zx = np.asarray(self.z[modality][row], dtype=np.float64)
        for name, mask in stages:
            if mask.any():
                cand = np.flatnonzero(mask)
                d = np.linalg.norm(self.pool_z[modality][cand] - zx, axis=1)
                best = cand[np.lexsort((p.index[cand], d))[0]]  # nearest; ties -> lowest row index
                dist = float(np.linalg.norm(self.pool_z[modality][best] - zx))
                return {"candidate_row": int(p.index[best]), "stage": name, "distance": dist,
                        "matching_score": float(np.exp(-dist ** 2 / (2 * self.sigma[modality] ** 2))),
                        "weak_match": dist > self.sigma[modality], "direction": direction,
                        "n_eligible": int(mask.sum())}
        return {"candidate_row": None, "stage": "none", "distance": float("nan"), "matching_score": float("nan"),
                "weak_match": True, "direction": direction, "n_eligible": 0}
