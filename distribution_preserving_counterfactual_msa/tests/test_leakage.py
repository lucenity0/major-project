import numpy as np
import pytest

from analysis.leakage import fit_probes, g3_conditions, g3_outcome, per_row, probe_change


def _data(n=300, seed=0):
    rng = np.random.default_rng(seed)
    z = {m: rng.normal(size=(n, d)).astype(np.float32) for m, d in (("text", 6), ("audio", 3), ("visual", 4))}
    labels = {"T": z["text"][:, 0] * 0.5, "A": z["audio"][:, 0] * 0.3 + z["text"][:, 0] * 0.2, "V": z["visual"][:, 0] * 0.4}
    return z, labels


def test_fit_probes_uses_training_rows_only():
    z, labels = _data()
    train, valid = np.arange(200), np.arange(200, 250)
    probes, info = fit_probes(z, labels, train, valid, [0.1, 1.0, 10.0])
    assert len(probes) == 9 and all(i["alpha"] in (0.1, 1.0, 10.0) for i in info.values())
    # changing the untouched rows (neither train nor valid) cannot change any probe
    z2 = {m: v.copy() for m, v in z.items()}
    for m in z2:
        z2[m][250:] = 99.0
    labels2 = {k: v.copy() for k, v in labels.items()}
    for k in labels2:
        labels2[k][250:] = -5.0
    probes2, _ = fit_probes(z2, labels2, train, valid, [0.1, 1.0, 10.0])
    for key in probes:
        assert probes[key].coef_ == pytest.approx(probes2[key].coef_)


def test_per_row_separates_target_change_from_leakage():
    z, labels = _data()
    probes, _ = fit_probes(z, labels, np.arange(200), np.arange(200, 250), [1.0])
    zx, zy = z["text"][:5], z["text"][5:10]
    r = per_row(probes, "text", zx, zy)
    assert set(r["leakage"]) == {"audio", "visual"}
    assert r["target_change"] == pytest.approx(probe_change(probes["text", "text"], zx, zy))
    assert r["leakage"]["audio"] == pytest.approx(np.abs(probes["text", "audio"].predict(zy) - probes["text", "audio"].predict(zx)))
    # an unchanged representation leaks nothing
    assert per_row(probes, "text", zx, zx)["leakage"]["visual"] == pytest.approx(np.zeros(5))


def _rows(a, v):
    return {"leakage": {"audio": np.asarray(a, dtype=float), "visual": np.asarray(v, dtype=float)}}


def test_g3_outcomes():
    n = 200
    rng = np.random.default_rng(0)
    boot = rng.integers(0, n, size=(300, n))
    noise = rng.normal(0, 0.01, n)
    rand = _rows(0.5 + noise, 0.5 + noise)
    passing = g3_conditions(_rows(0.1 + noise, 0.2 + noise), rand, "text", boot)
    assert len(passing) == 2 and g3_outcome(passing)["outcome"] == "PASS"
    out = g3_outcome(g3_conditions(_rows(0.1 + noise, 0.9 + noise), rand, "text", boot))
    assert out["outcome"] == "FAIL" and out["failing_conditions"] == ["text->visual"]
    tie = g3_outcome(g3_conditions(_rows(0.1 + noise, 0.5 + noise), rand, "text", boot))
    assert tie["outcome"] == "NEEDS-JUDGEMENT" and tie["not_holding"] == ["text->visual"]
