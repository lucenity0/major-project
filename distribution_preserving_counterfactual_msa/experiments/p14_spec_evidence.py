"""P14 evidence for CANDIDATE_SPEC.md thresholds, from TRAINING and VALIDATION rows only (no test row is touched).

Decision rule, fixed in this docstring before the script was first run:
- delta (minimum opposite-side magnitude of the candidate's target label) = 0.4, fixed a priori: at least two
  CH-SIMS label steps on the opposite side of the original's estimated attribute. delta = 0.6 is reported for
  information only.
- epsilon (non-target consistency, |l_k(c) - s_k(x)| <= epsilon) = the smallest value in {0.4, 0.6, 0.8} for which
  at least 80% of VALIDATION originals are matched in stage S1 or S2 (non-target constraint satisfied) for every
  modality; if no value reaches 80%, epsilon = 0.8 and this is recorded.
- Probe ridge alpha per modality: lowest validation MSE over {0.1, 1, 10, 100, 1000, 10000}.

    .venv/Scripts/python -m experiments.p14_spec_evidence
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

import numpy as np
import pandas as pd

from common import features as F
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from interventions.counterfactual import LABEL_KEY, MODALITIES, CandidateSelector, Pool, fit_probe

ALPHAS = [0.1, 1.0, 10.0, 100.0, 1000.0, 10000.0]
DELTAS = [0.4, 0.6]
EPSILONS = [0.4, 0.6, 0.8]
COVERAGE_MIN = 0.80


def build(manifest: pd.DataFrame, labels: pd.DataFrame, z: dict[str, np.ndarray]) -> tuple[Pool, dict[str, Any], np.ndarray]:
    clips = pd.read_csv(PROJECT_ROOT / "results/p01_audit_ch_sims/raw_clip_manifest.csv", usecols=["id", "duration_s"])
    duration = manifest[["id"]].merge(clips, on="id", how="left")["duration_s"].to_numpy(dtype=float)
    train = np.flatnonzero(F.usable(manifest, "train"))
    pool = Pool(index=train, video=manifest["video_id"].to_numpy()[train],
                labels={k: labels[k].to_numpy()[train] for k in ("T", "A", "V")},
                tokens=manifest["text_tokens"].to_numpy()[train], duration=duration[train],
                degenerate=manifest["visual_degenerate"].to_numpy()[train])
    return pool, {"duration": duration}, train


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description="P14 threshold evidence (train/validation only)"))
    config = config_from_args(parser.parse_args(argv))
    with Run("P14", "candidate_replacements", "spec_evidence", config) as run:
        log = run.logger
        manifest = F.load_manifest()
        z = F.load_pooled("z")
        labels = F.load_labels(manifest)
        masks = {s: F.usable(manifest, s) for s in ("train", "valid")}
        sigma = json.loads((PROJECT_ROOT / "results/p13_distribution_shift/shift.json").read_text(encoding="utf-8"))["bandwidth"]

        probes, probe_info = {}, {}
        for m in MODALITIES:
            k = LABEL_KEY[m]
            probes[k], probe_info[m] = fit_probe(z[m][masks["train"]], labels[k].to_numpy()[masks["train"]],
                                                 z[m][masks["valid"]], labels[k].to_numpy()[masks["valid"]], ALPHAS)
            log.info("probe %s: alpha %s, validation r %.3f", m, probe_info[m]["alpha"], probe_info[m]["valid_pearson"])
        pred = {k: probes[k].predict(z[m]) for m, k in LABEL_KEY.items()}  # every row; only train/valid rows are used below

        pool, extra, train_rows = build(manifest, labels, z)
        evidence = []
        for delta in DELTAS:
            for eps in EPSILONS:
                sel = CandidateSelector(z, pool, sigma, delta, eps)
                for split in ("train", "valid"):
                    rows = np.flatnonzero(masks[split])
                    for m in MODALITIES:
                        key = LABEL_KEY[m]
                        out = []
                        for row in rows:
                            dup = set(np.flatnonzero((z[m][train_rows] == z[m][row]).all(axis=1)).tolist())
                            exclude = {int(row)} | {int(train_rows[i]) for i in dup}
                            r = sel.select(int(row), m, manifest.at[row, "video_id"], int(manifest.at[row, "text_tokens"]),
                                           float(extra["duration"][row]), {k: float(pred[k][row]) for k in ("T", "A", "V")}, exclude)
                            c = r["candidate_row"]
                            true_x = {k: float(labels[k].iat[row]) for k in ("T", "A", "V")}
                            true_c = {k: float(labels[k].iat[c]) for k in ("T", "A", "V")} if c is not None else None
                            out.append({**r, "flip": None if c is None else bool(np.sign(true_c[key]) != np.sign(true_x[key])),
                                        "target_change": None if c is None else abs(true_c[key] - true_x[key]),
                                        "nontarget_drift": None if c is None else float(np.mean([abs(true_c[k] - true_x[k]) for k in ("T", "A", "V") if k != key]))})
                        df = pd.DataFrame(out)
                        stages = df["stage"].value_counts(normalize=True).round(4).to_dict()
                        evidence.append({"delta": delta, "epsilon": eps, "split": split, "modality": m, "n": len(df),
                                         "stage_share": stages, "s1_or_s2": float(df["stage"].isin(["S1_same_video", "S2_cross_video"]).mean()),
                                         "same_video_share": float(df["stage"].isin(["S1_same_video", "S3_same_video_no_nontarget_match"]).mean()),
                                         "weak_match_share": float(df["weak_match"].mean()), "distance_median": float(df["distance"].median()),
                                         "flip_rate_true": float(df["flip"].mean()), "target_change_true": float(df["target_change"].mean()),
                                         "nontarget_drift_true": float(df["nontarget_drift"].mean()),
                                         "distinct_candidates": int(df["candidate_row"].nunique())})
                        e = evidence[-1]
                        log.info("d=%.1f e=%.1f %-5s %-6s S1|S2 %.2f same-video %.2f weak %.2f | flip %.2f target %.2f drift %.2f",
                                 delta, eps, split, m, e["s1_or_s2"], e["same_video_share"], e["weak_match_share"],
                                 e["flip_rate_true"], e["target_change_true"], e["nontarget_drift_true"])
        ev = pd.DataFrame(evidence)
        val = ev[(ev["split"] == "valid") & (ev["delta"] == 0.4)]
        ok = [e for e in EPSILONS if (val[val["epsilon"] == e]["s1_or_s2"] >= COVERAGE_MIN).all()]
        chosen_eps = min(ok) if ok else 0.8
        decision = {"delta": 0.4, "epsilon": chosen_eps, "epsilon_rule_met": bool(ok), "coverage_min": COVERAGE_MIN}
        log.info("DECISION (validation evidence only): delta 0.4, epsilon %s (rule met: %s)", chosen_eps, bool(ok))
        res = {"note": "train/validation evidence only; no test row used", "run_id": run.run_id,
               "git_commit": run.meta["environment"]["git"]["commit"], "probe": probe_info, "sigma": sigma,
               "evidence": evidence, "decision": decision}
        write_json(output_dir("results", "P14", "candidate_replacements") / "spec_evidence.json", res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
