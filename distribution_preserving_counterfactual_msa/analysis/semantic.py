"""Semantic-minimality metrics and Gate G2, as pre-registered in analysis/GATE_CRITERIA.md (the G2 section written in
P14 and the "P17 reporting" section). CH-SIMS unimodal labels are semantic supervision, not causal ground truth (SR5).

For target modality m, an original x and its replacement c (proposed or random), per row:
- target change      |l_m(c) - l_m(x)|
- drift to k != m    |l_k(c) - l_k(x)|
- sign flip          sign(l_m(c)) != sign(l_m(x))   (P14's "true flip rate"; sign(0) = 0)

TargetChange_m and Drift_{m,k} are the means of these over rows. G2 compares them through paired bootstrap
differences (the same resampled rows for every quantity).
"""
from __future__ import annotations

from typing import Any

import numpy as np

LABEL_KEY = {"text": "T", "audio": "A", "visual": "V"}


def abs_change(lx: np.ndarray, lc: np.ndarray) -> np.ndarray:
    """|l(c) - l(x)| per row."""
    return np.abs(np.asarray(lc, dtype=np.float64) - np.asarray(lx, dtype=np.float64))


def sign_flip(lx: np.ndarray, lc: np.ndarray) -> np.ndarray:
    """sign(l(c)) != sign(l(x)) per row, with sign(0) = 0 (an original labelled 0 flips whenever l(c) != 0)."""
    return np.sign(np.asarray(lc, dtype=np.float64)) != np.sign(np.asarray(lx, dtype=np.float64))


def ci(draws: np.ndarray) -> list[float]:
    """95% percentile interval of bootstrap draws."""
    return [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))]


def significance(c: list[float]) -> str:
    """'lower' / 'higher' when the 95% CI of a paired difference lies entirely below / above 0 (GATE_CRITERIA)."""
    return "lower" if c[1] < 0 else "higher" if c[0] > 0 else "not significant"


def estimate(values: np.ndarray, boot: np.ndarray) -> dict[str, Any]:
    """Mean of per-row values with its bootstrap draws; boot holds row positions into `values`."""
    v = np.asarray(values, dtype=np.float64)
    draws = v[boot].mean(axis=1)
    return {"estimate": float(v.mean()), "ci": ci(draws), "draws": draws}


def rate_where(flag: np.ndarray, where: np.ndarray, boot: np.ndarray) -> dict[str, Any]:
    """Share of `flag` among the rows with `where`, re-counted inside every resample."""
    f, w = np.asarray(flag, dtype=np.float64), np.asarray(where, dtype=np.float64)
    draws = (f * w)[boot].sum(axis=1) / np.maximum(w[boot].sum(axis=1), 1)
    return {"estimate": float(f[w > 0].mean()) if w.any() else float("nan"), "ci": ci(draws), "rows": int(w.sum())}


def per_row(lx: dict[str, np.ndarray], lc: dict[str, np.ndarray], m: str) -> dict[str, Any]:
    """Per-row target change, drift to every k != m, and sign flip, for target m. lx / lc map 'T'/'A'/'V' to the
    labels of the originals and of their replacements (same row order)."""
    t = LABEL_KEY[m]
    return {"target_change": abs_change(lx[t], lc[t]),
            "drift": {k: abs_change(lx[LABEL_KEY[k]], lc[LABEL_KEY[k]]) for k in LABEL_KEY if k != m},
            "flip": sign_flip(lx[t], lc[t]), "original_zero": np.asarray(lx[t]) == 0}


def g2_conditions(proposed: dict[str, Any], random: dict[str, Any], m: str, boot: np.ndarray) -> list[dict[str, Any]]:
    """The five paired G2 conditions of target m: (a) target change above random, (b) each drift below random,
    (c) target change above each drift. `required` is the significant direction G2 needs; the opposite direction is
    a FAIL condition."""
    def diff(a: np.ndarray, b: np.ndarray, cond: str, k: str | None, required: str) -> dict[str, Any]:
        d = np.asarray(a, dtype=np.float64) - np.asarray(b, dtype=np.float64)
        c = ci(d[boot].mean(axis=1))
        res = significance(c)
        return {"target": m, "condition": cond, "k": k, "difference": float(d.mean()), "ci": c, "result": res,
                "required": required, "holds": res == required,
                "opposite": res == ("lower" if required == "higher" else "higher")}

    out = [diff(proposed["target_change"], random["target_change"], "a", None, "higher")]
    for k in proposed["drift"]:
        out.append(diff(proposed["drift"][k], random["drift"][k], "b", k, "lower"))
    for k in proposed["drift"]:
        out.append(diff(proposed["target_change"], proposed["drift"][k], "c", k, "higher"))
    return out


def g2_outcome(conditions: list[dict[str, Any]]) -> dict[str, Any]:
    """Gate G2 exactly as pre-registered: PASS when every condition of every target holds; FAIL when any condition
    is significant in the opposite direction; NEEDS-JUDGEMENT otherwise."""
    holds = sum(c["holds"] for c in conditions)
    opposite = sum(c["opposite"] for c in conditions)
    outcome = "FAIL" if opposite else "PASS" if holds == len(conditions) else "NEEDS-JUDGEMENT"
    return {"outcome": outcome, "conditions": len(conditions), "holding": holds, "opposite": opposite,
            "failing_conditions": [f"{c['target']} ({c['condition']}){'' if c['k'] is None else ' k=' + c['k']}"
                                   for c in conditions if c["opposite"]],
            "not_holding": [f"{c['target']} ({c['condition']}){'' if c['k'] is None else ' k=' + c['k']}"
                            for c in conditions if not c["holds"]]}
