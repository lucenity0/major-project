import numpy as np
import pytest

from analysis.inference import (bootstrap_p, ci_result, dz, dz_draws, fmt_p, holm, interval, p_result,
                                relative_reduction)


def test_bootstrap_p_floor_and_symmetry():
    p, b = bootstrap_p(np.linspace(0.1, 1.0, 1000))         # every draw above 0
    assert b == 1000 and p == pytest.approx(2 / 1001)
    p, _ = bootstrap_p(-np.linspace(0.1, 1.0, 1000))        # every draw below 0: same p
    assert p == pytest.approx(2 / 1001)
    p, _ = bootstrap_p(np.linspace(-1.0, 1.0, 1000))        # centred on 0
    assert p == pytest.approx(1.0)


def test_bootstrap_p_counts_the_far_tail_and_the_null_value():
    d = np.concatenate([np.full(30, -0.5), np.full(970, 0.5)])
    assert bootstrap_p(d)[0] == pytest.approx(2 * 31 / 1001)
    assert bootstrap_p(d + 0.4, null=0.4)[0] == pytest.approx(2 * 31 / 1001)  # shifted null
    d = np.array([0.0, 1.0, 2.0, np.nan])                     # a draw equal to the null counts; NaN is left out
    p, b = bootstrap_p(d)
    assert b == 3 and p == pytest.approx(2 * 2 / 4)


def test_bootstrap_p_agrees_with_the_percentile_interval_away_from_the_edge():
    rng = np.random.default_rng(0)
    for shift in (-3.0, -0.5, 0.0, 0.5, 3.0):
        d = rng.normal(shift, 1.0, 1000)
        c, _ = interval(d)
        p, _ = bootstrap_p(d)
        if abs(p - 0.05) > 0.01:
            assert (ci_result(c) != "not significant") == (p < 0.05)


def test_holm():
    adj = holm([0.01, 0.04, 0.03, 0.005])
    assert adj == pytest.approx([0.03, 0.06, 0.06, 0.02])     # sorted: 0.005*4, 0.01*3, 0.03*2, max(0.04*1, 0.06)
    assert holm([0.5, 0.9]) == pytest.approx([1.0, 1.0])
    adj = holm([0.01, float("nan"), 0.02])
    assert adj[0] == pytest.approx(0.02) and np.isnan(adj[1]) and adj[2] == pytest.approx(0.02)


def test_results():
    assert ci_result([0.1, 0.2]) == "higher" and ci_result([-0.2, -0.1]) == "lower"
    assert ci_result([0.0, 0.2]) == "not significant"        # touching the null is not "entirely above"
    assert ci_result([0.6, 0.7], null=0.5) == "higher"
    assert p_result(-0.3, 0.01) == "lower" and p_result(0.3, 0.01) == "higher"
    assert p_result(0.3, 0.05) == "not significant" and p_result(0.8, 0.002, null=0.5) == "higher"


def test_dz_and_its_draws():
    d = np.array([1.0, 2.0, 3.0, np.nan])
    assert dz(d) == pytest.approx(2.0 / 1.0)
    boot = np.array([[0, 1, 2], [0, 0, 0], [0, 1, 3]])
    draws = dz_draws(d, boot)
    assert draws[0] == pytest.approx(2.0) and np.isnan(draws[1])       # constant resample: SD 0
    assert draws[2] == pytest.approx(1.5 / np.std([1.0, 2.0], ddof=1))  # NaN row left out


def test_relative_reduction():
    assert relative_reduction(0.01, 0.05) == pytest.approx(0.8)
    out = relative_reduction(np.array([0.01, 0.01]), np.array([0.02, -0.001]))
    assert out[0] == pytest.approx(0.5) and np.isnan(out[1])


def test_fmt_p():
    assert fmt_p(2 / 1001) == "≤ 0.002"
    assert fmt_p(0.0123) == "0.012" and fmt_p(0.43) == "0.43" and fmt_p(float("nan")) == "—"
    assert fmt_p(2 * 25 / 1001) == "0.04995"                  # significant, so never printed as 0.050
