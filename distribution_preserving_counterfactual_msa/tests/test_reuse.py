import pandas as pd
import pytest

from analysis.reuse import cutoff, highly_reused, reuse_share, reuse_stats


def _cand(split, modality, candidates):
    return pd.DataFrame({"id": [f"{split}{modality}{i}" for i in range(len(candidates))], "split": split,
                         "modality": modality, "candidate_id": candidates})


def test_reuse_share_is_counted_within_split_and_modality():
    cand = pd.concat([_cand("train", "text", ["a", "a", "b", "c"]), _cand("valid", "text", ["a", "b"]),
                      _cand("train", "audio", ["a", "b", "c", "d"])], ignore_index=True)
    assert reuse_share(cand).tolist() == [0.5, 0.5, 0.25, 0.25, 0.5, 0.5, 0.25, 0.25, 0.25, 0.25]


def test_reuse_stats_and_top_k_share():
    s = reuse_stats(_cand("test", "text", ["a"] * 6 + ["b"] * 3 + ["c"]))
    assert s["distinct_candidates"] == 3 and s["max_reuse"] == 6
    assert s["top_k_share"]["1"] == 0.6 and s["top_k_share"]["5"] == 1.0
    assert s["reuse_distribution"]["6-10"] == {"candidates": 1, "originals_share": 0.6}


def test_cutoff_refuses_test_rows_and_excludes_strictly_above():
    train = _cand("train", "text", ["a"] * 3 + ["b"] * 2 + [f"s{i}" for i in range(35)])
    with pytest.raises(ValueError):
        cutoff(pd.concat([train, _cand("test", "text", ["a"])]))
    tau = cutoff(train)
    assert tau["text"] == pytest.approx(0.05)  # 90th percentile of the per-original shares
    high = highly_reused(train, tau)
    assert high.tolist() == [True] * 3 + [False] * 37  # "b" sits exactly on the cut-off and is kept
