"""Attribution stability (P20), as pre-registered in analysis/STABILITY_SPEC.md and Gate G4 (analysis/GATE_CRITERIA.md).

For a test row, an intervention and a frozen model, the attribution vector is a = (|CMC_T|, |CMC_A|, |CMC_V|); its
ordering is the modality ranking (the ordering of the normalized contribution C_m, CMC_SPEC §4). A ranking is undefined
when all three entries are equal, and every comparison it enters is NaN. Two rankings are compared over the modality
pairs (T, A), (T, V), (A, V) with
- pairwise ranking agreement  PA = share of the three pairs ordered the same way (a tie agrees only with a tie)
- Kendall tau-b               sum sgn(a_j - a_k) sgn(b_j - b_k) / sqrt(untied pairs of a * untied pairs of b)
- Spearman rho                Pearson correlation of the average ranks
"""
from __future__ import annotations

from itertools import combinations
from typing import Any

import numpy as np
from scipy.stats import kendalltau, rankdata

from analysis.cmc import MODALITIES
from analysis.semantic import ci, significance

PAIRS = ((0, 1), (0, 2), (1, 2))                      # (T, A), (T, V), (A, V)
PAIR_NAMES = ("text-audio", "text-visual", "audio-visual")
STATS = ("spearman", "kendall", "agreement")
CHANCE = {"spearman": 0.0, "kendall": 0.0, "agreement": 0.5}  # two independent uniformly random strict rankings
SHORT = {"text": "T", "audio": "A", "visual": "V"}


def vectors(c: dict[str, np.ndarray]) -> np.ndarray:
    """(n, 3) attribution vectors |CMC_m| in MODALITIES order, from one intervention's per-row CMC."""
    return np.abs(np.column_stack([np.asarray(c[m], dtype=np.float64) for m in MODALITIES]))


def defined(a: np.ndarray) -> np.ndarray:
    """True where the ranking is defined (not all three entries equal)."""
    return ~((a[:, 0] == a[:, 1]) & (a[:, 1] == a[:, 2]))


def pair_signs(a: np.ndarray) -> np.ndarray:
    """(n, 3) signs sgn(a_j - a_k) for the modality pairs (T, A), (T, V), (A, V)."""
    return np.column_stack([np.sign(a[:, j] - a[:, k]) for j, k in PAIRS])


def agreement(a: np.ndarray, b: np.ndarray) -> dict[str, np.ndarray]:
    """Per-row Spearman rho, Kendall tau-b and pairwise ranking agreement of two (n, 3) attribution arrays; NaN where
    either ranking is undefined."""
    ok = defined(a) & defined(b)
    sa, sb = pair_signs(a), pair_signs(b)
    pa = (sa == sb).mean(axis=1)
    den = np.sqrt((sa != 0).sum(axis=1) * (sb != 0).sum(axis=1))
    tau = (sa * sb).sum(axis=1) / np.where(ok, den, 1.0)
    ra, rb = rankdata(a, axis=1), rankdata(b, axis=1)
    ra, rb = ra - ra.mean(axis=1, keepdims=True), rb - rb.mean(axis=1, keepdims=True)
    den = np.sqrt((ra ** 2).sum(axis=1) * (rb ** 2).sum(axis=1))
    rho = (ra * rb).sum(axis=1) / np.where(ok, den, 1.0)
    nan = np.where(ok, 1.0, np.nan)
    return {"spearman": rho * nan, "kendall": tau * nan, "agreement": pa * nan}


def _rowmean(x: np.ndarray) -> np.ndarray:
    """Mean over columns ignoring NaN; NaN where a row has no finite value."""
    k = np.isfinite(x).sum(axis=1)
    return np.where(k > 0, np.nansum(x, axis=1) / np.maximum(k, 1), np.nan)


def seed_stability(vecs: list[np.ndarray]) -> dict[str, Any]:
    """Agreement of the per-row modality ranking between every unordered pair of models (STABILITY_SPEC §4).

    Returns, per statistic, the per-row mean over evaluable model pairs ('per_row', NaN for a row with none) and the
    (n, pairs) matrix ('per_pair'); 'modality_pairs' holds the per-row same-order share of each modality pair."""
    pairs = list(combinations(range(len(vecs)), 2))
    per_pair = {st: np.column_stack([agreement(vecs[i], vecs[j])[st] for i, j in pairs]) for st in STATS}
    same = []
    for i, j in pairs:
        ok = defined(vecs[i]) & defined(vecs[j])
        same.append(np.where(ok[:, None], pair_signs(vecs[i]) == pair_signs(vecs[j]), np.nan))
    same = np.stack(same, axis=2)                       # (n, 3 modality pairs, model pairs)
    return {"pairs": pairs, "per_pair": per_pair, "per_row": {st: _rowmean(per_pair[st]) for st in STATS},
            "modality_pairs": {name: _rowmean(same[:, q, :]) for q, name in enumerate(PAIR_NAMES)}}


