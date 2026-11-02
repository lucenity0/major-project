"""P16 pre-registration step: the "highly reused" candidate cut-off, from TRAINING and VALIDATION reuse only.

Supervisor decision 4 on #16: the cut-off is fixed from training and validation reuse statistics, committed in its
own commit before P16 computes any test result. This script drops every test row of the P14 candidate log before it
computes anything, and touches no feature, label or model.

    .venv/Scripts/python -m experiments.p16_reuse_cutoff

Writes results/p16_compare_distribution_shift/reuse_cutoff.json.
"""
from __future__ import annotations

import argparse
import json
import sys

import numpy as np
import pandas as pd

from analysis.reuse import CUTOFF_PERCENTILE, cutoff, highly_reused, reuse_share, reuse_stats
from common import ch_sims
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir

PROMPT, SLUG, TITLE = "P16", "compare_distribution_shift", "Compare intervention distribution shift"
P14_DIR = PROJECT_ROOT / "results/p14_candidate_replacements"
CONSIDERED = (90, 95)  # percentiles looked at on train/valid before the rule was fixed (see GATE_CRITERIA.md)


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: reuse cut-off (train/valid only)"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "reuse_cutoff", config) as run:
        log = run.logger
        expected = json.loads((P14_DIR / "candidates.json").read_text(encoding="utf-8"))["artifacts"]["candidates.csv"]["sha256"]
        assert ch_sims.sha256_file(P14_DIR / "candidates.csv") == expected, "candidates.csv differs from P14"
        cand = pd.read_csv(P14_DIR / "candidates.csv", dtype={"id": str, "candidate_id": str})
        cand = cand[cand["split"].isin(["train", "valid"])].reset_index(drop=True)  # no test row from here on
        assert set(cand["split"]) == {"train", "valid"} and cand["candidate_id"].notna().all()

        tau = cutoff(cand)
        rho, high = reuse_share(cand), highly_reused(cand, tau)
        stats, considered = {}, {}
        for m in sorted(cand["modality"].unique()):
            mm = cand["modality"] == m
            for split in ("train", "valid"):
                sel = mm & (cand["split"] == split)
                stats.setdefault(m, {})[split] = {**reuse_stats(cand[sel]), "excluded_share": float(high[sel].mean())}
            considered[m] = {str(p): {"tau": float(np.percentile(rho[mm], p)),
                                      **{f"excluded_share_{s}": float((rho[mm & (cand["split"] == s)] > np.percentile(rho[mm], p)).mean())
                                         for s in ("train", "valid")}} for p in CONSIDERED}
            log.info("%-6s tau = %.5f (= %.2f of 457 test originals) | excluded train %.3f valid %.3f", m, tau[m], tau[m] * 457,
                     stats[m]["train"]["excluded_share"], stats[m]["valid"]["excluded_share"])
        res = {"prompt": PROMPT, "step": "pre-registration of the highly-reused cut-off", "run_id": run.run_id,
               "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(), "git_commit": run.meta["environment"]["git"]["commit"],
               "source": "results/p14_candidate_replacements/candidates.csv (train and valid rows only)", "candidates_sha256": expected,
               "rule": f"tau_m = {CUTOFF_PERCENTILE}th percentile (numpy linear) of rho_i over pooled train+valid originals of modality m; "
                       "an original is excluded when rho_s(c_i) > tau_m in its own split",
               "percentile": CUTOFF_PERCENTILE, "tau": tau,
               "tau_in_test_originals": {m: t * 457 for m, t in tau.items()},
               "train_valid_reuse": stats, "considered_percentiles": considered}
        write_json(output_dir("results", PROMPT, SLUG) / "reuse_cutoff.json", res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
