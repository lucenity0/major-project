import json

import numpy as np
import pytest
import torch

from common.seed import set_seed
from experiments import p21_gating_model as p21
from experiments import p22_attention_model as p22
from experiments.baseline_training import train_one
from models import attention
from models.attention import AttentionFusionRegressor, AttentionModel

DIMS = (6, 2, 5)
BLOCKS = ((0, 6), (6, 8), (8, 13))
SEEDS = [0, 1, 2, 3, 4]


def _model(net: AttentionFusionRegressor, seed: int = 0) -> AttentionModel:
    """An AttentionModel around an in-memory net (no record, no checksums), for the helper functions."""
    mdl = AttentionModel.__new__(AttentionModel)
    mdl.net, mdl.seed, mdl.modalities = net.eval(), seed, p22.MODALITIES
    return mdl


def _z(rng, n=12):
    return {m: rng.normal(size=(n, d)).astype(np.float32) for m, d in zip(p22.MODALITIES, DIMS)}


def test_weights_are_a_softmax_over_the_three_modalities():
    torch.manual_seed(0)
    net = AttentionFusionRegressor(DIMS, hidden=4, dropout=0.0).eval()
    x = torch.randn(10, sum(DIMS))
    yhat, w = net.forward_with_weights(x)
    assert yhat.shape == (10,) and w.shape == (10, 3)
    assert torch.all(w > 0) and torch.allclose(w.sum(1), torch.ones(10))
    assert torch.allclose(net(x), yhat)


def test_scores_and_fusion_follow_the_specification():
    torch.manual_seed(1)
    net = AttentionFusionRegressor(DIMS, hidden=4, dropout=0.0).eval()
    x = torch.randn(3, sum(DIMS))
    yhat, w = net.forward_with_weights(x)
    parts = torch.split(x, DIMS, dim=1)
    h = [torch.tanh(net.encoders[k](parts[k])) for k in range(3)]
    e = torch.stack([(torch.tanh(h[k] @ net.proj.weight.T + net.proj.bias) * net.query.weight[0]).sum(1) for k in range(3)], 1)
    assert torch.allclose(torch.softmax(e, 1), w, atol=1e-6)
    fused = sum(w[:, [k]] * h[k] for k in range(3))
    assert torch.allclose(net.head(fused).squeeze(-1), yhat, atol=1e-6)


def test_each_score_depends_only_on_its_own_modality():
    torch.manual_seed(2)
    net = AttentionFusionRegressor(DIMS, hidden=4, dropout=0.0).eval()
    x = torch.randn(1, sum(DIMS))
    e = net.scores(net.encode(x))
    for j, (lo, hi) in enumerate(BLOCKS):
        x2 = x.clone()
        x2[:, lo:hi] += 1.0
        e2 = net.scores(net.encode(x2))
        others = [k for k in range(3) if k != j]
        assert torch.allclose(e2[:, others], e[:, others]) and not torch.allclose(e2[:, j], e[:, j])
    # so the ratio of two modalities' weights ignores the third modality's input
    x2 = x.clone()
    x2[:, 6:8] += 1.0
    w, w2 = net.forward_with_weights(x)[1], net.forward_with_weights(x2)[1]
    assert torch.allclose(w[:, 0] / w[:, 2], w2[:, 0] / w2[:, 2], rtol=1e-5)


def test_train_one_builds_the_attention_model():
    torch.manual_seed(3)
    x, y = torch.randn(40, sum(DIMS)), torch.randn(40)
    cfg = {"batch_size": 8, "max_epochs": 2, "patience": 5}
    hp = {"hidden": 4, "dropout": 0.0, "lr": 1e-3}
    r = train_one(x, y, x, y.numpy(), hp, 0, cfg, torch.device("cpu"), build=lambda: AttentionFusionRegressor(DIMS, 4, 0.0))
    assert r["state"]["query.weight"].shape == (1, 4) and r["state"]["proj.weight"].shape == (4, 4)


def test_own_score_check_is_zero_for_the_model_and_catches_mixing():
    torch.manual_seed(4)
    rng = np.random.default_rng(0)
    z = _z(rng)
    assert p22.own_score_check(_model(AttentionFusionRegressor(DIMS, 4, 0.0)), z, rng) <= p22.TOL_SCORE

    class Mixing:  # every score depends on text and audio together
        def scores_z(self, zz):
            s = zz["text"].sum(1) + zz["audio"].sum(1)
            return np.stack([s, s, s], axis=1)

    assert p22.own_score_check(Mixing(), z, rng) > 1e-3


