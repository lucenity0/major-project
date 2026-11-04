import numpy as np
import pytest
from scipy.stats import kendalltau, spearmanr

from analysis.behavioral import correlation, difference, g5, interval, kendall, matrix, scope_values, spearman


def _data(n: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    a = rng.normal(size=(n, 3)).round(1)                   # rounded: ties
    return a, (a + rng.normal(size=(n, 3))).round(1)


def test_spearman_and_kendall_match_scipy_with_ties():
    a, b = _data(200, 0)
    x, y = a.reshape(-1), b.reshape(-1)
    assert spearman(x[None, :], y[None, :])[0] == pytest.approx(spearmanr(x, y).statistic)
    assert kendall(x[None, :], y[None, :])[0] == pytest.approx(kendalltau(x, y, variant="b").statistic)


def test_constant_input_gives_undefined_correlation():
    x = np.array([[1.0, 1.0, 1.0, 1.0], [1.0, 2.0, 3.0, 4.0]])
    y = np.array([[1.0, 2.0, 3.0, 4.0], [4.0, 3.0, 2.0, 1.0]])
    assert np.isnan(spearman(x, y)[0]) and spearman(x, y)[1] == pytest.approx(-1.0)
    assert np.isnan(kendall(x, y)[0]) and kendall(x, y)[1] == pytest.approx(-1.0)


def test_matrix_and_scopes_keep_modality_order_and_pool_by_row():
    a = matrix({"text": np.array([1.0, 2.0]), "audio": np.array([3.0, 4.0]), "visual": np.array([5.0, 6.0])})
    assert a.tolist() == [[1.0, 3.0, 5.0], [2.0, 4.0, 6.0]]
    assert scope_values(a, "pooled").tolist() == [1.0, 3.0, 5.0, 2.0, 4.0, 6.0]
    assert scope_values(a, "audio").tolist() == [3.0, 4.0]
    # cluster bootstrap: a resampled row brings all three of its pairs
    rows = np.array([[1, 1], [0, 1]])
    assert scope_values(a, "pooled", rows).tolist() == [[2.0, 4.0, 6.0, 2.0, 4.0, 6.0], [1.0, 3.0, 5.0, 2.0, 4.0, 6.0]]
    assert scope_values(a, "visual", rows).tolist() == [[6.0, 6.0], [5.0, 6.0]]


def test_correlation_bootstrap_draws_are_the_statistic_on_each_resample():
    a, b = _data(100, 1)
    boot = np.random.default_rng(2).integers(0, 100, size=(20, 100))
    for stat, ref in (("spearman", lambda u, v: spearmanr(u, v).statistic), ("kendall", lambda u, v: kendalltau(u, v).statistic)):
        for scope in ("pooled", "text"):
            r = correlation(a, b, boot, stat, scope)
            assert r["estimate"] == pytest.approx(ref(scope_values(a, scope), scope_values(b, scope)))
            for k in (0, 7, 19):
                assert r["draws"][k] == pytest.approx(ref(scope_values(a, scope, boot[k]), scope_values(b, scope, boot[k])))
            assert r["undefined_resamples"] == 0 and r["pairs"] == (300 if scope == "pooled" else 100)


def test_interval_and_difference_leave_out_undefined_draws():
    c, k = interval(np.array([np.nan, 0.1, 0.2, 0.3]))
    assert k == 1 and c[0] >= 0.1 and c[1] <= 0.3
    a = {"estimate": 0.5, "draws": np.array([0.5, 0.6, np.nan, 0.7])}
    b = {"estimate": 0.1, "draws": np.array([0.1, np.nan, 0.2, 0.2])}
    d = difference(a, b)
    assert d["difference"] == pytest.approx(0.4) and d["undefined_resamples"] == 2 and d["result"] == "higher"


def _corr(lo: float, hi: float, est: float | None = None) -> dict:
    return {"estimate": (lo + hi) / 2 if est is None else est, "ci": [lo, hi]}


def _diff(result: str) -> dict:
    ci = {"higher": [0.1, 0.2], "lower": [-0.2, -0.1], "not significant": [-0.1, 0.1]}[result]
    return {"difference": float(np.mean(ci)), "ci": ci, "result": result}


SEV = ("mild", "medium", "severe")
VS = ("zero", "mean", "noise_medium")


def _gate(proposed=None, deltas=None, guard=None):
    proposed = proposed or {s: _corr(0.2, 0.4) for s in SEV}
    deltas = deltas or {s: {v: _diff("higher") for v in VS} for s in SEV}
    guard = guard or {m: {v: _diff("not significant") for v in VS} for m in ("text", "audio", "visual")}
    return proposed, deltas, guard


def test_g5_pass_fail_and_needs_judgement():
    assert g5(*_gate()) == "PASS"
    p, d, g = _gate()
    p["severe"] = _corr(-0.05, 0.3)                        # (a) fails at one severity
    assert g5(p, d, g) == "FAIL"
    p, d, g = _gate()
    d["mild"]["mean"] = _diff("lower")
    assert g5(p, d, g) == "FAIL"
    p, d, g = _gate()
    d["medium"]["mean"] = _diff("not significant")         # (b) not met, nothing significantly worse
    assert g5(p, d, g) == "NEEDS-JUDGEMENT"
    p, d, g = _gate()
    g["audio"]["zero"] = _diff("lower")                    # (a) and (b) hold, (c) does not
    assert g5(p, d, g) == "NEEDS-JUDGEMENT"
    assert g5(p, d, None) == "PASS"                        # (a) and (b) only
    p, d, g = _gate()
    p["mild"] = {"estimate": float("nan"), "ci": [float("nan"), float("nan")]}
    assert g5(p, d, g) == "NEEDS-JUDGEMENT"                # undefined primary statistic
    p["severe"] = _corr(-0.3, -0.1)
    assert g5(p, d, g) == "FAIL"                           # a defined failure still fails
