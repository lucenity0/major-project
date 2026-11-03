import numpy as np
import pytest

from analysis.semantic import abs_change, g2_conditions, g2_outcome, per_row, rate_where, sign_flip


def test_abs_change_and_sign_flip_treat_zero_as_its_own_sign():
    lx, lc = np.array([-0.2, 0.0, 0.4, 0.6]), np.array([0.8, 0.4, 0.6, -0.4])
    assert abs_change(lx, lc) == pytest.approx([1.0, 0.4, 0.2, 1.0])
    assert sign_flip(lx, lc).tolist() == [True, True, False, True]  # an original labelled 0 counts as flipped


def test_per_row_separates_target_change_from_non_target_drift():
    lx = {"T": np.array([-0.4]), "A": np.array([0.2]), "V": np.array([0.0])}
    lc = {"T": np.array([0.6]), "A": np.array([0.2]), "V": np.array([-0.6])}
    r = per_row(lx, lc, "text")
    assert r["target_change"] == pytest.approx([1.0])
    assert set(r["drift"]) == {"audio", "visual"}
    assert r["drift"]["audio"] == pytest.approx([0.0]) and r["drift"]["visual"] == pytest.approx([0.6])


def test_rate_where_counts_only_the_selected_rows():
    boot = np.array([[0, 1, 2, 3], [0, 0, 1, 1]])
    r = rate_where(np.array([True, False, True, True]), np.array([True, True, False, True]), boot)
    assert r["estimate"] == pytest.approx(2 / 3) and r["rows"] == 3


def _rows(target, drift_a, drift_v):
    return {"target_change": np.asarray(target, dtype=float),
            "drift": {"audio": np.asarray(drift_a, dtype=float), "visual": np.asarray(drift_v, dtype=float)}}


def test_g2_outcomes():
    n = 200
    rng = np.random.default_rng(0)
    boot = rng.integers(0, n, size=(300, n))
    noise = rng.normal(0, 0.01, n)
    good = _rows(1.0 + noise, 0.2 + noise, 0.2 + noise)
    rand = _rows(0.5 + noise, 0.5 + noise, 0.5 + noise)
    passing = g2_conditions(good, rand, "text", boot)
    assert len(passing) == 5 and g2_outcome(passing)["outcome"] == "PASS"
    # drift above random in one non-target modality -> FAIL
    bad = _rows(1.0 + noise, 0.2 + noise, 0.8 + noise)
    out = g2_outcome(g2_conditions(bad, rand, "text", boot))
    assert out["outcome"] == "FAIL" and out["failing_conditions"] == ["text (b) k=visual"]
    # target change indistinguishable from random -> NEEDS-JUDGEMENT
    tie = _rows(0.5 + noise, 0.2 + noise, 0.2 + noise)
    assert g2_outcome(g2_conditions(tie, rand, "text", boot))["outcome"] == "NEEDS-JUDGEMENT"