def weights(boot: np.ndarray, n: int) -> np.ndarray:
    """(resamples, n) number of times each row occurs in each bootstrap resample."""
    w = np.zeros((boot.shape[0], n))
    np.add.at(w, (np.arange(boot.shape[0])[:, None], boot), 1.0)
    return w


def order_shares(a: np.ndarray, w: np.ndarray | None = None) -> np.ndarray:
    """(3 modality pairs, 3 orders >, <, =) shares over the rows with a defined ranking; with w (resamples, n) one
    such matrix per resample."""
    s, d = pair_signs(a), defined(a).astype(np.float64)
    onehot = np.stack([(s == o) for o in (1, -1, 0)], axis=2).astype(np.float64) * d[:, None, None]
    if w is None:
        return onehot.sum(axis=0) / d.sum()
    return np.einsum("bn,nqo->bqo", w, onehot) / (w @ d)[:, None, None]


def population_reference(vecs: list[np.ndarray], w: np.ndarray | None = None) -> np.ndarray | float:
    """Expected PA between the rankings of two independently drawn rows under two different models, averaged over the
    model pairs (STABILITY_SPEC §4); per resample when w is given."""
    p = [order_shares(v, w) for v in vecs]
    vals = [(p[i] * p[j]).sum(axis=(-2, -1)) / 3 for i, j in combinations(range(len(vecs)), 2)]
    out = np.mean(vals, axis=0)
    return float(out) if w is None else out


def set_ranking(c_norm: dict[str, np.ndarray], w: np.ndarray | None = None) -> str | list[str]:
    """Set-level modality ranking by the mean normalized contribution C_m over defined rows, e.g. 'T > V > A'; with w,
    one ranking per resample."""
    c = np.column_stack([np.asarray(c_norm[m], dtype=np.float64) for m in MODALITIES])
    d = np.isfinite(c[:, 0])
    if w is None:
        means = np.nanmean(c[d], axis=0)[None, :]
    else:
        means = (w @ np.where(d[:, None], c, 0.0)) / (w @ d.astype(np.float64))[:, None]
    names = [" > ".join(SHORT[MODALITIES[k]] for k in np.argsort(-row, kind="stable")) for row in means]
    return names[0] if w is None else names


def sample_correlations(x: np.ndarray, y: np.ndarray, boot: np.ndarray | None = None) -> dict[str, Any]:
    """Spearman rho and Kendall tau-b across rows between two per-row CMC vectors; with boot, also per resample."""
    def rho(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        ru, rv = rankdata(u, axis=-1), rankdata(v, axis=-1)
        ru, rv = ru - ru.mean(axis=-1, keepdims=True), rv - rv.mean(axis=-1, keepdims=True)
        return (ru * rv).sum(axis=-1) / np.sqrt((ru ** 2).sum(axis=-1) * (rv ** 2).sum(axis=-1))

    out: dict[str, Any] = {"spearman": float(rho(x, y)), "kendall": float(kendalltau(x, y).statistic)}
    if boot is not None:
        out["spearman_draws"] = rho(x[boot], y[boot])
        out["kendall_draws"] = np.array([kendalltau(x[b], y[b]).statistic for b in boot])
    return out


def difference(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    """a - b of two bootstrap estimates computed on the same resamples (paired); significance from the CI vs 0."""
    c = ci(np.asarray(a["draws"]) - np.asarray(b["draws"]))
    return {"difference": float(a["estimate"] - b["estimate"]), "ci": c, "result": significance(c)}


def g4(deltas: dict[str, dict[str, Any]], proposed_ci: list[float], floor: float = CHANCE["agreement"]) -> str:
    """Gate G4 (GATE_CRITERIA.md): PASS if every proposed - conventional difference is significantly > 0 and the
    proposed CI lies entirely above the chance floor; FAIL if any is significantly < 0 or the floor is not met;
    NEEDS-JUDGEMENT otherwise."""
    above = proposed_ci[0] > floor
    if any(d["result"] == "lower" for d in deltas.values()) or not above:
        return "FAIL"
    if all(d["result"] == "higher" for d in deltas.values()):
        return "PASS"
    return "NEEDS-JUDGEMENT"
