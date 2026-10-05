"""P15: score the HUMAN inspector's ratings with the pre-registered rules (interventions/INSPECTION_PROTOCOL.md).

Run only after the inspector has exported data/processed/p15_inspection/inspection_ratings.csv.

    .venv/Scripts/python -m experiments.p15_score_inspection

Writes results/p15_manual_inspection/{inspection_results.csv, summary.json, report.md} and a figure.
inspection_results.csv holds pair/sample ids, the inspector's ratings and the computed class (no transcripts).
"""
from __future__ import annotations

import argparse
import sys
from typing import Any

import pandas as pd

from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir

PROMPT, SLUG = "P15", "manual_inspection"
RATINGS = PROJECT_ROOT / "data" / "processed" / "p15_inspection" / "inspection_ratings.csv"
CRIT = ["c1_target_changes", "c2_unrelated_minimal", "c3_nuisance_minimal", "c4_no_crossmodal_inconsistency"]
VALID = {"yes", "partly", "no"}


def classify(r: pd.Series) -> str:
    """Overall class, computed from C1-C4 exactly as pre-registered."""
    if r["c1_target_changes"] == "no" or any(r[c] == "no" for c in CRIT[1:]):
        return "unsuccessful"
    if r["c1_target_changes"] == "yes" and all(r[c] == "yes" for c in CRIT[1:]):
        return "successful"
    return "partially successful"


def soundness(unsuccessful_share: float) -> str:
    if unsuccessful_share <= 0.30:
        return "sound"
    if unsuccessful_share > 0.50:
        return "unsound"
    return "NEEDS-JUDGEMENT"


def score(ratings: pd.DataFrame, pairs: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    df = pairs.merge(ratings[["pair_id", *CRIT, "notes", "inspector"]], on="pair_id", how="left")
    for c in CRIT:
        df[c] = df[c].fillna("").astype(str).str.strip().str.lower()
    missing = df[~df[CRIT].isin(VALID).all(axis=1)]["pair_id"].tolist()
    if missing:
        raise ValueError(f"{len(missing)} pairs are not fully rated (yes/partly/no): {missing[:10]} ...")
    df["overall"] = df.apply(classify, axis=1)
    out: dict[str, Any] = {"inspector": sorted(set(df["inspector"].dropna().astype(str)) - {""}), "per_modality": {}}
    for m, d in df.groupby("modality"):
        share = d["overall"].value_counts(normalize=True).to_dict()
        out["per_modality"][m] = {"n": int(len(d)),
                                   "share": {k: float(share.get(k, 0.0)) for k in ("successful", "partially successful", "unsuccessful")},
                                   "criteria": {c: d[c].value_counts().to_dict() for c in CRIT},
                                   "outcome": soundness(float(share.get("unsuccessful", 0.0)))}
    outcomes = [v["outcome"] for v in out["per_modality"].values()]
    out["outcome"] = "sound" if all(o == "sound" for o in outcomes) else ("unsound" if "unsound" in outcomes else "NEEDS-JUDGEMENT")
    return df, out


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description="P15: score the human inspection"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "score", config) as run:
        out = output_dir("results", PROMPT, SLUG)
        pairs = pd.read_csv(out / "inspection_pairs.csv", dtype=str)
        ratings = pd.read_csv(RATINGS, dtype=str, encoding="utf-8-sig", keep_default_na=False)
        df, summary = score(ratings, pairs)
        df.to_csv(out / "inspection_results.csv", index=False, lineterminator="\n")
        write_json(out / "summary.json", {"run_id": run.run_id, "protocol": "interventions/INSPECTION_PROTOCOL.md", **summary})
        L = ["# P15 — Manual inspection: results", "", f"Inspector: {', '.join(summary['inspector']) or 'not recorded'}. "
             "Ratings by a human (Claude did not rate any pair). Classes computed from C1–C4 by the pre-registered rule.", "",
             f"## Outcome: **{summary['outcome']}**", "",
             "| Modality | n | Successful | Partially successful | Unsuccessful | Outcome |", "|---|---:|---:|---:|---:|---|"]
        for m, v in summary["per_modality"].items():
            s = v["share"]
            L.append(f"| {m} | {v['n']} | {s['successful']:.0%} | {s['partially successful']:.0%} | {s['unsuccessful']:.0%} | {v['outcome']} |")
        L += ["", "Soundness rule (pre-registered): unsuccessful ≤ 30% sound; > 50% unsound; otherwise NEEDS-JUDGEMENT."]
        (out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
        run.logger.info("P15 outcome: %s %s", summary["outcome"], {m: v["outcome"] for m, v in summary["per_modality"].items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
