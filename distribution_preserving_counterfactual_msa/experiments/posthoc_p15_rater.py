"""Post-hoc (not pre-registered) diagnostic: how to read the P15 inspection result.

Written after P15 was closed by supervisor decision (#16). It cannot change the P15 outcome (unsound) or any rating;
it only describes the committed ratings.
- (1) the evaluator's pace: seconds between the first ratings of consecutive pairs (gaps over 30 min = breaks, dropped)
- (2) discrimination: unsuccessful share, and the share of pairs with C2 and C3 both not "no", by same vs cross video
- (3) sensitivity: unsuccessful pairs per 100 when one criterion is ignored (a "no" on it no longer fails the pair),
      for the evaluator (all modalities) and Saanvi (visual, audio)
- (4) how many criteria are "no" in each unsuccessful pair

    .venv/Scripts/python -m experiments.posthoc_p15_rater
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EVALUATOR = ROOT / "results/p15_manual_inspection/evaluator_results.csv"
SAANVI = ROOT / "results/p15_manual_inspection/inspection_results.csv"
CANDIDATES = ROOT / "results/p14_candidate_replacements/candidates.csv"
OUT = ROOT / "results/posthoc_notes/p15_rater.json"
C = ["c1_target_changes", "c2_unrelated_minimal", "c3_nuisance_minimal", "c4_no_crossmodal_inconsistency"]


def unsuccessful(df: pd.DataFrame, ignore: str | None = None) -> int:
    cols = [c for c in C if c != ignore]
    return int((df[cols] == "no").any(axis=1).sum())


def main() -> int:
    ev = pd.read_csv(EVALUATOR)
    sa = pd.read_csv(SAANVI)
    sa = sa[sa.overall != "not inspected"]
    cand = pd.read_csv(CANDIDATES)[["id", "modality", "same_video"]]
    ev = ev.merge(cand, left_on=["original_id", "modality"], right_on=["id", "modality"], how="left")
    assert ev.same_video.notna().all() and len(ev) == 300

    t = pd.to_datetime(ev.first_rated_at).sort_values()
    gap = t.diff().dt.total_seconds().dropna()
    gap = gap[gap < 1800]
    res: dict = {
        "status": "post-hoc, not pre-registered; cannot change the P15 outcome (unsound) or any rating",
        "evaluator_pace_seconds": {"median": round(float(gap.median()), 1), "p25": round(float(gap.quantile(.25)), 1),
                                   "p75": round(float(gap.quantile(.75)), 1), "pairs_under_20s": int((gap < 20).sum()),
                                   "gaps_counted": int(len(gap))},
        "evaluator_c1_yes_share": {m: round(float((g[C[0]] == "yes").mean()), 2) for m, g in ev.groupby("modality")},
        "evaluator_by_video": {},
        "unsuccessful_ignoring_one_criterion": {},
        "evaluator_no_count_in_unsuccessful_pairs": {},
    }
    for (m, same), g in ev.groupby(["modality", "same_video"]):
        res["evaluator_by_video"].setdefault(m, {})["same_video" if same else "cross_video"] = {
            "pairs": int(len(g)), "unsuccessful": round(float((g.overall == "unsuccessful").mean()), 2),
            "c2_and_c3_not_no": round(float(((g[C[1]] != "no") & (g[C[2]] != "no")).mean()), 2)}
    for who, df in (("evaluator", ev), ("saanvi", sa)):
        for m, g in df.groupby("modality"):
            res["unsuccessful_ignoring_one_criterion"][f"{who}_{m}"] = {
                "as_scored": unsuccessful(g), **{f"ignoring_{c[:2]}": unsuccessful(g, c) for c in C}}
    for m, g in ev.groupby("modality"):
        n = (g[C] == "no").sum(axis=1)
        res["evaluator_no_count_in_unsuccessful_pairs"][m] = {str(k): int(v) for k, v in n[n > 0].value_counts().sort_index().items()}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
