import pandas as pd
import pytest

from experiments.p15_score_inspection import classify, overall_outcome, score, soundness

C = ["c1_target_changes", "c2_unrelated_minimal", "c3_nuisance_minimal", "c4_no_crossmodal_inconsistency"]


def row(c1, c2, c3, c4):
    return pd.Series(dict(zip(C, (c1, c2, c3, c4))))


def test_overall_class_rule():
    assert classify(row("yes", "yes", "yes", "yes")) == "successful"
    assert classify(row("yes", "partly", "yes", "yes")) == "partially successful"
    assert classify(row("partly", "yes", "yes", "yes")) == "partially successful"
    assert classify(row("no", "yes", "yes", "yes")) == "unsuccessful"
    assert classify(row("yes", "yes", "no", "yes")) == "unsuccessful"


def test_soundness_thresholds():
    assert soundness(0.30) == "sound" and soundness(0.31) == "NEEDS-JUDGEMENT"
    assert soundness(0.50) == "NEEDS-JUDGEMENT" and soundness(0.51) == "unsound"


def test_p15_outcome_uses_visual_and_audio_only():
    assert overall_outcome(["sound", "sound"]) == "sound"
    assert overall_outcome(["sound", "NEEDS-JUDGEMENT"]) == "NEEDS-JUDGEMENT"
    assert overall_outcome(["NEEDS-JUDGEMENT", "unsound"]) == "unsound"


def _pairs():
    return pd.DataFrame({"pair_id": ["V001", "V002", "A001", "A002", "T001"],
                         "modality": ["visual", "visual", "audio", "audio", "text"]})


def _ratings(ids, values):
    return pd.DataFrame({"pair_id": ids, **{c: [v[k] for v in values] for k, c in enumerate(C)},
                         "notes": [""] * len(ids), "inspector": ["x"] * len(ids)})


def test_text_is_not_inspected_and_audio_is_labelled_non_semantic():
    ratings = _ratings(["V001", "V002", "A001", "A002"], ["yyyy", "nyyy", "yyyy", "yppy"])
    ratings[C] = ratings[C].replace({"y": "yes", "p": "partly", "n": "no"})
    df, out = score(ratings, _pairs())
    assert df.set_index("pair_id").at["T001", "overall"] == "not inspected"
    assert out["per_modality"]["text"]["outcome"] == "not inspected"
    assert out["per_modality"]["audio"]["label"] == "audio (non-semantic aspects only)"
    assert "not assessed — requires a fluent Mandarin evaluator" in df.set_index("pair_id").at["A001", "scope"]
    assert out["per_modality"]["visual"]["outcome"] == "NEEDS-JUDGEMENT"  # 1 of 2 unsuccessful = 50%
    assert out["per_modality"]["audio"]["outcome"] == "sound"
    assert out["outcome"] == "NEEDS-JUDGEMENT"


def test_incomplete_ratings_are_rejected():
    ratings = _ratings(["V001"], [["yes"] * 4])
    with pytest.raises(ValueError):
        score(ratings, _pairs())


def test_rated_text_pairs_are_rejected():
    ratings = _ratings(["V001", "V002", "A001", "A002", "T001"], [["yes"] * 4] * 5)
    with pytest.raises(ValueError):
        score(ratings, _pairs())
