"""P04: descriptive quality checks of the frozen P03 features. Descriptive only: nothing computed here is used
to change preprocessing or any later method choice (protocol Prompt 4; test-split numbers are reported, not used).

    .venv/Scripts/python -m experiments.p04_feature_quality

Writes results/p04_feature_quality/{quality.json, report.md, outliers.csv} and three figures in
figures/p04_feature_quality/. Fixed descriptive thresholds: |z| > 5 (outlying value), |r| > 0.95 (redundant
pair), |SMD| > 0.2 (split difference), |skew| > 2 and excess kurtosis > 7 (strongly non-normal dimension).
"""
from __future__ import annotations

import argparse
import sys
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import kurtosis, skew
from sklearn.decomposition import PCA

from common import features as F
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir

PROMPT, SLUG, TITLE = "P04", "feature_quality", "Check feature quality"
SPLITS = ("train", "valid", "test")
Z_OUT, R_RED, SMD_DIFF, SKEW_MAX, KURT_MAX = 5.0, 0.95, 0.2, 2.0, 7.0
SPLIT_COLORS = {"train": "#2a78d6", "valid": "#eb6834", "test": "#1baf7a"}  # dataviz reference palette, slots 1-3
INK, INK_2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"


def describe(v: np.ndarray) -> dict[str, float]:
    v = np.asarray(v, dtype=np.float64)
    return {"n": int(v.size), "mean": float(v.mean()), "std": float(v.std(ddof=1)) if v.size > 1 else 0.0,
            "min": float(v.min()), "median": float(np.median(v)), "max": float(v.max())}


def quality(m: str, raw: np.ndarray, z: np.ndarray, masks: dict[str, np.ndarray], manifest: pd.DataFrame) -> dict[str, Any]:
    tr = masks["train"]
    zt = z[tr].astype(np.float64)
    out: dict[str, Any] = {"dimension": int(z.shape[1]), "rows": {s: int(masks[s].sum()) for s in SPLITS}}
    out["missing"] = int(manifest[f"missing_{m}"].sum())
    # distributions (train), per dimension
    sk, ku = skew(zt, axis=0), kurtosis(zt, axis=0)  # excess kurtosis
    raw_sd = raw[tr].astype(np.float64).std(axis=0)
    out["train_dimension_shape"] = {
        "skew": describe(sk), "excess_kurtosis": describe(ku),
        "dims_abs_skew_gt_2": int((np.abs(sk) > SKEW_MAX).sum()), "dims_kurtosis_gt_7": int((ku > KURT_MAX).sum()),
        "raw_std_range": [float(raw_sd.min()), float(raw_sd.max())], "near_constant_dims": int((raw_sd < 1e-6).sum()),
    }
    # norms and outliers per split (z uses training statistics)
    max_abs = np.abs(z.astype(np.float64)).max(axis=1)
    norms = np.linalg.norm(z.astype(np.float64), axis=1)
    out["per_split"] = {s: {
        "z_norm": describe(norms[masks[s]]),
        "max_abs_z": describe(max_abs[masks[s]]),
        "samples_with_abs_z_gt_5": int((max_abs[masks[s]] > Z_OUT).sum()),
        "share_values_abs_z_gt_5": float((np.abs(z[masks[s]]) > Z_OUT).mean()),
    } for s in SPLITS}
    # redundancy and dimensionality (train)
    if z.shape[1] > 1:
        corr = np.corrcoef(zt, rowvar=False)
        iu = np.triu_indices_from(corr, k=1)
        out["redundant_pairs_abs_r_gt_0.95"] = int((np.abs(corr[iu]) > R_RED).sum())
        out["dimension_pairs"] = int(len(iu[0]))
    ev = PCA(svd_solver="full").fit(zt).explained_variance_ratio_.cumsum()
    out["pca_components_for"] = {"80%": int(np.searchsorted(ev, 0.80) + 1), "90%": int(np.searchsorted(ev, 0.90) + 1),
                                 "95%": int(np.searchsorted(ev, 0.95) + 1)}
    # split comparability: standardized mean difference of each dimension vs train (z has train sd = 1)
    out["smd_vs_train"] = {}
    for s in ("valid", "test"):
        zs = z[masks[s]].astype(np.float64)
        pooled = np.sqrt((zt.var(axis=0, ddof=1) + zs.var(axis=0, ddof=1)) / 2)
        smd = (zs.mean(axis=0) - zt.mean(axis=0)) / np.where(pooled > 0, pooled, 1)
        out["smd_vs_train"][s] = {"abs_smd": describe(np.abs(smd)), "dims_abs_smd_gt_0.2": int((np.abs(smd) > SMD_DIFF).sum())}
        out.setdefault("_smd_arrays", {})[s] = smd
    out["_max_abs"] = max_abs
    return out


