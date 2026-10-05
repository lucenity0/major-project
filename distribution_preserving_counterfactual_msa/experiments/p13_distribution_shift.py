"""P13: distribution shift of the conventional interventions (zero, mean, noise), per analysis/SHIFT_METRICS.md.

Interventions are regenerated exactly as in P10-P12 (same functions, means and RNG seeds); the regenerated noise is
verified by reproducing P12's predictions. Representations are compared in the frozen z-space.

    .venv/Scripts/python -m experiments.p13_distribution_shift
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

import numpy as np
import pandas as pd

from analysis.shift import TrainNeighbours, median_bandwidth, mmd2_with_ci, knn_shift_with_ci
from common import features as F
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed, numpy_rng
from interventions.conventional import NOISE_SEVERITY, gaussian_noise, mean_replace, zero_mask
from models.frozen import FrozenBaseline

PROMPT, SLUG, TITLE = "P13", "distribution_shift", "Measure distribution shift"
SPLIT_COLORS = {"zero": "#2a78d6", "mean": "#eb6834", "noise": "#1baf7a"}
INK, INK_2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: {TITLE}"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "shift", config) as run:
        log = run.logger
        manifest = F.load_manifest()
        masks = {s: F.usable(manifest, s) for s in ("train", "valid", "test")}
        raw = F.load_pooled("raw")
        stats = F.load_normalization()
        r_test = {m: raw[m][masks["test"]] for m in F.MODALITIES}
        means = json.loads((PROJECT_ROOT / "results/p11_mean_replacement/train_means.json").read_text(encoding="utf-8"))
        n = int(masks["test"].sum())
        rng = numpy_rng(derive_seed(0, "bootstrap", PROMPT))
        boot_idx = rng.integers(0, n, size=(int(config["statistics"]["bootstrap_resamples"]), n))

        # regenerated noise must reproduce P12 exactly (same RNG seeds)
        p12 = pd.read_csv(PROJECT_ROOT / "results/p12_noise_intervention/predictions.csv", dtype={"id": str})
        primary = FrozenBaseline.load()
        ids = manifest.loc[masks["test"], "id"].to_numpy()

        conditions = []
        for m in F.MODALITIES:
            conditions.append((m, "zero", "zero", zero_mask(r_test, m)))
            conditions.append((m, "mean", "train_mean", mean_replace(r_test, m, np.asarray(means[m]))))
            for sev in NOISE_SEVERITY:
                r_int = gaussian_noise(r_test, m, stats[m][1], sev)
                ref = p12[(p12["model_seed"] == 0) & (p12["modality"] == m) & (p12["condition"] == sev)].set_index("id").loc[ids, "pred"]
                assert np.abs(primary.predict_raw(r_int) - ref.to_numpy()).max() < 1e-5, (m, sev)
                conditions.append((m, "noise", sev, r_int))
        log.info("regenerated %d intervention conditions; noise reproduces P12 predictions", len(conditions))

        rows, bandwidth, nbrs, z_orig = [], {}, {}, {}
        for m in F.MODALITIES:
            train_z = F.normalize(m, raw[m][masks["train"]], stats)
            bandwidth[m] = median_bandwidth(train_z)
            nbrs[m] = TrainNeighbours(train_z)
            z_orig[m] = F.normalize(m, r_test[m], stats)
            log.info("%s: bandwidth sigma = %.4f (median pairwise distance, %d training rows)", m, bandwidth[m], len(train_z))
            # reference: validation vs test, no intervention
            z_val = F.normalize(m, raw[m][masks["valid"]], stats)
            nv = len(z_val)
            ref_boot_x = numpy_rng(derive_seed(0, "bootstrap", PROMPT, "reference", m)).integers(0, nv, size=boot_idx.shape[:1] + (nv,))
            from analysis.shift import mmd2_from_kernels, rbf
            kxx, kyy, kxy = rbf(z_val, z_val, bandwidth[m]), rbf(z_orig[m], z_orig[m], bandwidth[m]), rbf(z_val, z_orig[m], bandwidth[m])
            est = mmd2_from_kernels(kxx, kyy, kxy)
            draws = []
            for bx, by in zip(ref_boot_x, boot_idx):  # independent resampling of the two unpaired sets
                draws.append(mmd2_from_kernels(kxx[np.ix_(bx, bx)], kyy[np.ix_(by, by)], kxy[np.ix_(bx, by)]))
            dv, dt = nbrs[m].distance(z_val), nbrs[m].distance(z_orig[m])
            kd = dt[boot_idx].mean(1) - dv[ref_boot_x].mean(1)
            rows.append({"modality": m, "intervention": "reference", "condition": "valid_vs_test",
                         "mmd2": est, "mmd2_ci": [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))],
                         "knn_shift": float(dt.mean() - dv.mean()), "knn_shift_ci": [float(np.percentile(kd, 2.5)), float(np.percentile(kd, 97.5))],
                         "d5_x_mean": float(dv.mean()), "d5_y_mean": float(dt.mean())})
        for m, kind, label, r_int in conditions:
            z_int = F.normalize(m, r_int[m], stats)
            mmd2, mmd_ci = mmd2_with_ci(z_orig[m], z_int, bandwidth[m], boot_idx)
            ks, ks_ci, extra = knn_shift_with_ci(z_orig[m], z_int, nbrs[m], boot_idx)
            rows.append({"modality": m, "intervention": kind, "condition": label, "mmd2": mmd2, "mmd2_ci": mmd_ci,
                         "knn_shift": ks, "knn_shift_ci": ks_ci, **extra})
            log.info("%-6s %-5s %-10s MMD2 %.4f [%.4f, %.4f] | kNN shift %+.3f [%+.3f, %+.3f]", m, kind, label, mmd2, *mmd_ci, ks, *ks_ci)
            run.log_metrics(modality=m, intervention=kind, condition=label, mmd2=mmd2, knn_shift=ks)

        # prediction shift / MAE change from P10-P12, for the joint view
        pred = {}
        for prompt_dir in ("p10_zero_masking", "p11_mean_replacement", "p12_noise_intervention"):
            res = json.loads((PROJECT_ROOT / "results" / prompt_dir / "results.json").read_text(encoding="utf-8"))
            for c in res["conditions"]:
                pred[(c["modality"], c["intervention"], c["condition"])] = c["primary"]
        for r in rows:
            p = pred.get((r["modality"], r["intervention"], r["condition"]))
            if p:
                r["prediction_shift"], r["mae_change"] = p["prediction_shift"], p["mae_change"]

        results_dir = output_dir("results", PROMPT, SLUG)
        fig_dir = output_dir("figures", PROMPT, SLUG)
        figs = figure(rows, fig_dir)
        res = {"prompt": PROMPT, "title": TITLE, "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
               "git_commit": run.meta["environment"]["git"]["commit"], "definitions": "analysis/SHIFT_METRICS.md",
               "space": "z-scored pooled representation (frozen training normalisation)", "test_rows": n,
               "bandwidth": bandwidth, "k_neighbours": 5, "bootstrap_resamples": int(boot_idx.shape[0]), "rows": rows, "figures": figs}
        write_json(results_dir / "shift.json", res)
        write_report(results_dir / "report.md", res)
    return 0


def figure(rows: list[dict[str, Any]], fig_dir) -> list[str]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), facecolor=SURFACE, sharey=False)
    order = [("zero", "zero"), ("mean", "train_mean"), ("noise", "mild"), ("noise", "medium"), ("noise", "severe")]
    labels = ["Zero", "Mean", "Noise\nmild", "Noise\nmedium", "Noise\nsevere"]
    for ax, m in zip(axes, ("text", "audio", "visual")):
        ax.set_facecolor(SURFACE)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(AXIS)
        ax.tick_params(colors=MUTED, labelsize=8, length=0)
        ax.yaxis.grid(True, color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        vals = [next(r for r in rows if r["modality"] == m and r["intervention"] == k and r["condition"] == c) for k, c in order]
        x = np.arange(len(vals))
        for i, (v, (k, _)) in enumerate(zip(vals, order)):
            lo, hi = v["mmd2_ci"]
            ax.bar(i, v["mmd2"], width=0.6, color=SPLIT_COLORS[k], linewidth=0)
            # the percentile CI is drawn as given: for near-zero MMD^2 the bootstrap U-statistic is biased upward and
            # the CI can lie above the point estimate (see the P13 log)
            ax.vlines(i, lo, hi, color=INK_2, linewidth=1.2)
            ax.hlines([lo, hi], i - 0.08, i + 0.08, color=INK_2, linewidth=1.2)
        ref = next(r for r in rows if r["modality"] == m and r["intervention"] == "reference")
        ax.axhline(ref["mmd2"], color=MUTED, linestyle="--", linewidth=1)
        ax.text(len(vals) - 0.5, ref["mmd2"], " valid vs test", color=MUTED, fontsize=7, va="bottom", ha="right")
        ax.set_xticks(x, labels)
        ax.set_title(m.capitalize(), color=INK, fontsize=10, loc="left")
    axes[0].set_ylabel("MMD² (unbiased, RBF, z-space)", color=INK_2, fontsize=9)
    fig.suptitle("Distribution shift of conventional interventions (test rows; 95% bootstrap CI)", x=0.01, ha="left", color=INK, fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    path = fig_dir / "mmd_by_intervention.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return [path.relative_to(PROJECT_ROOT).as_posix()]


def write_report(path, res: dict[str, Any]) -> None:
    L = [f"# {PROMPT} — {TITLE}: report", "",
         f"Definitions pre-registered in `{res['definitions']}`; space: {res['space']}; {res['test_rows']} test rows; "
         f"{res['bootstrap_resamples']} paired bootstrap resamples. Run `{res['run_dir']}`, commit `{(res['git_commit'] or '')[:12]}`. "
         "Lower shift does not by itself show better attribution.", "",
         "| Modality | Intervention | MMD² [95% CI] | k-NN distance shift [95% CI] | d₅ original → intervened | Prediction shift | MAE change |",
         "|---|---|---|---|---|---|---|"]
    for r in res["rows"]:
        name = "valid vs test (reference)" if r["intervention"] == "reference" else f"{r['intervention']} ({r['condition']})"
        ps = f"{r['prediction_shift']:.3f}" if "prediction_shift" in r else "—"
        mc = f"{r['mae_change']:+.3f}" if "mae_change" in r else "—"
        L.append(f"| {r['modality']} | {name} | {r['mmd2']:.4f} [{r['mmd2_ci'][0]:.4f}, {r['mmd2_ci'][1]:.4f}] | "
                 f"{r['knn_shift']:+.3f} [{r['knn_shift_ci'][0]:+.3f}, {r['knn_shift_ci'][1]:+.3f}] | {r['d5_x_mean']:.2f} → {r['d5_y_mean']:.2f} | {ps} | {mc} |")
    L += ["", "Bandwidths (median pairwise training distance, z-space): " +
          ", ".join(f"{m} {s:.3f}" for m, s in res["bandwidth"].items()) + ".", "", "Figure: " + ", ".join(f"`{f}`" for f in res["figures"])]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
