"""Candidate-reuse statistics and the "highly reused" cut-off, as pre-registered in analysis/GATE_CRITERIA.md (P16
section; supervisor decision 4 on #16). Used unchanged by P16, P17 and P18.

Reuse is counted within one split and one target modality: u_s(c) is the number of originals of split s whose
proposed candidate is c, and rho_s(c) = u_s(c) / n_s is that count as a share of the split's originals, so splits
of different size are comparable. Each original i carries rho_i = rho_s(c_i), the share of its own candidate.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

CUTOFF_PERCENTILE = 90  # tau_m = 90th percentile of rho_i over the pooled training and validation originals
TOP_K = (1, 5, 10)
REUSE_BINS = (("1", 1, 1), ("2-5", 2, 5), ("6-10", 6, 10), ("11-20", 11, 20), (">20", 21, None))


def reuse_share(cand: pd.DataFrame) -> pd.Series:
    """rho_i per original: the share of its split's originals (same modality) that were given the same candidate."""
    count = cand.groupby(["modality", "split", "candidate_id"])["id"].transform("size")
    n = cand.groupby(["modality", "split"])["id"].transform("size")
    return count / n


def reuse_stats(d: pd.DataFrame) -> dict[str, Any]:
    """Reuse statistics of the originals of one split and one modality (the rows of `d`)."""
    counts = d["candidate_id"].value_counts()
    n = int(len(d))
    top = counts.sort_values(ascending=False, kind="stable").to_numpy()
    bins = {}
    for name, lo, hi in REUSE_BINS:
        sel = (counts >= lo) if hi is None else (counts >= lo) & (counts <= hi)
        bins[name] = {"candidates": int(sel.sum()), "originals_share": float(counts[sel].sum() / n)}
    return {"originals": n, "distinct_candidates": int(len(counts)), "max_reuse": int(top[0]),
            "reuse_percentiles": {str(p): float(np.percentile(counts, p)) for p in (50, 75, 90, 99)},
            "reuse_distribution": bins,
            "top_k_share": {str(k): float(top[:k].sum() / n) for k in TOP_K}}


def cutoff(cand: pd.DataFrame) -> dict[str, float]:
    """tau_m from TRAINING and VALIDATION originals only (the pre-registration requires it)."""
    if not set(cand["split"]) <= {"train", "valid"}:
        raise ValueError("the reuse cut-off may use training and validation originals only")
    rho = reuse_share(cand)
    return {m: float(np.percentile(rho[cand["modality"] == m], CUTOFF_PERCENTILE)) for m in sorted(cand["modality"].unique())}


def highly_reused(cand: pd.DataFrame, tau: dict[str, float]) -> pd.Series:
    """True for an original whose candidate's reuse share in the original's own split exceeds tau_m (strictly)."""
    return reuse_share(cand) > cand["modality"].map(tau)