def style(ax) -> None:
    ax.set_facecolor(SURFACE)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(colors=MUTED, labelsize=8, length=0)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def figures(z: dict[str, np.ndarray], masks: dict[str, np.ndarray], q: dict[str, Any], fig_dir) -> list[str]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    paths = []
    # 1. PCA (fitted on train) PC1 vs PC2 by split
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), facecolor=SURFACE)
    for ax, m in zip(axes, F.MODALITIES):
        style(ax)
        ax.xaxis.grid(True, color=GRID, linewidth=0.8)
        pca = PCA(n_components=2, svd_solver="full").fit(z[m][masks["train"]].astype(np.float64))
        for s in SPLITS:
            p = pca.transform(z[m][masks[s]].astype(np.float64))
            ax.scatter(p[:, 0], p[:, 1], s=9, color=SPLIT_COLORS[s], alpha=0.55, linewidths=0, label=f"{s} (n={masks[s].sum()})")
        evr = pca.explained_variance_ratio_
        ax.set_xlabel(f"PC1 ({evr[0]:.1%})", color=INK_2, fontsize=9)
        ax.set_ylabel(f"PC2 ({evr[1]:.1%})", color=INK_2, fontsize=9)
        ax.set_title(f"{m.capitalize()} ({z[m].shape[1]}-d)", color=INK, fontsize=10, loc="left")
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="upper right", ncol=3, frameon=False, fontsize=9, labelcolor=INK_2, markerscale=2)
    fig.suptitle("Pooled features projected on the training-split PCA, by official split", x=0.01, ha="left", color=INK, fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    paths.append(fig_dir / "pca_by_split.png")
    fig.savefig(paths[-1], dpi=150, facecolor=SURFACE)
    plt.close(fig)

    # 2. per-sample max |z| by split (outliers), log scale, threshold line
    fig, axes = plt.subplots(1, 3, figsize=(13, 4), facecolor=SURFACE, sharey=True)
    for ax, m in zip(axes, F.MODALITIES):
        style(ax)
        data = [q[m]["_max_abs"][masks[s]] for s in SPLITS]
        bp = ax.boxplot(data, widths=0.5, patch_artist=True, showfliers=True,
                        flierprops={"marker": "o", "markersize": 3, "markeredgewidth": 0, "alpha": 0.6})
        for patch, s, fl in zip(bp["boxes"], SPLITS, bp["fliers"]):
            patch.set_facecolor(SPLIT_COLORS[s])
            patch.set_alpha(0.8)
            patch.set_edgecolor(SURFACE)
            fl.set_markerfacecolor(SPLIT_COLORS[s])
        for k in ("medians",):
            for line in bp[k]:
                line.set_color(INK)
        ax.axhline(Z_OUT, color=MUTED, linestyle="--", linewidth=1)
        ax.text(3.45, Z_OUT, " |z| = 5", color=MUTED, fontsize=8, va="bottom", ha="right")
        ax.set_yscale("log")
        ax.set_xticks([1, 2, 3], [f"{s}\n{q[m]['per_split'][s]['samples_with_abs_z_gt_5']} > 5" for s in SPLITS])
        ax.set_title(f"{m.capitalize()}", color=INK, fontsize=10, loc="left")
    axes[0].set_ylabel("Largest |z| in the sample (log)", color=INK_2, fontsize=9)
    fig.suptitle("Per-sample largest standardized value (training statistics), by split", x=0.01, ha="left", color=INK, fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    paths.append(fig_dir / "max_abs_z_by_split.png")
    fig.savefig(paths[-1], dpi=150, facecolor=SURFACE)
    plt.close(fig)

    # 3. per-dimension |SMD| of valid and test vs train
    fig, axes = plt.subplots(1, 3, figsize=(13, 4), facecolor=SURFACE)
    for ax, m in zip(axes, F.MODALITIES):
        style(ax)
        bins = np.linspace(0, max(0.45, max(np.abs(q[m]["_smd_arrays"][s]).max() for s in ("valid", "test")) + 0.02), 30)
        for s in ("valid", "test"):
            ax.hist(np.abs(q[m]["_smd_arrays"][s]), bins=bins, histtype="step", linewidth=2, color=SPLIT_COLORS[s],
                    label=f"{s} vs train ({q[m]['smd_vs_train'][s]['dims_abs_smd_gt_0.2']} dims > 0.2)")
        ax.axvline(SMD_DIFF, color=MUTED, linestyle="--", linewidth=1)
        ax.set_xlabel("|standardized mean difference| per dimension", color=INK_2, fontsize=9)
        ax.set_title(f"{m.capitalize()} ({z[m].shape[1]} dims)", color=INK, fontsize=10, loc="left")
        ax.legend(frameon=False, fontsize=8, labelcolor=INK_2)
    axes[0].set_ylabel("Dimensions", color=INK_2, fontsize=9)
    fig.suptitle("Split comparability: per-dimension difference from the training split", x=0.01, ha="left", color=INK, fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    paths.append(fig_dir / "split_smd.png")
    fig.savefig(paths[-1], dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return [p.relative_to(PROJECT_ROOT).as_posix() for p in paths]


def write_report(path, res: dict[str, Any]) -> None:
    q = res["modalities"]
    L = [f"# {PROMPT} — {TITLE}: report", "",
         f"Descriptive checks of the frozen P03 features (run `{res['run_dir']}`, commit `{(res['git_commit'] or 'unknown')[:12]}`). "
         "Nothing here changes preprocessing or any later choice; test-split numbers are reported only.", "",
         "## Summary", "",
         "| Modality | Dim | Rows (train/valid/test) | Missing | Degenerate visual | PCA dims for 90% var | Redundant pairs (|r|>0.95) | Non-normal dims (|skew|>2 or kurt>7) |",
         "|---|---:|---|---:|---|---:|---|---|"]
    for m in F.MODALITIES:
        x = q[m]
        rows = "/".join(str(x["rows"][s]) for s in SPLITS)
        red = f"{x.get('redundant_pairs_abs_r_gt_0.95', 0)} of {x.get('dimension_pairs', 0):,}"
        shape = x["train_dimension_shape"]
        deg = "/".join(str(res["degenerate"][s]) for s in SPLITS) if m == "visual" else "—"
        L.append(f"| {m} | {x['dimension']} | {rows} | {x['missing']} | {deg} | {x['pca_components_for']['90%']} | {red} | "
                 f"{shape['dims_abs_skew_gt_2']} skew / {shape['dims_kurtosis_gt_7']} kurt |")
    L += ["", "## Outliers (z with training statistics)", "",
          "| Modality | Split | Samples with any |z| > 5 | Share of values |z| > 5 | Median max |z| | Largest |z| |",
          "|---|---|---:|---:|---:|---:|"]
    for m in F.MODALITIES:
        for s in SPLITS:
            p = q[m]["per_split"][s]
            L.append(f"| {m} | {s} | {p['samples_with_abs_z_gt_5']} ({p['samples_with_abs_z_gt_5'] / q[m]['rows'][s]:.1%}) | "
                     f"{p['share_values_abs_z_gt_5']:.3%} | {p['max_abs_z']['median']:.2f} | {p['max_abs_z']['max']:.1f} |")
    L += ["", "The 10 most extreme samples per modality are listed in `outliers.csv` (descriptive; nothing is removed).", "",
          "## Split comparability (per-dimension standardized mean difference vs train)", "",
          "| Modality | Valid: median / max |SMD| | Valid dims > 0.2 | Test: median / max |SMD| | Test dims > 0.2 |", "|---|---|---:|---|---:|"]
    for m in F.MODALITIES:
        v, t = q[m]["smd_vs_train"]["valid"], q[m]["smd_vs_train"]["test"]
        L.append(f"| {m} | {v['abs_smd']['median']:.3f} / {v['abs_smd']['max']:.3f} | {v['dims_abs_smd_gt_0.2']} | "
                 f"{t['abs_smd']['median']:.3f} / {t['abs_smd']['max']:.3f} | {t['dims_abs_smd_gt_0.2']} |")
    L += ["", "## Norm of the z-scored representation", "", "| Modality | Train | Valid | Test |", "|---|---|---|---|"]
    for m in F.MODALITIES:
        L.append(f"| {m} | " + " | ".join(f"{q[m]['per_split'][s]['z_norm']['mean']:.2f} ± {q[m]['per_split'][s]['z_norm']['std']:.2f}"
                                          for s in SPLITS) + " |")
    L += ["", "## Figures", ""] + [f"- `{p}`" for p in res["figures"]]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description="P04: descriptive feature quality checks"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "quality", config) as run:
        manifest = F.load_manifest()
        raw, z = F.load_pooled("raw"), F.load_pooled("z")
        masks = {s: F.usable(manifest, s) for s in SPLITS}
        q = {m: quality(m, raw[m], z[m], masks, manifest) for m in F.MODALITIES}
        fig_dir = output_dir("figures", PROMPT, SLUG)
        figs = figures(z, masks, q, fig_dir)
        # outlier listing: top 10 per modality by max |z| (usable rows, all splits)
        rows = []
        for m in F.MODALITIES:
            usable_any = masks["train"] | masks["valid"] | masks["test"]
            order = np.argsort(-q[m]["_max_abs"] * usable_any)[:10]
            for k in order:
                rows.append({"modality": m, "id": manifest.at[k, "id"], "split": manifest.at[k, "split"],
                             "max_abs_z": round(float(q[m]["_max_abs"][k]), 3),
                             "visual_degenerate": int(manifest.at[k, "visual_degenerate"])})
        results_dir = output_dir("results", PROMPT, SLUG)
        pd.DataFrame(rows).to_csv(results_dir / "outliers.csv", index=False, lineterminator="\n")
        for m in F.MODALITIES:
            q[m].pop("_max_abs")
            q[m].pop("_smd_arrays")
        res = {"prompt": PROMPT, "title": TITLE, "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
               "git_commit": run.meta["environment"]["git"]["commit"],
               "thresholds_descriptive": {"abs_z_outlier": Z_OUT, "abs_r_redundant": R_RED, "abs_smd": SMD_DIFF,
                                          "abs_skew": SKEW_MAX, "excess_kurtosis": KURT_MAX},
               "feature_spec_sha256": {k: v["sha256"] for k, v in F.load_spec()["arrays"].items()},
               "degenerate": {s: int(manifest.loc[masks[s], "visual_degenerate"].sum()) for s in SPLITS},
               "modalities": q, "figures": figs}
        write_json(results_dir / "quality.json", res)
        write_report(results_dir / "report.md", res)
        for m in F.MODALITIES:
            run.logger.info("%-6s PCA90 %3d | outliers>5 train/valid/test %s | test dims |SMD|>0.2: %d", m, q[m]["pca_components_for"]["90%"],
                            [q[m]["per_split"][s]["samples_with_abs_z_gt_5"] for s in SPLITS], q[m]["smd_vs_train"]["test"]["dims_abs_smd_gt_0.2"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
