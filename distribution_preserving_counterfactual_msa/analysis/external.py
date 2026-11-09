"""External validation on CMU-MOSEI (P28): helpers that make the frozen CH-SIMS statistics feasible at MOSEI's size,
and the Gate G6 rule (analysis/GATE_CRITERIA.md, section "G6 (P28)").

- mmd2_draws: the bootstrap draws of the unbiased MMD^2 U-statistic of analysis.shift.mmd2_from_kernels(kxx, kyy,
  kxy, idx), computed from the resample's row counts instead of by indexing the n x n kernels. For counts c (repeated
  rows at different positions are distinct, as in P13), the U-statistic is
      (c'Kxx c - c'diag(Kxx)) / (n(n-1)) + (c'Kyy c - c'diag(Kyy)) / (n(n-1)) - 2 c'Kxy c / n^2,
  which is the same number (tests/test_external.py checks it against the frozen function). With n = 4,659 test rows
  the indexed version would build 3 x 1,000 matrices of 21.7 million entries per condition.
"""
from __future__ import annotations

import numpy as np


def counts(boot: np.ndarray, n: int) -> np.ndarray:
    """(resamples, n) number of times each row occurs in each bootstrap resample."""
    c = np.zeros((boot.shape[0], n))
    np.add.at(c, (np.arange(boot.shape[0])[:, None], boot), 1.0)
    return c


def _quad(k: np.ndarray, c: np.ndarray, batch: int = 200) -> np.ndarray:
    out = np.empty(c.shape[0])
    for a in range(0, c.shape[0], batch):
        cb = c[a:a + batch]
        out[a:a + batch] = ((cb @ k) * cb).sum(axis=1)
    return out


def mmd2_draws(kxx: np.ndarray, kyy: np.ndarray, kxy: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Bootstrap draws of MMD^2_u for row counts c (resamples, n); equal to mmd2_from_kernels(..., idx) per resample."""
    n = c.shape[1]
    denom = n * (n - 1)
    xx = (_quad(kxx, c) - c @ np.diag(kxx)) / denom
    yy = (_quad(kyy, c) - c @ np.diag(kyy)) / denom
    xy = _quad(kxy, c) / (n * n)
    return xx + yy - 2.0 * xy


def g6(r1: str, r2: str) -> str:
    """Gate G6: PASS if the G1 rule (r1) and the G4 rule (r2) both PASS on MOSEI; FAIL if either FAILs;
    NEEDS-JUDGEMENT otherwise (including a rule that could not be evaluated)."""
    outcomes = (r1, r2)
    if "FAIL" in outcomes:
        return "FAIL"
    if all(o == "PASS" for o in outcomes):
        return "PASS"
    return "NEEDS-JUDGEMENT"


__all__ = ["counts", "mmd2_draws", "g6"]
