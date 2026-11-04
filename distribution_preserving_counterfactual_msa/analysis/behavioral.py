"""Behavioral validation (P25): CMC against corruption sensitivity, as pre-registered in analysis/GATE_CRITERIA.md,
section "G5 (P25)".

For an intervention I (P19) and a corruption severity s (P24), on the same test rows, frozen model and loss:
- pooled       rho(I, s)   = Spearman correlation between CMC_m(x; I) and CS_m(x; s) over the 3n (row, modality) pairs
- per modality rho_m(I, s) = the same over the n rows of modality m
- Kendall tau-b likewise (reported alongside; G5 uses Spearman)
Signed values, as defined: no absolute value and no normalization. Ties get average ranks.

Uncertainty: a cluster bootstrap by test row. A resampled row brings all three of its (row, modality) pairs, and the
same resamples serve every intervention, severity and statistic, so every difference is paired. A resample in which
a correlation is undefined (one input constant) is left out of that statistic's interval and counted.
This is behavioral validation, an agreement diagnostic, not a causal effect (SR4).
"""
from __future__ import annotations

import warnings
from typing import Any

import numpy as np
from scipy.stats import kendalltau, rankdata

from analysis.cmc import MODALITIES
from analysis.semantic import significance

STATS = ("spearman", "kendall")
SCOPES = ("pooled",) + MODALITIES


def matrix(c: dict[str, np.ndarray]) -> np.ndarray:
    """(n, 3) per-row values in MODALITIES order (CMC of one intervention or CS of one severity)."""
    return np.column_stack([np.asarray(c[m], dtype=np.float64) for m in MODALITIES])


def spearman(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Spearman rho along the last axis (Pearson correlation of the average ranks); NaN where an input is constant."""
    rx, ry = rankdata(x, axis=-1), rankdata(y, axis=-1)
    rx, ry = rx - rx.mean(axis=-1, keepdims=True), ry - ry.mean(axis=-1, keepdims=True)
    den = np.sqrt((rx ** 2).sum(axis=-1) * (ry ** 2).sum(axis=-1))
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(den > 0, (rx * ry).sum(axis=-1) / np.where(den > 0, den, 1.0), np.nan)


def kendall(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Kendall tau-b along the last axis; NaN where an input is constant."""
    x, y = np.atleast_2d(x), np.atleast_2d(y)
    out = np.empty(x.shape[0])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for i in range(x.shape[0]):
            out[i] = np.nan if np.ptp(x[i]) == 0 or np.ptp(y[i]) == 0 else kendalltau(x[i], y[i]).statistic
    return out


CORR = {"spearman": spearman, "kendall": kendall}


def scope_values(a: np.ndarray, scope: str, rows: np.ndarray | None = None) -> np.ndarray:
    """The values one correlation runs over: all (row, modality) pairs for 'pooled', one column otherwise. With rows
    (resamples, n), one such vector per resample, each resampled row bringing its three pairs (cluster bootstrap)."""
    v = a if rows is None else a[rows]                     # (n, 3) or (resamples, n, 3)
    if scope == "pooled":
        return v.reshape(v.shape[:-2] + (-1,))
    return v[..., MODALITIES.index(scope)]


def interval(draws: np.ndarray) -> tuple[list[float], int]:
    """95% percentile interval over the defined draws, and the number of undefined draws left out."""
    d = np.asarray(draws, dtype=np.float64)
    ok = np.isfinite(d)
    if not ok.any():
        return [float("nan"), float("nan")], int((~ok).sum())
    return [float(np.percentile(d[ok], 2.5)), float(np.percentile(d[ok], 97.5))], int((~ok).sum())


def correlation(a: np.ndarray, b: np.ndarray, boot: np.ndarray, stat: str, scope: str) -> dict[str, Any]:
    """Correlation of two (n, 3) per-row arrays over one scope, with its cluster-bootstrap interval and draws."""
    f = CORR[stat]
    est = float(f(scope_values(a, scope)[None, :], scope_values(b, scope)[None, :])[0])
    draws = f(scope_values(a, scope, boot), scope_values(b, scope, boot))
    c, undefined = interval(draws)
    return {"estimate": est, "ci": c, "undefined_resamples": undefined, "pairs": int(scope_values(a, scope).size),
            "draws": draws}


def difference(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    """a - b of two correlations on the same resamples (paired); significance from the 95% CI against 0. A resample
    in which either correlation is undefined is left out."""
    c, undefined = interval(np.asarray(a["draws"]) - np.asarray(b["draws"]))
    d = a["estimate"] - b["estimate"]
    return {"difference": float(d), "ci": c, "undefined_resamples": undefined,
            "result": significance(c) if np.isfinite(c).all() else "undefined"}


def g5(proposed: dict[str, dict[str, Any]], deltas: dict[str, dict[str, dict[str, Any]]],
       guard: dict[str, dict[str, dict[str, Any]]] | None = None) -> str:
    """Gate G5 (GATE_CRITERIA.md). proposed: severity -> correlation of the proposed intervention; deltas: severity ->
    intervention -> difference proposed - intervention; guard: modality -> intervention -> within-modality difference
    at the medium severity (condition (c)), or None to apply (a) and (b) only (the descriptive within-modality
    recomputation).

    PASS:  at every severity (a) the proposed CI lies entirely above 0 and (b) every difference is significantly > 0,
           and (c) no guard difference is significantly < 0.
    FAIL:  at any severity the proposed CI does not lie entirely above 0, or any difference is significantly < 0.
    NEEDS-JUDGEMENT otherwise, including an undefined primary statistic."""
    results = [d["result"] for ds in deltas.values() for d in ds.values()]
    finite = {s: bool(np.isfinite(p["estimate"]) and np.isfinite(p["ci"]).all()) for s, p in proposed.items()}
    if any(finite[s] and p["ci"][0] <= 0 for s, p in proposed.items()) or "lower" in results:
        return "FAIL"
    if not all(finite.values()) or any(r != "higher" for r in results):
        return "NEEDS-JUDGEMENT"
    if guard is not None and any(d["result"] in ("lower", "undefined") for ds in guard.values() for d in ds.values()):
        return "NEEDS-JUDGEMENT"
    return "PASS"
