"""P15 POST-HOC scale-direction check of the Mandarin-fluent evaluator's ratings.

POST-HOC, NOT pre-registered, and it CANNOT change the P15 outcome. P15 was closed (not passed) by supervisor decision
(Phase 2 Review 2, 2026-10-27; issue #16). The supervisor allowed swapping yes<->no only if it were confirmed that the
evaluator used the scale backwards. This script reproduces the evidence posted on #16 that it is not confirmed.
Nothing is reversed, re-scored or dropped: the reversals below are hypothetical counterfactual readings, reported only
to show what they would imply.

S1  C3 and C2 "no" share by candidate source (P14 same_video), per modality, as rated and if yes<->no were reversed.
S2  Median P14 feature distance (original -> candidate, target modality) by C3 rating, per modality.
S3  Per-criterion visual agreement with Saanvi's Amendment 1 ratings, as rated and with the evaluator reversed.
S4  Class shares per modality under a full C1-C4 reversal and a C2-C4-only reversal, and what the unchanged rule
    (interventions/INSPECTION_PROTOCOL.md, Amendment 2) would give. Not applied.

Every number is compared with the table posted on #16 (rounded as posted); a mismatch exits with code 3.

    .venv/Scripts/python -m experiments.p15_scale_direction_check

Writes results/p15_manual_inspection/scale_direction_check.{json,md}.
"""
from __future__ import annotations

import argparse
import sys
from typing import Any

import pandas as pd

from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from experiments.p15_score_inspection import CLASSES, CRIT, classify, soundness

PROMPT, SLUG = "P15", "manual_inspection"
MODALITIES = ("text", "audio", "visual")
FLIP = {"yes": "no", "no": "yes", "partly": "partly"}
SHORT = dict(zip(CRIT, ("C1", "C2", "C3", "C4")))
SOURCE = {True: "same-video", False: "cross-video"}
STATUS = "POST-HOC, not pre-registered; cannot change the P15 outcome; nothing is reversed or re-scored"

# The numbers posted on #16 (lucenity0, supervisor decision 2026-10-27), rounded as posted.
EXPECTED = {
    "c3_no_pct": {("text", True): 43, ("audio", True): 50, ("visual", True): 71,
                  ("text", False): 94, ("audio", False): 99, ("visual", False): 92},
    "visual_median_distance_by_c3": {"yes": 11.1, "partly": 16.7, "no": 18.6},
    "visual_agreement_pct": {"as rated": {"C1": 74, "C3": 48, "C4": 64}, "reversed": {"C1": 10, "C3": 13, "C4": 9}},
    "full_reversal_unsuccessful_pct_range": (98, 100),
    "c2_c4_reversal_outcome": "sound",
}


