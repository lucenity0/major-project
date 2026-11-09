"""Rule-based example selection for the qualitative analysis (P29), as pre-registered in
analysis/QUALITATIVE_SELECTION_SPEC.md.

- tails      the high / low tail of a pool: every unit at least as extreme as the K-th most extreme, K = ceil(N / 10);
             ties at the boundary are all included (spec section 3)
- draw       3 units uniformly at random without replacement from a tail or class, ids sorted first, one seed per
             (category, stratum, pole): derive_seed(0, "P29", category, stratum, pole) (spec section 4)
- success    successful = the target label's sign flips AND the target change exceeds every non-target drift
             (per-row form of G2 condition (c)); unsuccessful = every other unit (spec section 2)
- percentile mid-rank percentile within a pool, 100 * (rank - 0.5) / N with average ranks (spec section 6)

Selection only: nothing here estimates, tests or tunes anything. CH-SIMS unimodal labels are semantic supervision (SR5).
"""
from __future__ import annotations

from typing import Any, Iterable

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from common.seed import derive_seed, numpy_rng

TAIL_DIVISOR = 10          # K = ceil(N / 10): top / bottom decile
PER_STRATUM = 3            # units drawn per (stratum, pole)
BASE_SEED = 0
LABEL_TOL = 1e-9           # CH-SIMS unimodal labels lie on a 0.2 grid: a smaller |difference| is floating-point error


def tail_size(n: int) -> int:
    """K = ceil(N / 10), in integer arithmetic."""
    if n <= 0:
        raise ValueError("a pool needs at least one unit")
    return -(-int(n) // TAIL_DIVISOR)


def tails(scores: pd.Series) -> dict[str, Any]:
    """High and low tails of a pool of scores (index = unit id; NaN units are not in the pool)."""
    s = scores.dropna().astype(np.float64)
    n = len(s)
    k = tail_size(n)
    desc = np.sort(s.to_numpy())[::-1]
    hi_thr, lo_thr = float(desc[k - 1]), float(np.sort(s.to_numpy())[k - 1])
    high, low = s.index[s.to_numpy() >= hi_thr], s.index[s.to_numpy() <= lo_thr]
    return {"pool_size": n, "k": k, "excluded_nan": int(scores.isna().sum()),
            "high": {"threshold": hi_thr, "rule": "score >= threshold", "ids": list(high), "size": len(high)},
            "low": {"threshold": lo_thr, "rule": "score <= threshold", "ids": list(low), "size": len(low)},
            "overlap": len(set(high) & set(low))}


def draw_seed(category: str, stratum: str, pole: str) -> int:
    return derive_seed(BASE_SEED, "P29", category, stratum, pole)


def draw(ids: Iterable[str], category: str, stratum: str, pole: str, k: int = PER_STRATUM) -> list[str]:
    """k ids uniformly at random without replacement from the sorted pool (all of them if fewer than k)."""
    pool = np.array(sorted(set(ids)), dtype=object)
    size = min(k, len(pool))
    if size == 0:
        return []
    rng = numpy_rng(draw_seed(category, stratum, pole))
    return [str(v) for v in rng.choice(pool, size=size, replace=False)]


def percentile(values: np.ndarray) -> np.ndarray:
    """Mid-rank percentile of each finite value within the finite values; NaN stays NaN."""
    v = np.asarray(values, dtype=np.float64)
    out = np.full(v.shape, np.nan)
    ok = np.isfinite(v)
    if ok.any():
        out[ok] = 100.0 * (rankdata(v[ok], method="average") - 0.5) / ok.sum()
    return out


def success(flip: np.ndarray, target_change: np.ndarray, drifts: dict[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """Per unit: successful (bool) and the reason: 'successful', 'no flip', 'drift >= target change' or 'both'.
    "Strictly larger" is judged on the label grid: equal label differences (e.g. |0.8 - 0.4| and |0.6 - 0.2|, stored
    as 0.4000000000000001 and 0.39999999999999997) are equal, so the target change must exceed a drift by > LABEL_TOL."""
    flip = np.asarray(flip, dtype=bool)
    tc = np.asarray(target_change, dtype=np.float64)
    above = np.all([tc > np.asarray(d, dtype=np.float64) + LABEL_TOL for d in drifts.values()], axis=0)
    ok = flip & above
    reason = np.where(ok, "successful", np.where(~flip & ~above, "both", np.where(~flip, "no flip", "drift >= target change")))
    return ok, reason
