"""Distribution-shift metrics, exactly as pre-registered in analysis/SHIFT_METRICS.md (P13; reused unchanged by P16).

All inputs are z-scored pooled representations of one modality (frozen training normalisation).
"""
from __future__ import annotations

import numpy as np
from scipy.spatial.distance import pdist
from sklearn.neighbors import NearestNeighbors

K_NEIGHBOURS = 5


def median_bandwidth(train_z: np.ndarray) -> float:
    """Median Euclidean distance over all pairs of training rows (median heuristic, training split only)."""
    return float(np.median(pdist(np.asarray(train_z, dtype=np.float64))))


def rbf(a: np.ndarray, b: np.ndarray, sigma: float) -> np.ndarray:
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    sq = (a * a).sum(1)[:, None] + (b * b).sum(1)[None, :] - 2.0 * a @ b.T
    return np.exp(-np.maximum(sq, 0.0) / (2.0 * sigma * sigma))


def _offdiag_mean(k: np.ndarray) -> float:
    n = k.shape[0]
    return float((k.sum() - np.trace(k)) / (n * (n - 1)))


def mmd2_from_kernels(kxx: np.ndarray, kyy: np.ndarray, kxy: np.ndarray, idx: np.ndarray | None = None) -> float:
    """Unbiased MMD^2; with idx, the U-statistic of the resampled rows (paired X/Y resampling)."""
    if idx is not None:
        kxx, kyy, kxy = kxx[np.ix_(idx, idx)], kyy[np.ix_(idx, idx)], kxy[np.ix_(idx, idx)]
    return _offdiag_mean(kxx) + _offdiag_mean(kyy) - 2.0 * float(kxy.mean())


def mmd2_with_ci(x: np.ndarray, y: np.ndarray, sigma: float, boot_idx: np.ndarray) -> tuple[float, list[float]]:
    kxx, kyy, kxy = rbf(x, x, sigma), rbf(y, y, sigma), rbf(x, y, sigma)
    est = mmd2_from_kernels(kxx, kyy, kxy)
    draws = np.array([mmd2_from_kernels(kxx, kyy, kxy, idx) for idx in boot_idx])
    return est, [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))]


class TrainNeighbours:
    """d_5(v): mean Euclidean distance from v to its 5 nearest training rows (z-space)."""

    def __init__(self, train_z: np.ndarray, k: int = K_NEIGHBOURS) -> None:
        self.k = k
        self.nn = NearestNeighbors(n_neighbors=k, algorithm="brute", metric="euclidean").fit(np.asarray(train_z, dtype=np.float64))

    def distance(self, v: np.ndarray, own_row: np.ndarray | None = None) -> np.ndarray:
        """Mean distance to the k nearest training rows.

        own_row[i] is the position, among the fitted training rows, of the training row that query i reproduces
        (a counterfactual replacement), or -1. That row is left out of its own neighbour set (SHIFT_METRICS.md
        amendment, P14), so the k nearest OTHER rows are used. Identity is passed explicitly: the brute-force
        distances carry rounding error of about 1e-6, so "distance exactly 0" does not detect the row itself (P16).
        """
        dist, idx = self.nn.kneighbors(np.asarray(v, dtype=np.float64), n_neighbors=self.k + 1)
        if own_row is None:
            return dist[:, : self.k].mean(axis=1)
        other = idx != np.asarray(own_row).reshape(-1, 1)
        first_k = np.argsort(~other, axis=1, kind="stable")[:, : self.k]  # the first k neighbours that are not the row itself
        return np.take_along_axis(dist, first_k, axis=1).mean(axis=1)


def knn_shift_with_ci(x: np.ndarray, y: np.ndarray, nbrs: TrainNeighbours, boot_idx: np.ndarray, paired: bool = True,
                      y_own_row: np.ndarray | None = None) -> tuple[float, list[float], dict[str, float]]:
    """Mean over rows of d_5(y_i) - d_5(x_i) (paired) with a percentile CI; unpaired: mean d_5(y) - mean d_5(x).
    y_own_row: for replacements by training rows, which training row each y_i is (see TrainNeighbours.distance)."""
    dx, dy = nbrs.distance(x), nbrs.distance(y, y_own_row)
    if paired:
        diff = dy - dx
        est = float(diff.mean())
        draws = diff[boot_idx].mean(axis=1)
    else:
        est = float(dy.mean() - dx.mean())
        draws = dy[boot_idx].mean(axis=1) - dx[boot_idx % len(dx)].mean(axis=1)
    return est, [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))], {"d5_x_mean": float(dx.mean()), "d5_y_mean": float(dy.mean())}
