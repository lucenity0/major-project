"""Regression metrics (MMSA CH-SIMS convention) and bootstrap confidence intervals.

MMSA (thuiar/MMSA, utils/metricsTop.py, __eval_sims_regression): predictions and labels are clipped to [-1, 1];
Acc-2 uses the classes [-1, 0] and (0, 1]; F1 is weighted over those two classes; MAE and Pearson use the
clipped values.
"""
from __future__ import annotations

from collections.abc import Callable

import numpy as np
from sklearn.metrics import f1_score

METRICS = ("mae", "pearson", "acc2", "f1")


def _two_class(x: np.ndarray) -> np.ndarray:
    return (x > 0).astype(int)  # (0, 1] -> 1; [-1, 0] -> 0


def regression_metrics(pred: np.ndarray, true: np.ndarray) -> dict[str, float]:
    p = np.clip(np.asarray(pred, dtype=np.float64).ravel(), -1.0, 1.0)
    t = np.clip(np.asarray(true, dtype=np.float64).ravel(), -1.0, 1.0)
    pc, tc = _two_class(p), _two_class(t)
    return {
        "mae": float(np.abs(p - t).mean()),
        "pearson": float(np.corrcoef(p, t)[0, 1]) if p.std() > 0 and t.std() > 0 else float("nan"),
        "acc2": float((pc == tc).mean()),
        "f1": float(f1_score(tc, pc, average="weighted")),
    }


def seed_mean(preds: np.ndarray, true: np.ndarray) -> dict[str, float]:
    """Mean over seeds (rows of `preds`) of each metric."""
    per_seed = [regression_metrics(p, true) for p in preds]
    return {k: float(np.mean([m[k] for m in per_seed])) for k in METRICS}


def bootstrap_ci(statistic: Callable[[np.ndarray], dict[str, float]], n: int, resamples: int, rng: np.random.Generator,
                 level: float = 0.95) -> dict[str, list[float]]:
    """Percentile CI of every metric returned by statistic(index_array), resampling n items with replacement."""
    draws: dict[str, list[float]] = {}
    for _ in range(resamples):
        idx = rng.integers(0, n, size=n)
        for k, v in statistic(idx).items():
            draws.setdefault(k, []).append(v)
    lo, hi = (1 - level) / 2 * 100, (1 + level) / 2 * 100
    return {k: [float(np.nanpercentile(v, lo)), float(np.nanpercentile(v, hi))] for k, v in draws.items()}
