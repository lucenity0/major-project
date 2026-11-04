import ast

import numpy as np
import pandas as pd
import pytest

from analysis.sensitivity import SEVERITIES, per_sample
from common.paths import PROJECT_ROOT
from corruption.occlusion import (CLS_ID, SEP_ID, SEVERITY, block, draws, keep_mask, pooled_frames, removed_steps,
                                  steps, text_ids)


def test_severities_are_the_preregistered_fractions():
    assert SEVERITY == {"mild": 0.25, "medium": 0.50, "severe": 0.75}
    assert SEVERITIES == ("mild", "medium", "severe")


@pytest.mark.parametrize("T, expected", [(1, (0, 0, 0)), (2, (1, 1, 1)), (3, (1, 2, 2)), (4, (1, 2, 3)),
                                         (10, (3, 5, 8)), (147, (37, 74, 110))])
def test_removed_steps_round_half_up_and_always_keep_one_step(T, expected):
    assert tuple(removed_steps(T, SEVERITY[s]) for s in SEVERITIES) == expected
    with pytest.raises(ValueError):
        removed_steps(0, 0.5)


def test_blocks_stay_in_bounds_and_are_nested_across_severities():
    rng = np.random.default_rng(1)
    for _ in range(5000):
        T, u = int(rng.integers(1, 400)), float(rng.random())
        spans = []
        for s in SEVERITIES:
            start, k = block(T, SEVERITY[s], u)
            assert 0 <= start <= T - k and k <= max(T - 1, 0)
            spans.append(set(range(start, start + k)))
        assert spans[0] <= spans[1] <= spans[2]
    assert block(10, 0.5, 0.0) == (0, 5) and block(10, 0.5, 0.999999) == (5, 5)
    with pytest.raises(ValueError):
        block(10, 0.5, 1.0)


def test_pooled_frames_averages_the_remaining_frames_and_is_exact_without_removal():
    frames = np.arange(12, dtype=np.float32).reshape(6, 2)
    assert pooled_frames(frames, 1, 3) == pytest.approx(frames[[0, 4, 5]].mean(axis=0))
    assert np.array_equal(pooled_frames(frames, 0, 0), np.asarray(frames, dtype=np.float64).mean(axis=0))
    assert keep_mask(6, 1, 3).tolist() == [True, False, False, False, True, True]
    with pytest.raises(ValueError):
        keep_mask(6, 4, 3)


def test_text_ids_keep_cls_and_sep_and_remove_a_content_block():
    ids = np.array([CLS_ID, 11, 12, 13, 14, SEP_ID])
    assert steps("text", ids) == 4 and steps("audio", np.zeros((7, 3))) == 7
    assert text_ids(ids, 1, 2).tolist() == [CLS_ID, 11, 14, SEP_ID]
    assert text_ids(ids, 0, 0).tolist() == ids.tolist()
    with pytest.raises(ValueError):
        text_ids(np.array([CLS_ID, SEP_ID]), 0, 0)


def test_draws_are_reproducible_uniform_and_differ_between_modalities():
    a, b = draws("text", 2281), draws("text", 2281)
    assert np.array_equal(a, b) and a.min() >= 0 and a.max() < 1
    assert not np.array_equal(a, draws("audio", 2281))
    assert np.array_equal(draws("visual", 10), draws("visual", 2281)[:10])


def test_corruption_code_is_separate_from_the_interventions():
    for path in (PROJECT_ROOT / "corruption").glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        names = [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
        names += [n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
        assert not [x for x in names if x.split(".")[0] == "interventions"], path.name


def test_cs_is_the_loss_change_under_corruption():
    ids = ["a", "b", "c"]
    y = pd.Series([0.6, 0.6, -0.4], index=ids)
    rows = [{"id": i, "split": "test", "model_seed": 0, "modality": "none", "severity": "none", "pred": p}
            for i, p in zip(ids, [0.5, 0.0, 1.5])]
    for s in SEVERITIES:
        for m in ("text", "audio", "visual"):
            rows += [{"id": i, "split": "test", "model_seed": 0, "modality": m, "severity": s, "pred": p}
                     for i, p in zip(ids, [-0.2, 0.6, 2.0])]
    rows += [{"id": "a", "split": "valid", "model_seed": 0, "modality": "none", "severity": "none", "pred": 9.0}]
    out_ids, cs = per_sample(pd.DataFrame(rows), y, 0, "test")
    assert out_ids.tolist() == ids
    assert cs["medium"]["visual"] == pytest.approx([0.7, -0.6, 0.0])
