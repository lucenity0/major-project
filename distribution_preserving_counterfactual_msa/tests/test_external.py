"""P28 helpers: the count-based MMD bootstrap equals the frozen indexed U-statistic; the G6 rule; the low-memory
unpickler reproduces a pickled dict of arrays exactly."""
from __future__ import annotations

import pickle

import numpy as np

from analysis.external import counts, g6, mmd2_draws
from analysis.shift import mmd2_from_kernels, rbf
from common import mosei


def test_mmd2_draws_equal_indexed_u_statistic():
    rng = np.random.default_rng(0)
    x, y = rng.normal(size=(40, 5)), rng.normal(0.3, 1.2, size=(40, 5))
    kxx, kyy, kxy = rbf(x, x, 2.0), rbf(y, y, 2.0), rbf(x, y, 2.0)
    boot = rng.integers(0, 40, size=(25, 40))
    fast = mmd2_draws(kxx, kyy, kxy, counts(boot, 40))
    slow = np.array([mmd2_from_kernels(kxx, kyy, kxy, i) for i in boot])
    assert np.allclose(fast, slow, rtol=0, atol=1e-12)


def test_g6_rule():
    assert g6("PASS", "PASS") == "PASS"
    assert g6("PASS", "FAIL") == "FAIL"
    assert g6("FAIL", "NEEDS-JUDGEMENT") == "FAIL"
    assert g6("PASS", "NEEDS-JUDGEMENT") == "NEEDS-JUDGEMENT"


def test_low_memory_unpickler_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(mosei, "_LARGE", 64)
    data = {s: {"audio": np.arange(600, dtype=np.float64).reshape(10, 6, 10) + i, "id": [f"v{i}$_${k}" for k in range(10)],
                "regression_labels": np.linspace(-3, 3, 10).astype(np.float32), "audio_lengths": list(range(10))}
            for i, s in enumerate(mosei.SPLITS)}
    pkl = tmp_path / "x.pkl"
    with open(pkl, "wb") as f:
        pickle.dump(data, f, protocol=4)
    out = mosei.unpack(pkl, tmp_path / "unpacked")
    got = mosei.load(out)
    for s in mosei.SPLITS:
        assert isinstance(got[s]["audio"], np.memmap)
        assert np.array_equal(got[s]["audio"], data[s]["audio"]) and got[s]["audio"].dtype == np.float64
        assert np.array_equal(got[s]["regression_labels"], data[s]["regression_labels"])
        assert got[s]["id"] == data[s]["id"] and got[s]["audio_lengths"] == data[s]["audio_lengths"]
