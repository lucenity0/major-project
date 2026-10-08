"""P15 POST-HOC diagnostics of the manual inspection.

NOT pre-registered and cannot change the P15 outcome (interventions/INSPECTION_PROTOCOL.md decides it). Written after
the scored ratings came out unsound, to show the supervisor which criteria and which kinds of candidate drive the
unsuccessful pairs. Descriptive counts only; no re-scoring and no alternative rule.

D1  Among the unsuccessful pairs of each modality: how many have each criterion rated "no", and how many have it as
    the only "no".
D2  Unsuccessful share and the per-criterion "no" share, by candidate source from P14 (same source video or not,
    and selection stage).

    .venv/Scripts/python -m experiments.p15_posthoc_diagnostics
"""
from __future__ import annotations

import argparse
import sys
from typing import Any

import pandas as pd

from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from experiments.p15_score_inspection import CRIT, INSPECTED

PROMPT, SLUG = "P15", "manual_inspection"


def group_stats(d: pd.DataFrame) -> dict[str, Any]:
    return {"n": int(len(d)), "unsuccessful": float((d["overall"] == "unsuccessful").mean()),
            "no_share": {c: float((d[c] == "no").mean()) for c in CRIT}}


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description="P15: post-hoc inspection diagnostics"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "posthoc", config) as run:
        out = output_dir("results", PROMPT, SLUG)
        r = pd.read_csv(out / "inspection_results.csv", dtype=str, keep_default_na=False)
        cand = pd.read_csv(PROJECT_ROOT / "results/p14_candidate_replacements/candidates.csv", dtype=str)
        r = r[r["modality"].isin(INSPECTED)].merge(cand[["id", "modality", "stage", "same_video"]],
                                                    left_on=["original_id", "modality"], right_on=["id", "modality"],
                                                    how="left", validate="one_to_one")
        assert r["stage"].notna().all()
        res: dict[str, Any] = {"run_id": run.run_id, "status": "POST-HOC, not pre-registered; cannot change the P15 outcome"}
        L = ["# P15 — Post-hoc diagnostics (NOT pre-registered)", "",
             "Written after the scored ratings came out unsound. Descriptive only; the P15 outcome is decided by "
             "`interventions/INSPECTION_PROTOCOL.md` and is not changed by anything here.", ""]
        for m in INSPECTED:
            d = r[r["modality"] == m]
            u = d[d["overall"] == "unsuccessful"]
            only = u[CRIT].eq("no").sum(axis=1) == 1
            d1 = {c: {"no": int((u[c] == "no").sum()), "only_no": int(((u[c] == "no") & only).sum())} for c in CRIT}
            d2 = {"same_video": {k: group_stats(g) for k, g in d.groupby("same_video")},
                  "stage": {k: group_stats(g) for k, g in d.groupby("stage")}}
            res[m] = {"unsuccessful": int(len(u)), "D1_criteria_among_unsuccessful": d1, "D2_by_candidate_source": d2}
            L += [f"## {m.capitalize()} ({len(u)} of {len(d)} unsuccessful)", "",
                  "| Criterion | rated \"no\" among unsuccessful | the only \"no\" |", "|---|---:|---:|"]
            L += [f"| {c} | {v['no']} | {v['only_no']} |" for c, v in d1.items()]
            L += ["", "| Candidate source (P14) | n | unsuccessful | C3 \"no\" | C4 \"no\" |", "|---|---:|---:|---:|---:|"]
            for key, label in (("same_video", "same source video = "), ("stage", "stage ")):
                for k, s in d2[key].items():
                    L.append(f"| {label}{k} | {s['n']} | {s['unsuccessful']:.0%} | {s['no_share'][CRIT[2]]:.0%} | {s['no_share'][CRIT[3]]:.0%} |")
            L.append("")
        write_json(out / "posthoc_diagnostics.json", res)
        (out / "posthoc_diagnostics.md").write_text("\n".join(L), encoding="utf-8")
        run.logger.info("post-hoc diagnostics written (%s)", {m: res[m]["unsuccessful"] for m in INSPECTED})
    return 0


if __name__ == "__main__":
    sys.exit(main())
