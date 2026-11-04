"""Weight–Contribution Gap (P23), as pre-registered in analysis/WCG_SPEC.md.

For a test row, learned modality weights w = (w_T, w_A, w_V) (gate or attention weights, sum 1) and the normalized
contribution C = (C_T, C_A, C_V) of one intervention (analysis.cmc.normalized, sum 1):
- WCG              (1/3) sum_m |w_m - C_m|                     (NaN where C is undefined)
- uniform ref.     (1/3) sum_m |1/3 - C_m|                     (the WCG of equal weights)
- ranking stats    Spearman, Kendall tau-b, pairwise agreement of w and |CMC| (analysis.stability.agreement)
- unpaired ref.    the mean of a statistic between the weights of row i and the contribution of row j over all
                   n x n row pairs, i.e. weights and contributions paired at random with both marginals kept

WCG is an agreement diagnostic, not evidence of causal faithfulness (Prompt 23, SR4).
"""
from __future__ import annotations

from typing import Any

import numpy as np
from scipy.stats import kendalltau, spearmanr

from analysis.cmc import MODALITIES
from analysis.semantic import ci
from analysis.stability import STATS, agreement, sample_correlations

ALL_STATS = ("wcg",) + STATS                      # wcg, spearman, kendall, agreement


def columns(c: dict[str, np.ndarray]) -> np.ndarray:
    """(n, 3) array in MODALITIES order from a modality -> per-row array dict."""
    return np.column_stack([np.asarray(c[m], dtype=np.float64) for m in MODALITIES])


def wcg(w: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Per-row WCG = (1/3) sum_m |w_m - C_m| of (n, 3) weights and normalized contributions; NaN where C is NaN."""
    return np.abs(np.asarray(w, dtype=np.float64) - np.asarray(c, dtype=np.float64)).mean(axis=1)


def uniform(c: np.ndarray) -> np.ndarray:
    """Per-row WCG of equal weights (1/3, 1/3, 1/3) against C."""
    return wcg(np.full_like(np.asarray(c, dtype=np.float64), 1.0 / 3.0), c)


def per_row(w: np.ndarray, c: np.ndarray, a: np.ndarray) -> dict[str, np.ndarray]:
    """Per-row WCG (weights vs C) and the three ranking statistics (weights vs the attribution vector a = |CMC|)."""
    return {"wcg": wcg(w, c), **agreement(np.asarray(w, dtype=np.float64), a)}


def pair_matrices(w: np.ndarray, c: np.ndarray, a: np.ndarray) -> dict[str, np.ndarray]:
    """(n, n) matrices of every statistic between the weights of row i and the contribution of row j."""
    n = len(w)
    wi = np.repeat(np.asarray(w, dtype=np.float64), n, axis=0)
    q = per_row(wi, np.tile(c, (n, 1)), np.tile(a, (n, 1)))
    return {k: v.reshape(n, n) for k, v in q.items()}


def unpaired(q: np.ndarray, counts: np.ndarray | None = None) -> float | np.ndarray:
    """Mean of an (n, n) pair matrix over its defined (finite) pairs; with counts (resamples, n), one value per
    resample: sum_ij b_i b_j q_ij / sum_ij b_i b_j over the defined pairs."""
    d = np.isfinite(q)
    if counts is None:
        return float(q[d].mean())
    qz, df = np.where(d, q, 0.0), d.astype(np.float64)
    return ((counts @ qz) * counts).sum(axis=1) / ((counts @ df) * counts).sum(axis=1)


def unpaired_estimate(q: np.ndarray, counts: np.ndarray) -> dict[str, Any]:
    draws = unpaired(q, counts)
    return {"estimate": unpaired(q), "ci": ci(draws), "draws": draws}


def row_correlations(x: np.ndarray, y: np.ndarray, boot: np.ndarray | None = None) -> dict[str, Any]:
    """Spearman rho and Kendall tau-b across rows between two per-row vectors, over the rows where both are finite
    (inside every resample too). Without NaN this is analysis.stability.sample_correlations."""
    x, y = np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64)
    ok = np.isfinite(x) & np.isfinite(y)
    if ok.all():
        return sample_correlations(x, y, boot)
    out: dict[str, Any] = {"spearman": float(spearmanr(x[ok], y[ok]).statistic),
                           "kendall": float(kendalltau(x[ok], y[ok]).statistic)}
    if boot is not None:
        sel = [b[ok[b]] for b in boot]
        out["spearman_draws"] = np.array([spearmanr(x[b], y[b]).statistic for b in sel])
        out["kendall_draws"] = np.array([kendalltau(x[b], y[b]).statistic for b in sel])
    return out
