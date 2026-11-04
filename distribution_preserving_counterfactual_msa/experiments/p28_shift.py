"""P28 step 6: distribution shift on CMU-MOSEI with the frozen P13 metrics (analysis/SHIFT_METRICS.md), judged by
the G1 rule (rule R1 of Gate G6; EXTERNAL_MOSEI_SPEC section 6).

- X = the original test representations, Y = the intervened ones, per modality, in the MOSEI training z-space.
- MMD^2_u with the RBF kernel and the training median-heuristic bandwidth (features/mosei/bandwidth.json); k-NN
  shift d_5(y) - d_5(x) to the training rows, with a replacement's own training row left out (P14 amendment, P16
  implementation).
- Bootstrap: the shared P28 matrix of 1,000 resamples of the test rows, derive_seed(0, "bootstrap", "P28"); the
  MMD^2 draws are computed from the resample counts (analysis.external.mmd2_draws, equal to the frozen indexed
  U-statistic).
- The comparisons and the G1 rule are P16's functions, unchanged.

    .venv/Scripts/python -m experiments.p28_shift
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

import numpy as np
import pandas as pd

from analysis.external import counts, mmd2_draws
from analysis.shift import TrainNeighbours, mmd2_from_kernels, rbf
from common import mosei_features as MF
from common.ch_sims import sha256_file
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed, numpy_rng
from experiments.p16_compare_distribution_shift import CONDITIONS, ci, comparisons, g1_outcome
from interventions.conventional import NOISE_SEVERITY, gaussian_noise, mean_replace, zero_mask

PROMPT, SLUG = "P28", "external_mosei"


def unequal_mmd2(kxx: np.ndarray, kyy: np.ndarray, kxy: np.ndarray, cx: np.ndarray | None = None,
                 cy: np.ndarray | None = None) -> np.ndarray | float:
    """MMD^2_u between two sets of different sizes (the validation-vs-test reference row); with counts, per resample."""
    if cx is None:
        return mmd2_from_kernels(kxx, kyy, kxy)
    nx, ny = cx.shape[1], cy.shape[1]
    xx = (((cx @ kxx) * cx).sum(1) - cx @ np.diag(kxx)) / (nx * (nx - 1))
    yy = (((cy @ kyy) * cy).sum(1) - cy @ np.diag(kyy)) / (ny * (ny - 1))
    xy = ((cx @ kxy) * cy).sum(1) / (nx * ny)
    return xx + yy - 2.0 * xy


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: MOSEI distribution shift"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "shift", config) as run:
        log = run.logger
        out_dir = output_dir("results", PROMPT, SLUG)
        man = MF.load_manifest()
        raw, stats = MF.load_pooled("raw"), MF.load_normalization()
        assert sha256_file(MF.FEATURE_DIR / "bandwidth.json") == MF.load_spec()["bandwidth"]["sha256"]
        sigma = json.loads((MF.FEATURE_DIR / "bandwidth.json").read_text(encoding="utf-8"))["bandwidth"]
        cj = json.loads((out_dir / "candidates.json").read_text(encoding="utf-8"))
        assert sha256_file(out_dir / "candidates.csv") == cj["artifacts"]["candidates.csv"]["sha256"]
        cand = pd.read_csv(out_dir / "candidates.csv", dtype={"id": str, "candidate_id": str, "random_candidate_id": str})
        test, train, valid = (np.flatnonzero(MF.usable(man, s)) for s in ("test", "train", "valid"))
        ids = man["id"].to_numpy()
        row_of = pd.Series(np.arange(len(man)), index=man["id"])
        pos_in_train = pd.Series(np.arange(len(train)), index=train)
        n = len(test)
        resamples = int(config["statistics"]["bootstrap_resamples"])
        boot = numpy_rng(derive_seed(0, "bootstrap", PROMPT)).integers(0, n, size=(resamples, n))
        cnt = counts(boot, n)
        vboot = numpy_rng(derive_seed(0, "bootstrap", PROMPT, "valid")).integers(0, len(valid), size=(resamples, len(valid)))
        vcnt = counts(vboot, len(valid))
        r_test = {m: raw[m][test] for m in MF.MODALITIES}
        blocks: dict[str, dict[str, Any]] = {}
        comp, reference = {}, {}
        for m in MF.MODALITIES:
            train_z = MF.normalize(m, raw[m][train], stats)
            nbrs = TrainNeighbours(train_z)
            x = MF.normalize(m, r_test[m], stats)
            cm = cand[(cand["split"] == "test") & (cand["modality"] == m)].set_index("id").loc[ids[test]]
            assert cm["candidate_id"].notna().all() and len(cm) == n
            c_rows, rand_rows = row_of.loc[cm["candidate_id"]].to_numpy(), row_of.loc[cm["random_candidate_id"]].to_numpy()
            ys = {"zero": (MF.normalize(m, zero_mask(r_test, m)[m], stats), None),
                  "mean": (MF.normalize(m, mean_replace(r_test, m, stats[m][0])[m], stats), None)}
            for sev in NOISE_SEVERITY:
                ys[f"noise_{sev}"] = (MF.normalize(m, gaussian_noise(r_test, m, stats[m][1], sev)[m], stats), None)
            ys["proposed"] = (MF.normalize(m, raw[m][c_rows], stats), pos_in_train.loc[c_rows].to_numpy())
            ys["random"] = (MF.normalize(m, raw[m][rand_rows], stats), pos_in_train.loc[rand_rows].to_numpy())
            kxx = rbf(x, x, sigma[m])
            dx = nbrs.distance(x)
            blocks[m] = {}
            for key in CONDITIONS:
                y, own = ys[key]
                kyy, kxy = rbf(y, y, sigma[m]), rbf(x, y, sigma[m])
                dy = nbrs.distance(y, own)
                blocks[m][key] = {"mmd2": mmd2_from_kernels(kxx, kyy, kxy), "mmd2_draws": mmd2_draws(kxx, kyy, kxy, cnt),
                                  "knn_shift": float((dy - dx).mean()), "knn_draws": (dy - dx)[boot].mean(axis=1),
                                  "d5_x_mean": float(dx.mean()), "d5_y_mean": float(dy.mean())}
                b = blocks[m][key]
                log.info("%-6s %-13s MMD2 %.4f [%.4f, %.4f] | kNN shift %+.3f [%+.3f, %+.3f]", m, key, b["mmd2"], *ci(b["mmd2_draws"]),
                         b["knn_shift"], *ci(b["knn_draws"]))
                del kyy, kxy
            comp[m] = comparisons(blocks[m])
            for r in comp[m]:
                log.info("%-6s proposed - %-12s dMMD2 %+.4f [%+.4f, %+.4f] %s | dkNN %+.3f [%+.3f, %+.3f] %s", m, r["versus"],
                         r["delta_mmd2"], *r["delta_mmd2_ci"], r["mmd2_result"], r["delta_knn"], *r["delta_knn_ci"], r["knn_result"])
            # validation-vs-test reference row (natural variation; P13)
            xv = MF.normalize(m, raw[m][valid], stats)
            kvv, kvt = rbf(xv, xv, sigma[m]), rbf(xv, x, sigma[m])
            dv = nbrs.distance(xv)
            mm = unequal_mmd2(kvv, kxx, kvt)
            md = unequal_mmd2(kvv, kxx, kvt, vcnt, cnt)
            kd = dx[boot].mean(axis=1) - dv[vboot].mean(axis=1)
            reference[m] = {"mmd2": float(mm), "mmd2_ci": ci(md), "knn_shift": float(dx.mean() - dv.mean()), "knn_ci": ci(kd)}
            log.info("%-6s valid-vs-test reference: MMD2 %.4f %s, kNN %+.3f %s", m, mm, ci(md), reference[m]["knn_shift"], ci(kd))
            del kxx, kvv, kvt
        gate = g1_outcome(comp)
        log.info("R1 (G1 rule on MOSEI): %s (%d of 9 significantly lower, %d significantly higher; secondary ok %s)", gate["outcome"],
                 gate["primary_lower_count"], gate["primary_higher_count"], gate["secondary_not_significantly_higher"])
        strip = {m: {k: {q.replace("_draws", "_ci"): (ci(v) if q.endswith("_draws") else v) for q, v in b.items()} for k, b in blocks[m].items()} for m in blocks}
        res = {"prompt": PROMPT, "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
               "git_commit": run.meta["environment"]["git"]["commit"], "test_rows": n, "bootstrap_resamples": resamples,
               "bootstrap_seed": f"derive_seed(0, 'bootstrap', '{PROMPT}')", "bandwidth": sigma,
               "conditions": strip, "comparisons": comp, "reference_valid_vs_test": reference, "r1_g1_rule": gate}
        write_json(out_dir / "shift.json", res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
