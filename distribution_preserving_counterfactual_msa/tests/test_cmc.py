import numpy as np
import pandas as pd
import pytest

from analysis.cmc import CONDITIONS, MODALITIES, cmc, estimate, loss, normalized, paired, per_sample, sign_shares
from experiments.conventional_runner import clipped_mae_per_sample


def test_loss_is_the_clipped_absolute_error_of_p10_to_p12():
    pred, y = np.array([1.7, -0.3, 0.2, -2.0]), np.array([0.8, -1.0, 0.2, 0.4])
    assert loss(pred, y) == pytest.approx([0.2, 0.7, 0.0, 1.4])
    assert loss(pred, y) == pytest.approx(clipped_mae_per_sample(pred, y))


def test_cmc_is_positive_when_the_intervention_increases_the_error():
    y, orig = np.array([0.6, 0.6, -0.4]), np.array([0.5, 0.0, 1.5])
    cf = np.array([-0.2, 0.6, 2.0])  # worse; better; both clipped to the same bound
    assert cmc(cf, orig, y) == pytest.approx([0.7, -0.6, 0.0])


def test_normalized_shares_sum_to_one_use_magnitudes_and_are_undefined_without_change():
    c = {"text": np.array([0.3, -0.2, 0.0]), "audio": np.array([0.1, 0.2, 0.0]), "visual": np.array([0.0, 0.4, 0.0])}
    n = normalized(c)
    assert n["text"][:2] == pytest.approx([0.75, 0.25]) and n["audio"][:2] == pytest.approx([0.25, 0.25])
    assert n["visual"][:2] == pytest.approx([0.0, 0.5])
    assert sum(n[m][:2] for m in MODALITIES) == pytest.approx([1.0, 1.0])
    assert all(np.isnan(n[m][2]) for m in MODALITIES)


def test_estimate_leaves_out_undefined_rows():
    boot = np.array([[0, 1, 2, 3], [2, 2, 3, 3]])
    e = estimate(np.array([0.2, np.nan, 0.4, 0.6]), boot)
    assert e["estimate"] == pytest.approx(0.4) and e["rows"] == 3
    assert e["draws"] == pytest.approx([0.4, 0.5])


def test_paired_difference_and_sign_shares():
    boot = np.random.default_rng(0).integers(0, 100, size=(200, 100))
    a, b = np.full(100, 0.3), np.full(100, 0.1)
    assert paired(a, b, boot)["result"] == "higher" and paired(b, a, boot)["result"] == "lower"
    assert sign_shares(np.array([0.1, -0.1, 0.0, 0.2])) == {"positive": 0.5, "negative": 0.25, "zero": 0.25}


def test_per_sample_reads_the_p19_prediction_layout():
    ids = ["a", "b"]
    rows = [{"id": i, "model_seed": 0, "modality": "none", "condition": "original", "pred": p} for i, p in zip(ids, (0.1, -0.5))]
    for cond in CONDITIONS:
        for m in MODALITIES:
            rows += [{"id": i, "model_seed": 0, "modality": m, "condition": cond, "pred": p} for i, p in zip(ids, (0.6, -0.5))]
    rows += [{**r, "model_seed": 1, "pred": 9.0} for r in rows]  # another seed is ignored
    got_ids, c, n = per_sample(pd.DataFrame(rows), pd.Series({"a": 0.2, "b": -0.4}), 0)
    assert got_ids.tolist() == ids
    assert c["proposed"]["text"] == pytest.approx([0.3, 0.0])
    assert n["proposed"]["audio"][0] == pytest.approx(1 / 3) and np.isnan(n["proposed"]["audio"][1])
