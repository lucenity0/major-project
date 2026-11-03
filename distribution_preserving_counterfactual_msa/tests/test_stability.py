from itertools import combinations

import numpy as np
import pytest
from scipy.stats import kendalltau, spearmanr

from analysis.stability import (agreement, defined, difference, g4, order_shares, pair_signs, population_reference,
                                sample_correlations, seed_stability, set_ranking, vectors, weights)


def _ties(n: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    return rng.integers(0, 3, size=(n, 3)).astype(float), rng.integers(0, 3, size=(n, 3)).astype(float)


def test_agreement_matches_scipy_with_ties():
    a, b = _ties(400, 0)
    r = agreement(a, b)
    for i in range(len(a)):
        if not (defined(a[i:i + 1])[0] and defined(b[i:i + 1])[0]):
            assert all(np.isnan(r[st][i]) for st in r)
            continue
        assert r["spearman"][i] == pytest.approx(spearmanr(a[i], b[i]).statistic)
        assert r["kendall"][i] == pytest.approx(kendalltau(a[i], b[i], variant="b").statistic)


def test_pairwise_agreement_counts_ties_and_relates_to_kendall_for_strict_rankings():
    a = np.array([[3.0, 2.0, 1.0], [3.0, 2.0, 1.0], [3.0, 2.0, 1.0], [1.0, 1.0, 2.0]])
    b = np.array([[3.0, 2.0, 1.0], [2.0, 3.0, 1.0], [1.0, 2.0, 3.0], [1.0, 1.0, 2.0]])
    r = agreement(a, b)
    assert r["agreement"] == pytest.approx([1.0, 2 / 3, 0.0, 1.0])
    assert r["kendall"][:3] == pytest.approx(2 * r["agreement"][:3] - 1)
    # a tie agrees only with a tie
    assert agreement(np.array([[1.0, 1.0, 2.0]]), np.array([[1.0, 1.5, 2.0]]))["agreement"] == pytest.approx([2 / 3])


def test_undefined_ranking_when_all_three_contributions_are_equal():
    a = np.array([[0.0, 0.0, 0.0], [0.2, 0.2, 0.2], [0.1, 0.0, 0.0]])
    assert defined(a).tolist() == [False, False, True]
    r = agreement(a, np.array([[1.0, 2.0, 3.0]] * 3))
    assert np.isnan(r["agreement"][:2]).all() and np.isfinite(r["agreement"][2])


def test_vectors_rank_magnitudes_in_modality_order():
    v = vectors({"text": np.array([-0.3]), "audio": np.array([0.1]), "visual": np.array([0.2])})
    assert v.tolist() == [[0.3, 0.1, 0.2]]
    assert pair_signs(v).tolist() == [[1.0, 1.0, -1.0]]


def test_seed_stability_averages_evaluable_model_pairs():
    m0 = np.array([[3.0, 2.0, 1.0], [0.0, 0.0, 0.0]])
    m1 = np.array([[3.0, 2.0, 1.0], [0.0, 0.0, 0.0]])
    m2 = np.array([[2.0, 3.0, 1.0], [0.0, 0.0, 0.0]])
    s = seed_stability([m0, m1, m2])
    assert s["pairs"] == list(combinations(range(3), 2))
    assert s["per_row"]["agreement"][0] == pytest.approx((1 + 2 / 3 + 2 / 3) / 3)
    assert np.isnan(s["per_row"]["agreement"][1])  # no evaluable pair
    assert s["modality_pairs"]["text-audio"][0] == pytest.approx(1 / 3)
    assert s["modality_pairs"]["text-visual"][0] == pytest.approx(1.0)


def test_population_reference_is_one_when_every_row_has_the_same_ranking():
    a = np.tile([3.0, 2.0, 1.0], (10, 1))
    assert population_reference([a, a, a]) == pytest.approx(1.0)
    # two models with opposite fixed rankings never agree
    assert population_reference([a, a[:, ::-1]]) == pytest.approx(0.0)


def test_population_reference_equals_mean_agreement_over_all_row_pairs():
    rng = np.random.default_rng(1)
    a, b = rng.random((30, 3)), rng.random((30, 3))
    brute = np.mean([agreement(a[[i]], b[[j]])["agreement"][0] for i in range(30) for j in range(30)])
    assert population_reference([a, b]) == pytest.approx(brute)


def test_resample_weights_reproduce_direct_computation():
    rng = np.random.default_rng(2)
    a = rng.integers(0, 3, size=(20, 3)).astype(float)
    boot = rng.integers(0, 20, size=(5, 20))
    w = weights(boot, 20)
    assert w.sum(axis=1).tolist() == [20.0] * 5
    per = order_shares(a, w)
    for b in range(5):
        assert per[b] == pytest.approx(order_shares(a[boot[b]]))


def test_set_ranking_orders_by_mean_normalized_share_and_skips_undefined_rows():
    c = {"text": np.array([0.6, 0.5, np.nan]), "audio": np.array([0.1, 0.1, np.nan]), "visual": np.array([0.3, 0.4, np.nan])}
    assert set_ranking(c) == "T > V > A"
    w = np.array([[1.0, 1.0, 1.0], [0.0, 3.0, 0.0]])
    assert set_ranking(c, w) == ["T > V > A", "T > V > A"]


def test_sample_correlations_match_scipy():
    rng = np.random.default_rng(3)
    x, y = rng.normal(size=50), rng.normal(size=50)
    boot = rng.integers(0, 50, size=(4, 50))
    r = sample_correlations(x, y, boot)
    assert r["spearman"] == pytest.approx(spearmanr(x, y).statistic)
    assert r["kendall"] == pytest.approx(kendalltau(x, y).statistic)
    assert r["spearman_draws"][1] == pytest.approx(spearmanr(x[boot[1]], y[boot[1]]).statistic)


def test_difference_is_paired_on_shared_draws():
    a = {"estimate": 0.8, "draws": np.array([0.8, 0.82, 0.79])}
    b = {"estimate": 0.7, "draws": np.array([0.71, 0.72, 0.70])}
    d = difference(a, b)
    assert d["difference"] == pytest.approx(0.1) and d["result"] == "higher"


def test_g4_rule():
    hi, lo, ns = {"result": "higher"}, {"result": "lower"}, {"result": "not significant"}
    assert g4({"zero": hi, "mean": hi, "noise_medium": hi}, [0.7, 0.8]) == "PASS"
    assert g4({"zero": hi, "mean": ns, "noise_medium": hi}, [0.7, 0.8]) == "NEEDS-JUDGEMENT"
    assert g4({"zero": hi, "mean": lo, "noise_medium": hi}, [0.7, 0.8]) == "FAIL"
    assert g4({"zero": hi, "mean": hi, "noise_medium": hi}, [0.49, 0.6]) == "FAIL"   # floor not met
    assert g4({"zero": hi, "mean": hi, "noise_medium": hi}, [0.5, 0.6]) == "FAIL"    # must lie entirely above 0.5