def test_init_comparison_of_an_untrained_model_is_zero_change():
    rng = np.random.default_rng(5)
    z = _z(rng, n=30)
    x = torch.as_tensor(np.concatenate([z[m] for m in p22.MODALITIES], axis=1))
    hp = {"hidden": 4, "dropout": 0.0}
    models = []
    for s in (0, 1):
        set_seed(s)
        models.append(_model(AttentionFusionRegressor(DIMS, 4, 0.0), s))
    W = np.stack([m.net.forward_with_weights(x)[1].detach().numpy() for m in models])
    out = p22.init_comparison(W, x, models, list(DIMS), hp)
    for s in ("0", "1"):
        assert out[s]["mean_abs_change"] == pytest.approx(0.0, abs=1e-7)
        assert out[s]["top_same_as_init"] == 1.0 and out[s]["scorer_relative_change"] == 0.0
        assert out[s]["init_entropy"] == pytest.approx(out[s]["trained_entropy"])


def _weights(rng, seeds=5, rows=50):
    g = rng.normal(size=(seeds, rows, 3)) + np.array([1.5, -0.5, 0.0])
    return np.exp(g) / np.exp(g).sum(-1, keepdims=True)


def test_gating_agreement_of_identical_weights_is_perfect():
    W = _weights(np.random.default_rng(6))
    a = p22.gating_agreement(W, W.copy(), SEEDS, 0)
    assert a["primary"]["top_agreement"] == 1.0
    assert all(a["primary"]["pearson"][m] == pytest.approx(1.0) for m in p22.MODALITIES)
    assert a["seed_pairs"]["mean_abs_diff"]["visual"]["mean"] == 0.0 and a["seed_pairs"]["top_agreement"]["std"] == 0.0
    b = p22.gating_agreement(W, _weights(np.random.default_rng(7)), SEEDS, 0)
    assert 0.0 <= b["primary"]["top_agreement"] < 1.0 and len(b["per_seed"]) == 5


def test_plot_writes_a_png(tmp_path, monkeypatch):
    monkeypatch.setattr(p22, "PROJECT_ROOT", tmp_path)
    W = _weights(np.random.default_rng(8))
    q = p21.summarize_weights(W, SEEDS, 0, np.random.default_rng(9), 50)
    g = p21.summarize_weights(_weights(np.random.default_rng(10)), SEEDS, 0, np.random.default_rng(11), 50)
    rel = p22.plot(W, q, g, SEEDS, 0, tmp_path)
    assert (tmp_path / rel).stat().st_size > 10_000


@pytest.mark.skipif(not attention.ATTENTION_JSON.is_file(), reason="attention model not trained yet (run P22)")
def test_tampered_attention_record_is_rejected(tmp_path, monkeypatch):
    record = json.loads(attention.ATTENTION_JSON.read_text(encoding="utf-8"))
    record["checkpoints"]["seed0"]["sha256"] = "0" * 64
    fake = tmp_path / "attention_record.json"
    fake.write_text(json.dumps(record), encoding="utf-8")
    monkeypatch.setattr(attention, "ATTENTION_JSON", fake)
    with pytest.raises(attention.FrozenArtifactError):
        attention.AttentionModel.load()


@pytest.mark.skipif(not attention.ATTENTION_JSON.is_file(), reason="attention model not trained yet (run P22)")
def test_saved_weights_match_the_loader():
    import pandas as pd

    from common import features as F

    model = attention.AttentionModel.load()
    manifest = F.load_manifest()
    saved = pd.read_csv(attention.ATTENTION_JSON.parent / "weights.csv", dtype={"id": str})
    saved = saved[(saved["split"] == "test") & (saved["seed"] == model.seed)].head(25)
    rows = manifest.reset_index().set_index("id").loc[saved["id"], "index"].to_numpy()
    raw = F.load_pooled("raw")
    yhat, w = model.predict_raw({m: raw[m][rows] for m in F.MODALITIES})
    assert np.abs(yhat - saved["pred"].to_numpy()).max() < 1e-6
    assert np.abs(w - saved[["w_text", "w_audio", "w_visual"]].to_numpy()).max() < 1e-6
