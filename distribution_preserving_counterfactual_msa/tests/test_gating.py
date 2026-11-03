import json

import numpy as np
import pytest
import torch

from experiments import p21_gating_model as p21
from experiments.baseline_training import train_one
from models import gating
from models.gating import GatedFusionRegressor

DIMS = (6, 2, 5)


def test_weights_are_a_softmax_over_the_three_modalities():
    torch.manual_seed(0)
    net = GatedFusionRegressor(DIMS, hidden=4, dropout=0.0).eval()
    x = torch.randn(10, sum(DIMS))
    yhat, w = net.forward_with_weights(x)
    assert yhat.shape == (10,) and w.shape == (10, 3)
    assert torch.all(w > 0) and torch.allclose(w.sum(1), torch.ones(10))
    assert torch.allclose(net(x), yhat)


def test_fused_representation_is_the_weighted_sum_of_tanh_encodings():
    torch.manual_seed(1)
    net = GatedFusionRegressor(DIMS, hidden=4, dropout=0.0).eval()
    x = torch.randn(3, sum(DIMS))
    yhat, w = net.forward_with_weights(x)
    parts = torch.split(x, DIMS, dim=1)
    fused = sum(w[:, [k]] * torch.tanh(net.encoders[k](parts[k])) for k in range(3))
    assert torch.allclose(net.head(fused).squeeze(-1), yhat, atol=1e-6)


def test_gate_sees_every_modality():
    torch.manual_seed(2)
    net = GatedFusionRegressor(DIMS, hidden=4, dropout=0.0).eval()
    x = torch.randn(1, sum(DIMS))
    for lo, hi in ((0, 6), (6, 8), (8, 13)):
        x2 = x.clone()
        x2[:, lo:hi] += 1.0
        assert not torch.allclose(net.forward_with_weights(x)[1], net.forward_with_weights(x2)[1])


def test_train_one_default_model_is_unchanged_and_build_is_used():
    torch.manual_seed(3)
    x, y = torch.randn(40, sum(DIMS)), torch.randn(40)
    cfg = {"batch_size": 8, "max_epochs": 2, "patience": 5}
    hp = {"hidden": 4, "dropout": 0.0, "lr": 1e-3}
    a = train_one(x, y, x, y.numpy(), hp, 0, cfg, torch.device("cpu"))
    assert set(a["state"]) == {"net.0.weight", "net.0.bias", "net.3.weight", "net.3.bias"}
    b = train_one(x, y, x, y.numpy(), hp, 0, cfg, torch.device("cpu"), build=lambda: GatedFusionRegressor(DIMS, 4, 0.0))
    assert "gate.weight" in b["state"] and b["state"]["gate.weight"].shape == (3, sum(DIMS))


def test_entropy_bounds():
    assert p21.entropy(np.full((1, 3), 1 / 3))[0] == pytest.approx(1.0)
    assert p21.entropy(np.array([[1.0, 0.0, 0.0]]))[0] == pytest.approx(0.0, abs=1e-12)


def _weights(rng, seeds=5, rows=50):
    g = rng.normal(size=(seeds, rows, 3)) + np.array([1.5, -0.5, 0.0])
    return np.exp(g) / np.exp(g).sum(-1, keepdims=True)


def test_summarize_weights_is_consistent():
    rng = np.random.default_rng(0)
    W = _weights(rng)
    q = p21.summarize_weights(W, [0, 1, 2, 3, 4], 0, np.random.default_rng(1), 200)
    assert sum(q["mean"][m]["primary"] for m in p21.MODALITIES) == pytest.approx(1.0)
    assert sum(q["top_share"][m]["primary"] for m in p21.MODALITIES) == pytest.approx(1.0)
    assert q["mean"]["text"]["primary"] == pytest.approx(W[0, :, 0].mean())
    for m in p21.MODALITIES:
        lo, hi = q["mean"][m]["ci95"]
        assert lo <= q["mean"][m]["primary"] <= hi
    assert len(q["top_seed_agreement"]["pairs"]) == 10
    same = p21.summarize_weights(np.stack([W[0]] * 5), [0, 1, 2, 3, 4], 0, np.random.default_rng(1), 50)
    assert same["top_seed_agreement"]["mean"] == 1.0
    assert same["mean"]["audio"]["seed_std"] == 0.0


def test_plot_writes_a_png(tmp_path, monkeypatch):
    monkeypatch.setattr(p21, "PROJECT_ROOT", tmp_path)
    W = _weights(np.random.default_rng(4))
    q = p21.summarize_weights(W, [0, 1, 2, 3, 4], 0, np.random.default_rng(5), 50)
    rel = p21.plot(W, q, [0, 1, 2, 3, 4], 0, tmp_path)
    assert (tmp_path / rel).stat().st_size > 10_000


@pytest.mark.skipif(not gating.GATING_JSON.is_file(), reason="gating model not trained yet (run P21)")
def test_tampered_gating_record_is_rejected(tmp_path, monkeypatch):
    record = json.loads(gating.GATING_JSON.read_text(encoding="utf-8"))
    record["checkpoints"]["seed0"]["sha256"] = "0" * 64
    fake = tmp_path / "gating_record.json"
    fake.write_text(json.dumps(record), encoding="utf-8")
    monkeypatch.setattr(gating, "GATING_JSON", fake)
    with pytest.raises(gating.FrozenArtifactError):
        gating.GatingModel.load()


@pytest.mark.skipif(not gating.GATING_JSON.is_file(), reason="gating model not trained yet (run P21)")
def test_saved_weights_match_the_loader():
    import pandas as pd

    from common import features as F

    model = gating.GatingModel.load()
    manifest = F.load_manifest()
    saved = pd.read_csv(gating.GATING_JSON.parent / "weights.csv", dtype={"id": str})
    saved = saved[(saved["split"] == "test") & (saved["seed"] == model.seed)].head(25)
    rows = manifest.reset_index().set_index("id").loc[saved["id"], "index"].to_numpy()
    raw = F.load_pooled("raw")
    yhat, w = model.predict_raw({m: raw[m][rows] for m in F.MODALITIES})
    assert np.abs(yhat - saved["pred"].to_numpy()).max() < 1e-6
    assert np.abs(w - saved[["w_text", "w_audio", "w_visual"]].to_numpy()).max() < 1e-6