def reverse(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    out = df.copy()
    for c in cols:
        out[c] = out[c].map(FLIP)
    out["overall"] = out.apply(classify, axis=1)
    return out


def class_shares(df: pd.DataFrame) -> dict[str, Any]:
    per = {}
    for m in MODALITIES:
        d = df[df["modality"] == m]
        shares = {k: float((d["overall"] == k).mean()) for k in CLASSES}
        per[m] = {"n": int(len(d)), "shares": shares, "rule_would_give": soundness(shares["unsuccessful"])}
    outcomes = [per[m]["rule_would_give"] for m in MODALITIES]
    overall = "sound" if all(o == "sound" for o in outcomes) else ("unsound" if "unsound" in outcomes else "NEEDS-JUDGEMENT")
    return {"per_modality": per, "evaluator_outcome_rule_would_give": overall}


def pct(x: float) -> int:
    return int(round(100 * x))


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description="P15: post-hoc scale-direction check"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "scale_check", config) as run:
        out = output_dir("results", PROMPT, SLUG)
        ev = pd.read_csv(out / "evaluator_results.csv", dtype=str, keep_default_na=False)
        sa = pd.read_csv(out / "inspection_results.csv", dtype=str, keep_default_na=False)
        cand = pd.read_csv(PROJECT_ROOT / "results/p14_candidate_replacements/candidates.csv", dtype=str)
        cand = cand[["id", "modality", "candidate_id", "same_video", "distance"]].rename(
            columns={"id": "original_id", "candidate_id": "p14_candidate_id"})
        ev = ev.merge(cand, on=["original_id", "modality"], how="left", validate="one_to_one")
        assert len(ev) == 300 and ev["same_video"].notna().all() and (ev["candidate_id"] == ev["p14_candidate_id"]).all()
        assert (ev.apply(classify, axis=1) == ev["overall"]).all(), "committed classes do not follow the rule"
        ev["same_video"] = ev["same_video"].map({"True": True, "False": False})
        ev["distance"] = ev["distance"].astype(float)
        rev = reverse(ev, CRIT)

        res: dict[str, Any] = {"run_id": run.run_id, "status": STATUS, "S1_no_share_by_source": {},
                               "S2_median_distance_by_c3": {}}
        for m in MODALITIES:
            d, r = ev[ev["modality"] == m], rev[rev["modality"] == m]
            res["S1_no_share_by_source"][m] = {
                SOURCE[k]: {"n": int(len(g)),
                            **{f"{SHORT[c]}_no": {"as_rated": float((g[c] == "no").mean()),
                                                  "if_reversed": float((r.loc[g.index, c] == "no").mean())}
                               for c in (CRIT[2], CRIT[1])}}
                for k, g in d.groupby("same_video")}
            res["S2_median_distance_by_c3"][m] = {
                v: {"n": int((d[CRIT[2]] == v).sum()), "median_distance": float(d.loc[d[CRIT[2]] == v, "distance"].median())}
                for v in ("yes", "partly", "no") if (d[CRIT[2]] == v).any()}

        vis = ev[ev["modality"] == "visual"].set_index("pair_id")
        vis_rev = rev[rev["modality"] == "visual"].set_index("pair_id")
        sv = sa[sa["modality"] == "visual"].set_index("pair_id").loc[vis.index]
        assert sv[CRIT].isin(list(FLIP)).all(axis=None)
        res["S3_visual_agreement_with_saanvi"] = {
            "n": int(len(vis)),
            "as_rated": {SHORT[c]: float((vis[c] == sv[c]).mean()) for c in CRIT},
            "evaluator_reversed": {SHORT[c]: float((vis_rev[c] == sv[c]).mean()) for c in CRIT}}
        res["S4_class_shares"] = {"as_rated": class_shares(ev), "full_reversal_C1_C4": class_shares(rev),
                                  "reversal_C2_C4_only": class_shares(reverse(ev, CRIT[1:]))}

        # Compare with #16, rounded as posted.
        s1, s2, s3, s4 = (res[k] for k in ("S1_no_share_by_source", "S2_median_distance_by_c3",
                                           "S3_visual_agreement_with_saanvi", "S4_class_shares"))
        checks = []
        for (m, sv_), exp in EXPECTED["c3_no_pct"].items():
            checks.append((f"C3 'no' {SOURCE[sv_]} {m} (%)", exp, pct(s1[m][SOURCE[sv_]]["C3_no"]["as_rated"])))
        for v, exp in EXPECTED["visual_median_distance_by_c3"].items():
            checks.append((f"visual median distance, C3 {v}", exp, round(s2["visual"][v]["median_distance"], 1)))
        for mode, key in (("as rated", "as_rated"), ("reversed", "evaluator_reversed")):
            for c, exp in EXPECTED["visual_agreement_pct"][mode].items():
                checks.append((f"visual agreement {c}, {mode} (%)", exp, pct(s3[key][c])))
        full = [pct(s4["full_reversal_C1_C4"]["per_modality"][m]["shares"]["unsuccessful"]) for m in MODALITIES]
        checks.append(("full reversal: unsuccessful range (%)", list(EXPECTED["full_reversal_unsuccessful_pct_range"]),
                       [min(full), max(full)]))
        checks.append(("C2-C4-only reversal: outcome the rule would give", EXPECTED["c2_c4_reversal_outcome"],
                       s4["reversal_C2_C4_only"]["evaluator_outcome_rule_would_give"]))
        res["comparison_with_issue_16"] = [{"item": i, "posted": e, "reproduced": g, "match": e == g} for i, e, g in checks]
        res["all_match"] = all(c["match"] for c in res["comparison_with_issue_16"])

        L = ["# P15 — Scale-direction check (POST-HOC, NOT pre-registered)", "",
             "P15 was closed, not passed, by supervisor decision (Phase 2 Review 2, 2026-10-27, #16). The supervisor allowed "
             "swapping yes↔no only if it were confirmed that the evaluator used the scale backwards. This check reproduces "
             "the evidence posted on #16. It **cannot change the P15 outcome**: nothing is reversed, re-scored or dropped, "
             "and the reversed readings below are hypothetical.", "",
             f"Inputs: `evaluator_results.csv` (evaluator, 300 pairs), `inspection_results.csv` (Saanvi, Amendment 1), "
             f"`results/p14_candidate_replacements/candidates.csv` (`same_video`, `distance`). Run `{run.run_id}`.", "",
             "## S1 — \"no\" share by candidate source (P14 `same_video`)", "",
             "A same-video candidate should look and sound more similar, so C3 (nuisance minimal) should be \"no\" less often "
             "for same-video than for cross-video candidates. Reversed, the order would flip.", "",
             "| Modality | Source | n | C3 \"no\" as rated | C3 \"no\" if reversed | C2 \"no\" as rated | C2 \"no\" if reversed |",
             "|---|---|---:|---:|---:|---:|---:|"]
        for m in MODALITIES:
            for src in ("same-video", "cross-video"):
                g = s1[m][src]
                L.append(f"| {m} | {src} | {g['n']} | {g['C3_no']['as_rated']:.0%} | {g['C3_no']['if_reversed']:.0%} "
                         f"| {g['C2_no']['as_rated']:.0%} | {g['C2_no']['if_reversed']:.0%} |")
        L += ["", "## S2 — Median P14 feature distance by C3 rating", "",
              "Distance is P14's original → candidate distance in the target modality's feature space (not comparable "
              "across modalities). As rated, the closest candidates should be the C3 \"yes\"s; reversed, they would be the \"no\"s.", "",
              "| Modality | C3 yes | C3 partly | C3 no |", "|---|---|---|---|"]
        for m in MODALITIES:
            cell = {v: (f"{s2[m][v]['median_distance']:.1f} (n={s2[m][v]['n']})" if v in s2[m] else "–")
                    for v in ("yes", "partly", "no")}
            L.append(f"| {m} | {cell['yes']} | {cell['partly']} | {cell['no']} |")
        L += ["", f"## S3 — Visual agreement with Saanvi (n = {s3['n']})", "",
              "| | C1 | C2 | C3 | C4 |", "|---|---:|---:|---:|---:|",
              "| as rated | " + " | ".join(f"{s3['as_rated'][c]:.0%}" for c in SHORT.values()) + " |",
              "| evaluator reversed (yes↔no) | " + " | ".join(f"{s3['evaluator_reversed'][c]:.0%}" for c in SHORT.values()) + " |",
              "", "## S4 — Class shares under hypothetical reversals (not applied)", "",
              "| Reading | Modality | successful | partially successful | unsuccessful | rule would give |",
              "|---|---|---:|---:|---:|---|"]
        for name, label in (("as_rated", "as rated (the recorded result)"), ("full_reversal_C1_C4", "full reversal C1–C4"),
                            ("reversal_C2_C4_only", "C2–C4-only reversal")):
            for m in MODALITIES:
                p = s4[name]["per_modality"][m]
                L.append(f"| {label} | {m} | " + " | ".join(f"{p['shares'][k]:.0%}" for k in CLASSES)
                         + f" | {p['rule_would_give']} |")
            L.append(f"| {label} | **evaluator outcome** | | | | **{s4[name]['evaluator_outcome_rule_would_give']}** |")
        L += ["", "## Comparison with the numbers posted on #16", "", "| Item | Posted | Reproduced | Match |", "|---|---|---|---|"]
        L += [f"| {c['item']} | {c['posted']} | {c['reproduced']} | {'✅' if c['match'] else '❌'} |"
              for c in res["comparison_with_issue_16"]]
        L += ["", f"**All match: {'yes' if res['all_match'] else 'NO — stop and report'}.**", ""]
        if res["all_match"]:
            L += ["## Reading", "",
                  "As rated, same-video candidates are judged more similar (fewer C3 \"no\"s) in all three modalities, and "
                  "in visual the closer candidates get more C3 \"yes\"s, as expected for a correctly oriented scale (text "
                  "and audio have too few C3 \"yes\"s for the distance ordering to say anything). The visual ratings also "
                  "agree with Saanvi's far more often than a reversed reading would. A full reversal would make almost every pair unsuccessful (C1 "
                  "becomes \"no\"). Only a C2–C4-only reversal would give \"sound\", and that is the reading the source and "
                  "agreement checks rule out. The recorded outcome stays **unsound**.", ""]
        write_json(out / "scale_direction_check.json", res)
        (out / "scale_direction_check.md").write_text("\n".join(L), encoding="utf-8")
        run.logger.info("scale-direction check written; all match #16: %s", res["all_match"])
        if not res["all_match"]:
            run.logger.error("mismatch with #16: %s", [c for c in res["comparison_with_issue_16"] if not c["match"]])
    return 0 if res["all_match"] else 3


if __name__ == "__main__":
    sys.exit(main())
