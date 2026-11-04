import numpy as np
import pytest
from scipy.stats import kendalltau, spearmanr

from analysis.cmc import normalized
from analysis.stability import agreement, vectors, weights
from analysis.wcg import columns, pair_matrices, per_row, row_correlations, uniform, unpaired, wcg


def _profiles(n: int, seed: int) -> tuple[np.ndarray, dict[str, np.ndarray], np.ndarray]:
    """Softmax-like weights and a per-row CMC dict with a few all-zero rows (C undefined)."""
    rng = np.random.default_rng(seed)
    w = rng.dirichlet([4, 4, 4], size=n)
    c = {m: rng.normal(0, 0.3, size=n) for m in ("text", "audio", "visual")}
    for m in c:
        c[m][:3] = 0.0
    return w, c, columns(normalized(c))


def test_wcg_formula_and_range():
    w = np.array([[1 / 3, 1 / 3, 1 / 3], [1.0, 0.0, 0.0], [0.2, 0.3, 0.5]])
    c = np.array([[1 / 3, 1 / 3, 1 / 3], [0.0, 1.0, 0.0], [0.5, 0.3, 0.2]])
    assert wcg(w, c) == pytest.approx([0.0, 2 / 3, 0.2])          # identical, maximal (two vertices), (0.3 + 0 + 0.3) / 3
    assert uniform(c) == pytest.approx([0.0, 4 / 9, (1 / 6 + 1 / 30 + 2 / 15) / 3])
    w_r, _, c_r = _profiles(500, 1)
    g = wcg(w_r, c_r)
    assert np.isnan(g[:3]).all() and (g[3:] >= 0).all() and (g[3:] <= 2 / 3 + 1e-12).all()


def test_per_row_ranking_statistics_use_abs_cmc_and_match_scipy():
    w, c, cn = _profiles(200, 2)
    a = vectors(c)
    r = per_row(w, cn, a)
    for i in range(3, 200):
        assert r["spearman"][i] == pytest.approx(spearmanr(w[i], a[i]).statistic)
        assert r["kendall"][i] == pytest.approx(kendalltau(w[i], a[i], variant="b").statistic)
    assert np.isnan(r["agreement"][:3]).all()                       # all three CMC zero: ranking undefined
    # the ranking of |CMC| is the ranking of C
    ok = np.isfinite(cn[:, 0])
    assert np.array_equal(agreement(w[ok], a[ok])["agreement"], agreement(w[ok], cn[ok])["agreement"])


def test_unpaired_reference_is_the_mean_over_all_row_pairs():
    w, c, cn = _profiles(40, 3)
    a = vectors(c)
    mats = pair_matrices(w, cn, a)
    for k, q in mats.items():
        brute = [per_row(w[i:i + 1], cn[j:j + 1], a[j:j + 1])[k][0] for i in range(40) for j in range(40)]
        assert np.allclose(q.ravel(), brute, equal_nan=True)
        assert unpaired(q) == pytest.approx(np.nanmean(brute))
    # the diagonal holds the paired per-row values
    assert np.allclose(np.diag(mats["wcg"]), per_row(w, cn, a)["wcg"], equal_nan=True)


def test_unpaired_reference_per_resample_equals_explicit_resample():
    w, c, cn = _profiles(30, 4)
    a = vectors(c)
    q = pair_matrices(w, cn, a)["agreement"]
    boot = np.random.default_rng(0).integers(0, 30, size=(5, 30))
    draws = unpaired(q, weights(boot, 30))
    for b, d in zip(boot, draws):
        assert d == pytest.approx(np.nanmean(pair_matrices(w[b], cn[b], a[b])["agreement"]))


def test_row_correlations_skip_undefined_rows_inside_resamples():
    w, c, cn = _profiles(120, 5)
    boot = np.random.default_rng(1).integers(0, 120, size=(20, 120))
    r = row_correlations(w[:, 0], cn[:, 0], boot)
    ok = np.isfinite(cn[:, 0])
    assert r["spearman"] == pytest.approx(spearmanr(w[ok, 0], cn[ok, 0]).statistic)
    assert r["kendall"] == pytest.approx(kendalltau(w[ok, 0], cn[ok, 0]).statistic)
    b = boot[0][ok[boot[0]]]
    assert r["spearman_draws"][0] == pytest.approx(spearmanr(w[b, 0], cn[b, 0]).statistic)
    full = row_correlations(w[3:, 0], cn[3:, 0])                     # no NaN: the vectorised path
    assert full["spearman"] == pytest.approx(r["spearman"])
