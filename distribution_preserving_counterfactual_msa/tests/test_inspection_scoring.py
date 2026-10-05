import pandas as pd
import pytest

from experiments.p15_score_inspection import classify, score, soundness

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


def test_incomplete_ratings_are_rejected():
    pairs = pd.DataFrame({"pair_id": ["T001", "T002"], "modality": ["text", "text"]})
    ratings = pd.DataFrame({"pair_id": ["T001"], **{c: ["yes"] for c in C}, "notes": [""], "inspector": ["x"]})
    with pytest.raises(ValueError):
        score(ratings, pairs)
