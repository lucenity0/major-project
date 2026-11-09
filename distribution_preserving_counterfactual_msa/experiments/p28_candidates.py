"""P28 step 4: the frozen P14 counterfactual candidates on CMU-MOSEI (analysis/EXTERNAL_MOSEI_SPEC.md section 5).

interventions/CANDIDATE_SPEC.md is applied unchanged (same CandidateSelector, delta = epsilon = 0.4, stages S1-S5,
nearest eligible candidate, ties to the lowest row) with one documented substitution: MOSEI has no unimodal labels,
so every modality's attribute is the multimodal label M / 3 (l_T = l_A = l_V = M), for the training candidates and
for the probes. Probes: ridge z_m -> M on the training rows, alpha by validation MSE over the frozen grid.

Originals: the validation and test rows (P28 needs no training originals: no reuse cut-off, no G2/G3). The random
training replacement (CANDIDATE_SPEC section 7) is drawn over all rows in manifest order, as specified, and kept for
the validation and test rows. Nothing about a test original's label is read.

    .venv/Scripts/python -m experiments.p28_candidates

Writes results/p28_external_mosei/{candidates.csv, selection_probes.json, candidates.json} (ids, stages, distances
and flags only; no labels).
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

import numpy as np
import pandas as pd

from common import mosei_features as MF
from common.ch_sims import sha256_file
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed
from experiments.p14_spec_evidence import ALPHAS
from interventions.counterfactual import LABEL_KEY, CandidateSelector, Pool, fit_probe

PROMPT, SLUG = "P28", "external_mosei"
DELTA, EPSILON = 0.4, 0.4  # CANDIDATE_SPEC section 5, frozen


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: MOSEI counterfactual candidates"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "candidates", config) as run:
        log = run.logger
        out_dir = output_dir("results", PROMPT, SLUG)
        man = MF.load_manifest()
        z = MF.load_pooled("z")
        y = MF.load_labels(man).to_numpy(np.float64)
        sigma = json.loads((MF.FEATURE_DIR / "bandwidth.json").read_text(encoding="utf-8"))["bandwidth"]
        assert sha256_file(MF.FEATURE_DIR / "bandwidth.json") == MF.load_spec()["bandwidth"]["sha256"]
        cd = json.loads((out_dir / "clip_durations.json").read_text(encoding="utf-8"))
        assert sha256_file(out_dir / "clip_manifest.csv") == cd["artifacts"]["clip_manifest.csv"]["sha256"]
        clips = pd.read_csv(out_dir / "clip_manifest.csv", dtype={"id": str}).set_index("id")
        man["duration_s"] = clips["duration_s"].reindex(man["id"]).to_numpy()   # ffprobe, P01's measure (H3 nuisance)
        masks = {s: MF.usable(man, s) for s in ("train", "valid", "test")}
        train_rows = np.flatnonzero(masks["train"])

        # selection probes: train fit, validation alpha; target = M for every modality (label substitution)
        probes, info = {}, {}
        for m, k in LABEL_KEY.items():
            probes[k], info[m] = fit_probe(z[m][masks["train"]], y[masks["train"]], z[m][masks["valid"]], y[masks["valid"]], ALPHAS)
            log.info("probe %s -> M: alpha %s, validation r %.3f", m, info[m]["alpha"], info[m]["valid_pearson"])
        pred = {k: probes[k].predict(z[m]) for m, k in LABEL_KEY.items()}
        with open(out_dir / "selection_probes.json", "w", encoding="utf-8", newline="\n") as f:
            json.dump({m: {"target": "M/3 (substitute for the unimodal label)", "alpha": info[m]["alpha"],
                           "valid_pearson": info[m]["valid_pearson"], "coef": probes[LABEL_KEY[m]].coef_.tolist(),
                           "intercept": float(probes[LABEL_KEY[m]].intercept_)} for m in LABEL_KEY}, f)
            f.write("\n")

        ytr = y[train_rows]
        pool = Pool(index=train_rows, video=man["video_id"].to_numpy()[train_rows], labels={"T": ytr, "A": ytr, "V": ytr},
                    tokens=man["text_tokens"].to_numpy()[train_rows], duration=man["duration_s"].to_numpy(dtype=float)[train_rows],
                    degenerate=man["visual_degenerate"].to_numpy()[train_rows])
        selector = CandidateSelector(z, pool, sigma, DELTA, EPSILON)
        ids, split = man["id"].to_numpy(), man["split"].to_numpy()
        evaluated = masks["valid"] | masks["test"]
        rows = []
        for m in LABEL_KEY:
            by_bytes: dict[bytes, list[int]] = {}
            for t in train_rows:
                by_bytes.setdefault(z[m][t].tobytes(), []).append(int(t))
            rng = np.random.default_rng(derive_seed(0, "P14-random", m))
            for row in range(len(man)):  # manifest order, all rows (CANDIDATE_SPEC section 7)
                exclude = {int(row)} | set(by_bytes.get(z[m][row].tobytes(), []))
                allowed = train_rows[~np.isin(train_rows, list(exclude))]
                rand = int(allowed[rng.integers(0, len(allowed))])
                if not evaluated[row]:
                    continue
                r = selector.select(int(row), m, man.at[row, "video_id"], int(man.at[row, "text_tokens"]),
                                    float(man.at[row, "duration_s"]), {k: float(pred[k][row]) for k in ("T", "A", "V")}, exclude)
                c = r["candidate_row"]
                rows.append({"id": ids[row], "split": split[row], "modality": m,
                             "candidate_id": None if c is None else ids[c], "stage": r["stage"],
                             "same_video": None if c is None else bool(man.at[c, "video_id"] == man.at[row, "video_id"]),
                             "distance": round(r["distance"], 6), "matching_score": round(r["matching_score"], 6),
                             "weak_match": r["weak_match"], "direction": int(r["direction"]), "n_eligible": r["n_eligible"],
                             "random_candidate_id": ids[rand],
                             "random_distance": round(float(np.linalg.norm(z[m][rand].astype(np.float64) - z[m][row])), 6)})
            log.info("%s: candidates for %d originals", m, int(evaluated.sum()))
        cand = pd.DataFrame(rows)
        cand.to_csv(out_dir / "candidates.csv", index=False, lineterminator="\n")

        summary: dict[str, Any] = {}
        for m in LABEL_KEY:
            for s in ("valid", "test"):
                d = cand[(cand["modality"] == m) & (cand["split"] == s)]
                summary.setdefault(m, {})[s] = {
                    "n": int(len(d)), "missing": int(d["candidate_id"].isna().sum()),
                    "stage_share": d["stage"].value_counts(normalize=True).round(4).to_dict(),
                    "same_video_share": float(d["same_video"].astype(float).mean()), "weak_match_share": float(d["weak_match"].mean()),
                    "distance_median": float(d["distance"].median()), "random_distance_median": float(d["random_distance"].median()),
                    "n_eligible_median": float(d["n_eligible"].median()), "distinct_candidates": int(d["candidate_id"].nunique()),
                    "max_reuse": int(d["candidate_id"].value_counts().max()) if d["candidate_id"].notna().any() else 0}
                log.info("%-6s %-5s %s", m, s, summary[m][s])
        res = {"prompt": PROMPT, "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
               "git_commit": run.meta["environment"]["git"]["commit"], "spec": "interventions/CANDIDATE_SPEC.md + EXTERNAL_MOSEI_SPEC.md §5",
               "delta": DELTA, "epsilon": EPSILON, "sigma": sigma, "probes": info, "summary": summary,
               "artifacts": {name: {"path": f"results/{PROMPT.lower()}_{SLUG}/{name}", "sha256": sha256_file(out_dir / name)}
                             for name in ("candidates.csv", "selection_probes.json")}}
        write_json(out_dir / "candidates.json", res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
