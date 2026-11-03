"""Counterfactual Modality Contribution (CMC) and its normalization, as pre-registered in analysis/CMC_SPEC.md (P19).

For a test row x, a target modality m and an intervention (zero, mean, noise, proposed or random replacement):
- loss            L(y, yhat) = |clip(yhat, -1, 1) - clip(y, -1, 1)|   (per-row evaluation MAE, MMSA convention)
- CMC_m(x)        L(y, yhat_CF,m) - L(y, yhat)                        (> 0: the intervention increased the error)
- normalized      C_m(x) = |CMC_m(x)| / sum_k |CMC_k(x)|              (NaN when the sum is 0)

CMC is a counterfactual contribution estimate, not a causal effect (SR4). P19 stores per-sample predictions only
(results/p19_compute_cmc/predictions.csv); labels are never stored, so P20, P23 and P25 recompute CMC with `load`.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from analysis.semantic import ci, significance
from common.paths import PROJECT_ROOT

MODALITIES = ("text", "audio", "visual")
CONDITIONS = ("zero", "mean", "noise_mild", "noise_medium", "noise_severe", "proposed", "random")
PREDICTIONS = PROJECT_ROOT / "results/p19_compute_cmc/predictions.csv"


def loss(pred: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Per-row absolute error with predictions and labels clipped to [-1, 1]."""
    return np.abs(np.clip(np.asarray(pred, dtype=np.float64), -1, 1) - np.clip(np.asarray(y, dtype=np.float64), -1, 1))


def cmc(pred_cf: np.ndarray, pred_orig: np.ndarray, y: np.ndarray) -> np.ndarray:
    """CMC_m per row: L(y, yhat_CF,m) - L(y, yhat)."""
    return loss(pred_cf, y) - loss(pred_orig, y)


def normalized(c: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """C_m = |CMC_m| / sum_k |CMC_k| per row, over the three modalities of one intervention; NaN where the sum is 0."""
    a = {m: np.abs(np.asarray(c[m], dtype=np.float64)) for m in MODALITIES}
    total = a["text"] + a["audio"] + a["visual"]
    defined = total > 0
    return {m: np.where(defined, a[m] / np.where(defined, total, 1.0), np.nan) for m in MODALITIES}


def estimate(values: np.ndarray, boot: np.ndarray) -> dict[str, Any]:
    """Mean over rows with a 95% percentile bootstrap CI; NaN rows are left out, inside every resample too."""
    v = np.asarray(values, dtype=np.float64)
    draws = np.nanmean(v[boot], axis=1)
    return {"estimate": float(np.nanmean(v)), "ci": ci(draws), "rows": int(np.isfinite(v).sum()), "draws": draws}


def paired(a: np.ndarray, b: np.ndarray, boot: np.ndarray) -> dict[str, Any]:
    """Mean of a - b over the same rows, with the paired bootstrap CI and its significance (CI vs 0)."""
    d = np.asarray(a, dtype=np.float64) - np.asarray(b, dtype=np.float64)
    c = ci(d[boot].mean(axis=1))
    return {"difference": float(d.mean()), "ci": c, "result": significance(c)}


def sign_shares(c: np.ndarray) -> dict[str, float]:
    """Share of rows with CMC > 0, < 0 and exactly 0."""
    c = np.asarray(c, dtype=np.float64)
    return {"positive": float((c > 0).mean()), "negative": float((c < 0).mean()), "zero": float((c == 0).mean())}


def per_sample(pred: pd.DataFrame, y: pd.Series, seed: int) -> tuple[np.ndarray, dict[str, dict[str, np.ndarray]],
                                                                     dict[str, dict[str, np.ndarray]]]:
    """Per-row CMC and normalized C of frozen model `seed` from a predictions table (P19 layout: id, model_seed,
    modality, condition, pred). y holds the multimodal labels indexed by id. Returns the test ids (file order) and
    dicts condition -> modality -> array, in that id order."""
    p = pred[pred["model_seed"] == seed]
    orig = p[p["condition"] == "original"].set_index("id")["pred"]
    ids = orig.index.to_numpy()
    yv = y.loc[ids].to_numpy(dtype=np.float64)
    out: dict[str, dict[str, np.ndarray]] = {}
    for cond in CONDITIONS:
        sel = p[p["condition"] == cond]
        out[cond] = {m: cmc(sel[sel["modality"] == m].set_index("id")["pred"].loc[ids].to_numpy(), orig.to_numpy(), yv)
                     for m in MODALITIES}
    return ids, out, {cond: normalized(out[cond]) for cond in CONDITIONS}


def load(seed: int = 0, path: Path = PREDICTIONS) -> tuple[np.ndarray, dict[str, dict[str, np.ndarray]],
                                                            dict[str, dict[str, np.ndarray]]]:
    """Per-row CMC and normalized C for frozen model `seed`, recomputed from P19's predictions and the released labels."""
    from common import features as F

    manifest = F.load_manifest()
    y = pd.Series(F.load_labels(manifest)["M"].to_numpy(), index=manifest["id"])
    pred = pd.read_csv(path, dtype={"id": str})
    return per_sample(pred, y, seed)
