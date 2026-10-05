import numpy as np

from interventions.conventional import NOISE_SEVERITY, gaussian_noise, mean_replace, zero_mask


def sample():
    rng = np.random.default_rng(0)
    return {"text": rng.normal(size=(4, 5)).astype(np.float32), "audio": rng.normal(size=(4, 3)).astype(np.float32),
            "visual": rng.normal(size=(4, 6)).astype(np.float32)}


def test_only_the_target_modality_changes():
    r = sample()
    for out in (zero_mask(r, "audio"), mean_replace(r, "audio", np.ones(3)), gaussian_noise(r, "audio", np.ones(3), "mild")):
        assert np.array_equal(out["text"], r["text"]) and np.array_equal(out["visual"], r["visual"])
        assert not np.array_equal(out["audio"], r["audio"])
    assert np.array_equal(r["audio"], sample()["audio"])  # input untouched


def test_zero_and_mean_values():
    r = sample()
    assert not zero_mask(r, "text")["text"].any()
    assert np.allclose(mean_replace(r, "text", np.arange(5))["text"], np.tile(np.arange(5), (4, 1)))


def test_noise_is_seeded_and_scaled():
    r = sample()
    a = gaussian_noise(r, "visual", np.full(6, 2.0), "severe")["visual"]
    b = gaussian_noise(r, "visual", np.full(6, 2.0), "severe")["visual"]
    assert np.array_equal(a, b)  # derive_seed(0, "P12", modality, severity)
    big = {"visual": np.zeros((20000, 1), dtype=np.float32), "text": np.zeros((20000, 1)), "audio": np.zeros((20000, 1))}
    noise = gaussian_noise(big, "visual", np.array([3.0]), "medium")["visual"]
    assert abs(noise.std() - 3.0 * NOISE_SEVERITY["medium"]) < 0.05
