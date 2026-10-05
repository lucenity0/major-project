import numpy as np

from analysis.metrics import bootstrap_ci, regression_metrics, seed_mean


def test_mmsa_convention_clips_and_puts_zero_in_the_negative_class():
    m = regression_metrics(np.array([2.0, 0.0, -0.5, 0.3]), np.array([1.0, 0.0, -0.4, -0.2]))
    # clipped preds [1, 0, -0.5, 0.3]; classes pred [1, 0, 0, 1], true [1, 0, 0, 0]
    assert np.isclose(m["mae"], (0 + 0 + 0.1 + 0.5) / 4)
    assert m["acc2"] == 0.75


def test_perfect_prediction():
    y = np.array([-1.0, -0.2, 0.0, 0.4, 1.0])
    m = regression_metrics(y, y)
    assert m["mae"] == 0 and np.isclose(m["pearson"], 1) and m["acc2"] == 1 and m["f1"] == 1


def test_bootstrap_ci_contains_point_estimate_and_is_reproducible():
    rng_data = np.random.default_rng(1)
    y = rng_data.uniform(-1, 1, 200)
    preds = np.stack([y + rng_data.normal(0, 0.3, 200) for _ in range(3)])
    stat = lambda idx: seed_mean(preds[:, idx], y[idx])  # noqa: E731
    a = bootstrap_ci(stat, 200, 200, np.random.default_rng(0))
    b = bootstrap_ci(stat, 200, 200, np.random.default_rng(0))
    assert a == b
    point = seed_mean(preds, y)
    assert a["mae"][0] <= point["mae"] <= a["mae"][1]
