import numpy as np

from analysis.shift import TrainNeighbours, knn_shift_with_ci, median_bandwidth, mmd2_with_ci


def test_mmd_is_near_zero_for_same_distribution_and_large_for_a_point_mass():
    rng = np.random.default_rng(0)
    x, y = rng.normal(size=(300, 4)), rng.normal(size=(300, 4))
    sigma = median_bandwidth(rng.normal(size=(400, 4)))
    boot = rng.integers(0, 300, size=(50, 300))
    same, _ = mmd2_with_ci(x, y, sigma, boot)
    point, ci = mmd2_with_ci(x, np.zeros_like(x) + 3.0, sigma, boot)
    assert abs(same) < 0.02 and point > 0.5 and ci[0] > 0.3


def test_knn_shift_positive_when_moved_away_from_training_data():
    rng = np.random.default_rng(1)
    train = rng.normal(size=(500, 3))
    x = rng.normal(size=(100, 3))
    nbrs = TrainNeighbours(train)
    est, ci, extra = knn_shift_with_ci(x, x + 5.0, nbrs, rng.integers(0, 100, size=(50, 100)))
    assert est > 3 and ci[0] > 0 and extra["d5_y_mean"] > extra["d5_x_mean"]
    zero, _, _ = knn_shift_with_ci(x, x.copy(), nbrs, rng.integers(0, 100, size=(10, 100)))
    assert zero == 0


def test_training_rows_do_not_count_themselves():
    # high-dimensional rows far from the origin, where brute-force distances of a row to itself are not exactly 0
    rng = np.random.default_rng(2)
    train = rng.normal(loc=3.0, size=(200, 768)).astype(np.float32).astype(np.float64)
    nbrs = TrainNeighbours(train)
    rows = np.arange(5)
    d_loo = nbrs.distance(train[rows], own_row=rows)  # leave-one-out for exact training rows (SHIFT_METRICS amendment)
    full = np.sqrt(((train[rows, None, :] - train[None, :, :]) ** 2).sum(-1))
    full[rows, rows] = np.inf
    assert np.allclose(d_loo, np.sort(full, axis=1)[:, :5].mean(1), rtol=1e-9, atol=1e-6)
    # without the identity the row counts itself (distance ~0), so the mean over 5 neighbours is clearly smaller
    assert (nbrs.distance(train[rows]) < d_loo - 1.0).all()
    # an own_row of -1 means "not a training row": plain k nearest
    assert np.array_equal(nbrs.distance(train[rows], own_row=np.full(5, -1)), nbrs.distance(train[rows]))
