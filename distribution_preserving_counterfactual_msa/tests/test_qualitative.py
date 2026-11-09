import numpy as np
import pandas as pd

from analysis.qualitative import PER_STRATUM, draw, draw_seed, percentile, success, tail_size, tails


def test_tail_size_is_ceil_of_a_tenth():
    assert tail_size(457) == 46
    assert tail_size(460) == 46
    assert tail_size(461) == 47
    assert tail_size(5) == 1


def test_tails_include_boundary_ties_and_skip_nan():
    s = pd.Series([5.0, 4.0, 4.0, 3.0, 2.0, 1.0, 1.0, 0.0, -1.0, -2.0, -2.0, np.nan],
                  index=[f"u{i:02d}" for i in range(12)])
    t = tails(s)
    assert t["pool_size"] == 11 and t["k"] == 2 and t["excluded_nan"] == 1
    assert t["high"]["threshold"] == 4.0 and sorted(t["high"]["ids"]) == ["u00", "u01", "u02"]   # tie at 4.0 kept
    assert t["low"]["threshold"] == -2.0 and sorted(t["low"]["ids"]) == ["u09", "u10"]
    assert t["overlap"] == 0


def test_draw_depends_only_on_pool_membership_and_seed_keys():
    ids = [f"video_{i:04d}$_$0001" for i in range(40)]
    a = draw(ids, "cmc", "text", "high")
    b = draw(list(reversed(ids)), "cmc", "text", "high")
    assert a == b and len(a) == PER_STRATUM and len(set(a)) == PER_STRATUM and set(a) <= set(ids)
    keys = [(c, s, p) for c in ("cmc", "shift", "wcg") for s in ("text", "gating") for p in ("high", "low")]
    assert len({draw_seed(*k) for k in keys}) == len(keys)          # one independent seed per draw
    assert set(draw(ids[:2], "cmc", "text", "high")) == set(ids[:2])  # a short pool is taken whole
    assert draw([], "cmc", "text", "high") == []


def test_percentile_mid_rank_with_ties_and_nan():
    p = percentile(np.array([1.0, 2.0, 2.0, 4.0, np.nan]))
    assert np.allclose(p[:4], [12.5, 50.0, 50.0, 87.5]) and np.isnan(p[4])


def test_success_needs_a_flip_and_a_strictly_larger_target_change():
    flip = np.array([True, True, False, False, True])
    tc = np.array([1.0, 0.5, 1.0, 0.2, 0.6])
    drifts = {"audio": np.array([0.2, 0.6, 0.2, 0.4, 0.6]), "visual": np.array([0.4, 0.1, 0.1, 0.1, 0.1])}
    ok, reason = success(flip, tc, drifts)
    assert ok.tolist() == [True, False, False, False, False]
    assert reason.tolist() == ["successful", "drift >= target change", "no flip", "both", "drift >= target change"]


def test_success_treats_equal_label_differences_as_equal():
    tc = np.array([abs(0.8 - 0.4)])           # 0.4000000000000001
    drift = np.array([abs(0.6 - 0.2)])        # 0.39999999999999997
    assert tc[0] > drift[0]                   # the float comparison alone would call this "strictly larger"
    ok, reason = success(np.array([True]), tc, {"audio": drift, "visual": np.array([0.0])})
    assert not ok[0] and reason[0] == "drift >= target change"
    ok, _ = success(np.array([True]), np.array([abs(1.0 - 0.4)]), {"audio": drift, "visual": np.array([0.0])})
    assert ok[0]
