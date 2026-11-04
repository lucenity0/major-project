"""p-values, multiplicity adjustment and effect sizes for the pre-registered comparisons (P27), as defined in
analysis/STATISTICAL_ANALYSIS_PLAN.md.

Every function works on bootstrap draws that the owning prompt's own resamples produced, so a p-value or effect-size
interval is always paired with the published CI. Gate outcomes are never re-judged here: the gate rules use the CI,
and p-values are reported next to them.
"""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np

ALPHA = 0.05


def interval(draws: np.ndarray) -> tuple[list[float], int]:
    """95% percentile interval over the finite draws, and the number of non-finite draws left out."""
    d = np.asarray(draws, dtype=np.float64)
    ok = np.isfinite(d)
    if not ok.any():
        return [float("nan"), float("nan")], int((~ok).sum())
    return [float(np.percentile(d[ok], 2.5)), float(np.percentile(d[ok], 97.5))], int((~ok).sum())


def bootstrap_p(draws: np.ndarray, null: float = 0.0) -> tuple[float, int]:
    """Two-sided percentile-bootstrap p-value (inversion of the percentile interval, add-one correction):
    p = min(1, 2 * min(1 + #{d <= null}, 1 + #{d >= null}) / (B + 1)), B = the number of finite draws.
    Returns (p, B). The smallest attainable p is 2 / (B + 1)."""
    d = np.asarray(draws, dtype=np.float64)
    d = d[np.isfinite(d)]
    b = d.size
    if b == 0:
        return float("nan"), 0
    tail = min(1 + int((d <= null).sum()), 1 + int((d >= null).sum()))
    return float(min(1.0, 2.0 * tail / (b + 1))), b


def holm(p: Sequence[float]) -> list[float]:
    """Holm-Bonferroni step-down adjusted p-values (monotone, capped at 1), in the input order. NaN stays NaN and does
    not count towards the family size."""
    p = np.asarray(p, dtype=np.float64)
    out = np.full(p.shape, np.nan)
    idx = np.flatnonzero(np.isfinite(p))
    m = idx.size
    running = 0.0
    for rank, i in enumerate(idx[np.argsort(p[idx], kind="stable")]):
        running = max(running, min(1.0, (m - rank) * p[i]))
        out[i] = running
    return out.tolist()


def ci_result(ci: Sequence[float], null: float = 0.0) -> str:
    """The gate rules' significance: 'higher' / 'lower' when the 95% CI lies entirely above / below the null value."""
    lo, hi = ci
    return "higher" if lo > null else "lower" if hi < null else "not significant"


def p_result(estimate: float, p: float, null: float = 0.0, alpha: float = ALPHA) -> str:
    """Significance from a p-value: 'higher' / 'lower' (the direction of estimate - null) when p < alpha."""
    if not np.isfinite(p) or p >= alpha or estimate == null:
        return "not significant"
    return "higher" if estimate > null else "lower"


def dz(d: np.ndarray) -> float:
    """Standardized paired difference d_z = mean(d) / SD(d) (ddof = 1) over the finite per-row differences."""
    d = np.asarray(d, dtype=np.float64)
    d = d[np.isfinite(d)]
    sd = d.std(ddof=1) if d.size > 1 else float("nan")
    return float(d.mean() / sd) if sd > 0 else float("nan")


def dz_draws(d: np.ndarray, boot: np.ndarray) -> np.ndarray:
    """d_z inside every resample (boot holds row positions into d); rows with a non-finite d are left out."""
    x = np.asarray(d, dtype=np.float64)[boot]
    with np.errstate(invalid="ignore", divide="ignore"):
        sd = np.nanstd(x, axis=1, ddof=1)
        return np.where(sd > 0, np.nanmean(x, axis=1) / np.where(sd > 0, sd, 1.0), np.nan)


def relative_reduction(proposed: float | np.ndarray, other: float | np.ndarray) -> float | np.ndarray:
    """RR = 1 - proposed / other; NaN where other <= 0 (MMD^2 of the comparator not positive)."""
    p, o = np.asarray(proposed, dtype=np.float64), np.asarray(other, dtype=np.float64)
    with np.errstate(invalid="ignore", divide="ignore"):
        out = np.where(o > 0, 1.0 - p / np.where(o > 0, o, 1.0), np.nan)
    return float(out) if out.ndim == 0 else out


def fmt_p(p: float, b: int = 1000) -> str:
    """p for reports: '≤ 0.002' at the resolution floor 2 / (B + 1), five decimals near 0.05 (so 0.04995 is not shown as
    0.050), three decimals below 0.1, two above."""
    if not np.isfinite(p):
        return "—"
    if p <= 2.0 / (b + 1) + 1e-12:
        return f"≤ {2.0 / (b + 1):.3f}"
    if 0.045 <= p < 0.055:
        return f"{p:.5f}"
    return f"{p:.3f}" if p < 0.1 else f"{p:.2f}"
