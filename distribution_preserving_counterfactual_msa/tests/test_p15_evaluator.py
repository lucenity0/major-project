import re

import numpy as np
import pandas as pd

from experiments import p15_viewer as viewer
from experiments.p15_build_evaluator_package import QUESTIONS, build_records, clip_name
from experiments.p15_prepare_inspection import QUESTIONS as A1_QUESTIONS
from experiments.p15_prepare_inspection import render_html as amendment1_page
from experiments.p15_score_evaluator import cohen_kappa, kappa_with_ci, normalise, score, validity_checks

C = viewer.CRIT


def test_kappa_known_values():
    a = np.array(["yes", "yes", "no", "no"])
    assert cohen_kappa(a, a, ("yes", "partly", "no")) == 1.0
    assert cohen_kappa(a, a[::-1], ("yes", "partly", "no")) == -1.0
    assert np.isnan(cohen_kappa(np.array(["yes"] * 3), np.array(["yes"] * 3), ("yes", "partly", "no")))
    ci = kappa_with_ci(a, a, ("yes", "partly", "no"), 200, 0)
    assert ci["kappa"] == 1.0 and ci["observed_agreement"] == 1.0


def _pairs():
    ids = [f"{m[0].upper()}{k:03d}" for m in ("text", "audio", "visual") for k in (1, 2)]
    return pd.DataFrame({"pair_id": ids, "modality": [m for m in ("text", "audio", "visual") for _ in (1, 2)],
                         "original_id": [f"video_0001$_${k:04d}" for k in range(6)],
                         "candidate_id": [f"video_0002$_${k:04d}" for k in range(6)]})


def _saanvi(pairs, visual=("yes", "no")):
    s = pairs.copy()
    for c in C:
        s[c] = ""
    s.loc[s.modality == "visual", C] = [[visual[0]] * 4, [visual[1]] * 4]
    s["overall"] = ""
    s.loc[s.modality == "visual", "overall"] = ["successful", "unsuccessful"]
    return s


def _ev(pairs, value="yes", span_min=90):
    e = pairs.copy()
    for c in C:
        e[c] = value
    t0 = pd.Timestamp("2026-10-16T08:00:00Z")
    e["first_rated_at"] = [(t0 + pd.Timedelta(minutes=span_min * k / (len(e) - 1))).isoformat() for k in range(len(e))]
    e["last_rated_at"] = e["first_rated_at"]
    e["notes"], e["inspector"] = "", "Evaluator"
    return normalise(e)


def test_checks_pass_and_score_original_rule():
    pairs = _pairs()
    ev = _ev(pairs)
    checks = validity_checks(ev, pairs, _saanvi(pairs))
    assert checks["passed"], checks
    _, out = score(ev, pairs, _saanvi(pairs), 200)
    assert out["outcome_original_protocol"] == "sound"
    assert set(out["per_modality"]) == {"text", "audio", "visual"}
    assert "overall" in out["visual_agreement_with_saanvi"]


def test_checks_reject_copied_visual_ratings_and_short_span():
    pairs = _pairs()
    sv = _saanvi(pairs, visual=("yes", "yes"))
    assert not validity_checks(_ev(pairs), pairs, sv)["independence"]          # identical to Saanvi's visual
    assert not validity_checks(_ev(pairs, span_min=20), pairs, _saanvi(pairs))["independence"]  # under 60 min
    incomplete = _ev(pairs)
    incomplete.loc[0, C[0]] = ""
    assert not validity_checks(incomplete, pairs, _saanvi(pairs))["complete"]


def test_evaluator_page_wording_and_records():
    assert QUESTIONS["visual"] == A1_QUESTIONS["visual"]  # comparable with Saanvi's visual ratings
    assert clip_name("video_0001$_$0020") == "clips/video_0001_0020.mp4"
    pairs = _pairs()
    tx = pd.Series({sid: "测试" for sid in pd.concat([pairs.original_id, pairs.candidate_id])})
    recs = build_records(pairs, tx)
    assert [r["modality"] for r in recs][:2] == ["text", "text"] and recs[0]["original_transcript"] == "测试"


def test_pages_keep_each_raters_answers_separate():
    page = viewer.render_html([], packet="x", questions={}, guide={}, note="", show_transcripts=True)
    assert 'localStorage.getItem(NS + rater' in page and 'localStorage.setItem(NS + rater' in page
    assert "first_rated_at" in page and "last_rated_at" in page
    a1 = amendment1_page([{"pair_id": "A001", "modality": "audio", "original_id": "a", "candidate_id": "b",
                           "original_clip": "x.mp4", "candidate_clip": "y.mp4"}])
    assert '"transcripts": false' in a1 and not re.search(r"[一-鿿]", a1)
