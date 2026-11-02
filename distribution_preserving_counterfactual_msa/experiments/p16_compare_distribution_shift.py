"""P16: distribution shift of zero masking, mean replacement, noise and the proposed distribution-preserving
counterfactual replacement, with the metrics frozen in P13 (analysis/SHIFT_METRICS.md), judged by Gate G1 and
reported with the candidate-reuse sensitivity analysis (analysis/GATE_CRITERIA.md).

- Conventional interventions are regenerated exactly as in P13 (same functions, means and RNG seeds). Their point
  estimates must reproduce P13's.
- The proposed intervention replaces r_m(x) by r_m(c) of the P14 candidate c (results/p14_candidate_replacements/
  candidates.csv, checksum-verified). The random training replacement (CANDIDATE_SPEC section 7) is descriptive.
- Uncertainty: 1,000 paired resamples of the 457 test rows, the same rows for every intervention compared, RNG
  derive_seed(0, "bootstrap", "P16"). No model is run: shift is measured on representations only.

    .venv/Scripts/python -m experiments.p16_compare_distribution_shift
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

import numpy as np
import pandas as pd

from analysis.reuse import cutoff, highly_reused, reuse_stats
from analysis.shift import TrainNeighbours, median_bandwidth, mmd2_from_kernels, rbf
from common import ch_sims
from common import features as F
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed, numpy_rng
from interventions.conventional import NOISE_SEVERITY, gaussian_noise, mean_replace, zero_mask

PROMPT, SLUG, TITLE = "P16", "compare_distribution_shift", "Compare intervention distribution shift"
P13_DIR, P14_DIR = PROJECT_ROOT / "results/p13_distribution_shift", PROJECT_ROOT / "results/p14_candidate_replacements"
# condition key -> (intervention, condition label as in P13)
CONDITIONS = {"zero": ("zero", "zero"), "mean": ("mean", "train_mean"), "noise_mild": ("noise", "mild"),
              "noise_medium": ("noise", "medium"), "noise_severe": ("noise", "severe"),
              "proposed": ("proposed", "counterfactual"), "random": ("random", "random_training")}
CONVENTIONAL = ("zero", "mean", "noise_medium")       # G1 primary comparisons
SECONDARY = ("zero", "noise_medium")                  # G1 secondary (mean excluded: negative k-NN shift by construction)
TABLE = ("zero", "mean", "noise_medium", "proposed", "random")
LABEL = {"zero": "Zero", "mean": "Mean", "noise_mild": "Noise (mild)", "noise_medium": "Noise (medium)",
         "noise_severe": "Noise (severe)", "proposed": "Proposed", "random": "Random training (reference)"}
COLORS = {"zero": "#2a78d6", "mean": "#eb6834", "noise_medium": "#1baf7a", "proposed": "#eda100", "random": "#e87ba4"}
INK, INK_2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"


def ci(draws: np.ndarray) -> list[float]:
    return [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))]


def significance(c: list[float]) -> str:
    """'lower' / 'higher' when the 95% CI of a paired difference lies entirely below / above 0 (GATE_CRITERIA)."""
    return "lower" if c[1] < 0 else "higher" if c[0] > 0 else "not significant"


def shift_block(x: np.ndarray, ys: dict[str, tuple[np.ndarray, np.ndarray | None]], sigma: float, nbrs: TrainNeighbours,
                rows: np.ndarray, boot: np.ndarray) -> dict[str, Any]:
    """MMD^2 and k-NN shift of every condition over `rows` (indices into x), with paired bootstrap draws.

    boot holds positions into `rows`, so each resample uses the same original rows for every condition.
    """
    idx = rows[boot]
    kxx = rbf(x, x, sigma)
    dx = nbrs.distance(x)
    out = {}
    for key, (y, own) in ys.items():
        kyy, kxy = rbf(y, y, sigma), rbf(x, y, sigma)
        dy = nbrs.distance(y, own)
        out[key] = {"mmd2": mmd2_from_kernels(kxx, kyy, kxy, None if len(rows) == len(x) else rows),
                    "mmd2_draws": np.array([mmd2_from_kernels(kxx, kyy, kxy, i) for i in idx]),
                    "knn_shift": float((dy - dx)[rows].mean()), "knn_draws": (dy - dx)[idx].mean(axis=1),
                    "d5_x_mean": float(dx[rows].mean()), "d5_y_mean": float(dy[rows].mean()), "d5_y": dy}
    return out


def comparisons(block: dict[str, Any]) -> list[dict[str, Any]]:
    """The 9 primary paired MMD^2 differences and the secondary k-NN differences (proposed - conventional)."""
    p, out = block["proposed"], []
    for conv in CONVENTIONAL:
        c = block[conv]
        d = p["mmd2_draws"] - c["mmd2_draws"]
        row = {"versus": conv, "delta_mmd2": p["mmd2"] - c["mmd2"], "delta_mmd2_ci": ci(d)}
        row["mmd2_result"] = significance(row["delta_mmd2_ci"])
        dk = p["knn_draws"] - c["knn_draws"]
        row.update(delta_knn=p["knn_shift"] - c["knn_shift"], delta_knn_ci=ci(dk), knn_result=significance(ci(dk)),
                   secondary_in_gate=conv in SECONDARY)
        out.append(row)
    return out


def g1_outcome(comp: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    """Gate G1 exactly as pre-registered in analysis/GATE_CRITERIA.md."""
    primary = [r for m in comp for r in comp[m]]
    all_lower = all(r["mmd2_result"] == "lower" for r in primary)
    any_higher = any(r["mmd2_result"] == "higher" for r in primary)
    secondary_ok = all(r["knn_result"] != "higher" for r in primary if r["secondary_in_gate"])
    outcome = "FAIL" if any_higher else "PASS" if (all_lower and secondary_ok) else "NEEDS-JUDGEMENT"
    return {"outcome": outcome, "primary_all_significantly_lower": all_lower, "primary_any_significantly_higher": any_higher,
            "secondary_not_significantly_higher": secondary_ok,
            "primary_lower_count": sum(r["mmd2_result"] == "lower" for r in primary),
            "primary_higher_count": sum(r["mmd2_result"] == "higher" for r in primary)}


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: {TITLE}"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "shift", config) as run:
        log = run.logger
        results_dir = output_dir("results", PROMPT, SLUG)
        manifest = F.load_manifest()
        masks = {s: F.usable(manifest, s) for s in ("train", "valid", "test")}
        raw = F.load_pooled("raw")
        stats = F.load_normalization()
        means = json.loads((PROJECT_ROOT / "results/p11_mean_replacement/train_means.json").read_text(encoding="utf-8"))
        p13 = json.loads((P13_DIR / "shift.json").read_text(encoding="utf-8"))
        p13_rows = {(r["modality"], r["intervention"], r["condition"]): r for r in p13["rows"]}

        # frozen inputs: P14 candidates (checksum) and the pre-registered reuse cut-off (recomputed from train/valid)
        p14 = json.loads((P14_DIR / "candidates.json").read_text(encoding="utf-8"))
        cand_sha = ch_sims.sha256_file(P14_DIR / "candidates.csv")
        assert cand_sha == p14["artifacts"]["candidates.csv"]["sha256"], "candidates.csv differs from P14"
        cand = pd.read_csv(P14_DIR / "candidates.csv", dtype={"id": str, "candidate_id": str, "random_candidate_id": str})
        prereg = json.loads((results_dir / "reuse_cutoff.json").read_text(encoding="utf-8"))
        tau = cutoff(cand[cand["split"].isin(["train", "valid"])])
        assert tau == prereg["tau"], "reuse cut-off differs from the pre-registered value"

        test_rows = np.flatnonzero(masks["test"])
        train_rows = np.flatnonzero(masks["train"])
        ids = manifest["id"].to_numpy()
        row_of = pd.Series(np.arange(len(manifest)), index=manifest["id"])
        pos_in_train = pd.Series(np.arange(len(train_rows)), index=train_rows)
        r_test = {m: raw[m][test_rows] for m in F.MODALITIES}
        n = len(test_rows)
        boot = numpy_rng(derive_seed(0, "bootstrap", PROMPT)).integers(0, n, size=(int(config["statistics"]["bootstrap_resamples"]), n))
        test_cand = cand[cand["split"] == "test"]
        high = highly_reused(cand, tau)

        blocks, sens_blocks, comp, sens_comp, bandwidth, keep_info, dup_info, pca_inputs = {}, {}, {}, {}, {}, {}, {}, {}
        for m in F.MODALITIES:
            train_z = F.normalize(m, raw[m][train_rows], stats)
            sigma = median_bandwidth(train_z)
            assert abs(sigma - p13["bandwidth"][m]) < 1e-9, (m, sigma)
            bandwidth[m] = sigma
            nbrs = TrainNeighbours(train_z)
            x = F.normalize(m, r_test[m], stats)

            cm = test_cand[test_cand["modality"] == m].set_index("id").loc[ids[test_rows]]
            assert cm["candidate_id"].notna().all() and len(cm) == n
            c_rows = row_of.loc[cm["candidate_id"]].to_numpy()
            rand_rows = row_of.loc[cm["random_candidate_id"]].to_numpy()
            assert masks["train"][c_rows].all() and masks["train"][rand_rows].all(), "candidates must be usable training rows"
            assert not np.isin(c_rows, test_rows).any()

            ys = {"zero": (F.normalize(m, zero_mask(r_test, m)[m], stats), None),
                  "mean": (F.normalize(m, mean_replace(r_test, m, np.asarray(means[m]))[m], stats), None)}
            for sev in NOISE_SEVERITY:
                ys[f"noise_{sev}"] = (F.normalize(m, gaussian_noise(r_test, m, stats[m][1], sev)[m], stats), None)
            ys["proposed"] = (F.normalize(m, raw[m][c_rows], stats), pos_in_train.loc[c_rows].to_numpy())
            ys["random"] = (F.normalize(m, raw[m][rand_rows], stats), pos_in_train.loc[rand_rows].to_numpy())

            # candidates that have another, identical training row (released duplicates) stay that row's neighbour
            train_bytes = pd.Series([r.tobytes() for r in raw[m][train_rows]])
            dup_count = train_bytes.map(train_bytes.value_counts())
            dup_info[m] = {f"{k}_rows_with_identical_other_training_row": int((dup_count.to_numpy()[pos_in_train.loc[r].to_numpy()] > 1).sum())
                           for k, r in (("proposed", c_rows), ("random", rand_rows))}

            blocks[m] = shift_block(x, ys, sigma, nbrs, np.arange(n), boot)
            for key, (iv, label) in CONDITIONS.items():
                if iv in ("zero", "mean", "noise"):
                    ref = p13_rows[(m, iv, label)]
                    b = blocks[m][key]
                    assert abs(b["mmd2"] - ref["mmd2"]) < 1e-12 and abs(b["knn_shift"] - ref["knn_shift"]) < 1e-12, (m, key)
            comp[m] = comparisons(blocks[m])

            tm = cand[(cand["split"] == "test") & (cand["modality"] == m)]
            keep = ~high.loc[tm.index].set_axis(tm["id"]).loc[ids[test_rows]].to_numpy()
            keep_rows = np.flatnonzero(keep)
            keep_info[m] = {"kept": int(keep.sum()), "excluded": int((~keep).sum()), "excluded_share": float((~keep).mean())}
            sboot = numpy_rng(derive_seed(0, "bootstrap", PROMPT, "reuse-sensitivity", m)).integers(0, len(keep_rows), size=boot.shape[:1] + (len(keep_rows),))
            sens_blocks[m] = shift_block(x, {k: ys[k] for k in TABLE}, sigma, nbrs, keep_rows, sboot)
            sens_comp[m] = comparisons(sens_blocks[m])
            pca_inputs[m] = (train_z, x, {k: ys[k][0] for k in TABLE})
            for key in CONDITIONS:
                b = blocks[m][key]
                log.info("%-6s %-14s MMD2 %.4f [%.4f, %.4f] | kNN shift %+.3f [%+.3f, %+.3f]", m, key, b["mmd2"], *ci(b["mmd2_draws"]),
                         b["knn_shift"], *ci(b["knn_draws"]))
                run.log_metrics(modality=m, condition=key, mmd2=b["mmd2"], knn_shift=b["knn_shift"])
            for r in comp[m]:
                log.info("%-6s proposed - %-12s dMMD2 %+.4f [%+.4f, %+.4f] %s | dkNN %+.3f [%+.3f, %+.3f] %s", m, r["versus"],
                         r["delta_mmd2"], *r["delta_mmd2_ci"], r["mmd2_result"], r["delta_knn"], *r["delta_knn_ci"], r["knn_result"])
            log.info("%-6s reuse sensitivity: %d kept, %d excluded", m, keep_info[m]["kept"], keep_info[m]["excluded"])

        gate = g1_outcome(comp)
        sens_gate = g1_outcome(sens_comp)
        log.info("Gate G1: %s (%d of 9 primary differences significantly lower, %d significantly higher; secondary ok: %s)",
                 gate["outcome"], gate["primary_lower_count"], gate["primary_higher_count"], gate["secondary_not_significantly_higher"])

        reuse = {m: {s: {**reuse_stats(cand[(cand["modality"] == m) & (cand["split"] == s)]),
                         "excluded_share": float(high[(cand["modality"] == m) & (cand["split"] == s)].mean())}
                     for s in ("train", "valid", "test")} for m in F.MODALITIES}

        def rows_of(bl: dict[str, Any], keys) -> list[dict[str, Any]]:
            return [{"modality": m, "condition": k, "intervention": CONDITIONS[k][0], "label": CONDITIONS[k][1],
                     "mmd2": bl[m][k]["mmd2"], "mmd2_ci": ci(bl[m][k]["mmd2_draws"]), "knn_shift": bl[m][k]["knn_shift"],
                     "knn_shift_ci": ci(bl[m][k]["knn_draws"]), "d5_x_mean": bl[m][k]["d5_x_mean"], "d5_y_mean": bl[m][k]["d5_y_mean"]}
                    for m in F.MODALITIES for k in keys]

        reference = {m: {k: p13_rows[(m, "reference", "valid_vs_test")][k] for k in ("mmd2", "mmd2_ci", "knn_shift", "knn_shift_ci")}
                     for m in F.MODALITIES}
        fig_dir = output_dir("figures", PROMPT, SLUG)
        figs = [figure_f2(pca_inputs, fig_dir), figure_f3(blocks, reference, fig_dir)]
        res = {"prompt": PROMPT, "title": TITLE, "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
               "git_commit": run.meta["environment"]["git"]["commit"], "definitions": "analysis/SHIFT_METRICS.md",
               "gate_criteria": "analysis/GATE_CRITERIA.md (G1; candidate-reuse sensitivity)",
               "space": "z-scored pooled representation (frozen training normalisation)", "test_rows": n,
               "bootstrap_resamples": int(boot.shape[0]), "bootstrap_seed": "derive_seed(0, 'bootstrap', 'P16')",
               "bandwidth": bandwidth, "k_neighbours": nbrs.k, "candidates_sha256": cand_sha,
               "rows": rows_of(blocks, CONDITIONS), "reference_valid_vs_test_from_p13": reference,
               "comparisons": comp, "gate_g1": gate,
               "reuse": {"tau": tau, "statistics": reuse},
               "reuse_sensitivity": {"note": "excludes test originals whose candidate is highly reused; never re-selects; "
                                             "does not change G1 (judged on the main analysis only)",
                                     "rows_per_modality": keep_info, "rows": rows_of(sens_blocks, TABLE),
                                     "comparisons": sens_comp, "descriptive_g1_pattern": sens_gate},
               "duplicates": dup_info, "figures": figs}
        write_json(results_dir / "shift.json", res)
        pd.DataFrame([{**{k: v for k, v in r.items() if not k.endswith("_ci")},
                       "mmd2_ci_low": r["mmd2_ci"][0], "mmd2_ci_high": r["mmd2_ci"][1],
                       "knn_shift_ci_low": r["knn_shift_ci"][0], "knn_shift_ci_high": r["knn_shift_ci"][1]} for r in res["rows"]]
                     ).to_csv(results_dir / "shift_table.csv", index=False, lineterminator="\n")
        pd.DataFrame([{"analysis": a, "modality": m, **{k: v for k, v in r.items() if not k.endswith("_ci")},
                       "delta_mmd2_ci_low": r["delta_mmd2_ci"][0], "delta_mmd2_ci_high": r["delta_mmd2_ci"][1],
                       "delta_knn_ci_low": r["delta_knn_ci"][0], "delta_knn_ci_high": r["delta_knn_ci"][1]}
                      for a, cc in (("main", comp), ("reuse_sensitivity", sens_comp)) for m in F.MODALITIES for r in cc[m]]
                     ).to_csv(results_dir / "paired_differences.csv", index=False, lineterminator="\n")
        write_report(results_dir / "report.md", res)
    return 0


def _style(ax) -> None:
    ax.set_facecolor(SURFACE)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(colors=MUTED, labelsize=8, length=0)


def figure_f2(inputs: dict[str, Any], fig_dir) -> str:
    """F2: original versus intervened test representations in the first two principal components of the TRAINING
    z-space (PCA fitted on training rows only). Points beyond the panel are drawn on its edge and counted."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from sklearn.decomposition import PCA

    fig, axes = plt.subplots(3, len(TABLE), figsize=(15, 9.2), facecolor=SURFACE)
    for i, m in enumerate(F.MODALITIES):
        train_z, x, ys = inputs[m]
        pca = PCA(n_components=2, svd_solver="full").fit(np.asarray(train_z, dtype=np.float64))
        pt, px = pca.transform(train_z), pca.transform(x)
        both = np.vstack([pt, px])
        lo, hi = np.percentile(both, 0.5, axis=0), np.percentile(both, 99.5, axis=0)
        pad = 0.12 * (hi - lo)
        lo, hi = lo - pad, hi + pad
        for j, key in enumerate(TABLE):
            ax = axes[i, j]
            _style(ax)
            ax.spines["left"].set_visible(True)
            ax.spines["left"].set_color(AXIS)
            py = pca.transform(ys[key])
            ax.scatter(*pt.T, s=3, color=GRID, linewidths=0, label="training rows", rasterized=True)
            ax.scatter(*px.T, s=6, color=INK_2, alpha=0.55, linewidths=0, label="original (test)")
            out = ((py < lo) | (py > hi)).any(axis=1)
            inset = 0.02 * (hi - lo)  # off-scale points sit just inside the edge, so their marker stays visible
            pc = np.clip(py, lo + inset, hi - inset)
            single = np.unique(np.round(py, 6), axis=0).shape[0] == 1
            ax.scatter(*pc.T, s=60 if single else 9, color=COLORS[key], edgecolors=SURFACE, linewidths=1.2 if single else 0.3,
                       marker="D" if single else "o", label="intervened", zorder=3)
            note = f"all {len(py)} rows → one point" if single else ""
            if out.any():
                note += ", off-scale (drawn at the edge)" if single else f"{int(out.sum())} off-scale (drawn at the edge)"
            if note:
                ax.text(0.02, 0.98, note, transform=ax.transAxes, fontsize=7, color=INK_2, va="top")
            ax.set_xlim(lo[0], hi[0])
            ax.set_ylim(lo[1], hi[1])
            if i == 0:
                ax.set_title(LABEL[key].replace(" (reference)", "\n(reference)"), color=INK, fontsize=10, loc="left")
            if j == 0:
                ax.set_ylabel(f"{m.capitalize()}\nPC2", color=INK_2, fontsize=9)
            if i == 2:
                ax.set_xlabel("PC1", color=INK_2, fontsize=8)
    from matplotlib.lines import Line2D
    handles = [Line2D([], [], marker="o", linestyle="", color=GRID, markersize=5, label="training rows"),
               Line2D([], [], marker="o", linestyle="", color=INK_2, markersize=5, label="original (test)"),
               Line2D([], [], marker="o", linestyle="", color=SURFACE, markeredgecolor=INK_2, markersize=6,
                      label="intervened (colour of the column)")]
    fig.suptitle("Original vs intervened test representations (first two principal components of the training z-space)",
                 x=0.01, y=0.985, ha="left", color=INK, fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.005, 0.955), ncol=3, frameon=False, fontsize=8, labelcolor=INK_2)
    path = fig_dir / "f2_original_vs_intervened.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return path.relative_to(PROJECT_ROOT).as_posix()


def figure_f3(blocks: dict[str, Any], reference: dict[str, Any], fig_dir) -> str:
    """F3: MMD^2 and k-NN distance shift per intervention and modality, with 95% bootstrap CIs. Each panel has its
    own linear scale; a bar beyond the panel's range is cut, marked with a break and labelled with its value."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 3, figsize=(14, 7.4), facecolor=SURFACE)
    metrics = (("mmd2", "mmd2_draws", "MMD² (unbiased, RBF)", 4), ("knn_shift", "knn_draws", "k-NN distance shift (z-units)", 2))
    ylab = [LABEL[k].replace(" (reference)", "\n(reference)") for k in TABLE]
    for i, (est_key, draw_key, xlabel, digits) in enumerate(metrics):
        for j, m in enumerate(F.MODALITIES):
            ax = axes[i, j]
            _style(ax)
            ax.xaxis.grid(True, color=GRID, linewidth=0.8)
            ax.set_axisbelow(True)
            vals = [(k, blocks[m][k][est_key], ci(blocks[m][k][draw_key])) for k in TABLE]
            inner = [abs(b) for k, v, c in vals if k != "zero" for b in (v, *c)]
            cap = max(inner) * 1.45
            lo_lim = min(0.0, min(min(v, c[0]) for k, v, c in vals if k != "zero") * 1.45)
            for y, (k, v, c) in enumerate(vals):
                cut = v > cap
                w = min(v, cap)
                ax.barh(y, w, height=0.6, color=COLORS[k], linewidth=0, hatch="///" if k == "random" else None,
                        edgecolor=SURFACE if k == "random" else None)
                if cut:
                    ax.plot([cap * 0.93, cap * 0.97], [y - 0.36, y + 0.36], color=SURFACE, linewidth=3)
                    ax.text(cap * 0.9, y, f"{v:.{digits}f} (cut)", va="center", ha="right", fontsize=7.5, color=INK)
                else:
                    ax.hlines(y, c[0], c[1], color=INK_2, linewidth=1.2)
                    ax.vlines([c[0], c[1]], y - 0.1, y + 0.1, color=INK_2, linewidth=1.2)
                    edge = max(v, c[1]) if v >= 0 else min(v, c[0])
                    ax.text(edge + (0.02 if v >= 0 else -0.02) * (cap - lo_lim), y, f"{v:.{digits}f}", va="center",
                            ha="left" if v >= 0 else "right", fontsize=7.5, color=INK_2)
            ax.axvline(0, color=AXIS, linewidth=1)
            ref = reference[m][est_key]
            ax.axvline(ref, color=MUTED, linestyle="--", linewidth=1)
            ax.set_xlim(lo_lim - 0.05 * (cap - lo_lim) if lo_lim < 0 else 0, cap)
            ax.set_yticks(range(len(TABLE)), ylab if j == 0 else [""] * len(TABLE))
            ax.invert_yaxis()
            ax.set_xlabel(xlabel, color=INK_2, fontsize=8)
            if i == 0:
                ax.set_title(m.capitalize(), color=INK, fontsize=10, loc="left")
    fig.text(0.01, 0.012, "Bars: point estimate on the 457 test rows; whiskers: 95% paired bootstrap CI (1,000 resamples); "
             "dashed line: natural validation-vs-test difference (P13).\nMMD²: lower = closer to the original distribution. "
             "k-NN shift: > 0 = moved away from the training data; < 0 = moved towards its dense centre (mean replacement by construction).",
             color=MUTED, fontsize=8)
    fig.suptitle("Distribution shift by intervention (test rows)", x=0.01, ha="left", color=INK, fontsize=12)
    fig.tight_layout(rect=(0, 0.055, 1, 0.95))
    path = fig_dir / "f3_distribution_shift_comparison.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return path.relative_to(PROJECT_ROOT).as_posix()


def _fmt(v: float, c: list[float], d: int = 4) -> str:
    return f"{v:.{d}f} [{c[0]:.{d}f}, {c[1]:.{d}f}]"


def write_report(path, res: dict[str, Any]) -> None:
    rows = {(r["modality"], r["condition"]): r for r in res["rows"]}
    mods = ("text", "audio", "visual")
    g = res["gate_g1"]
    L = [f"# {PROMPT} — {TITLE}: report", "",
         f"Metrics frozen in `{res['definitions']}` (P13); gate and reuse rules in `{res['gate_criteria']}`. Space: {res['space']}. "
         f"{res['test_rows']} test rows; {res['bootstrap_resamples']} paired bootstrap resamples ({res['bootstrap_seed']}). "
         f"Run `{res['run_dir']}`, commit `{(res['git_commit'] or '')[:12]}`. Lower shift does not by itself show better attribution.", "",
         f"**Gate G1: {g['outcome']}.** {g['primary_lower_count']} of the 9 primary paired MMD² differences (proposed − zero/mean/noise-medium) "
         f"are significantly < 0 and {g['primary_higher_count']} are significantly > 0; the secondary k-NN condition "
         f"({'holds' if g['secondary_not_significantly_higher'] else 'does not hold'}).", "",
         "## MMD² [95% CI] (primary)", "",
         "| Intervention | Text | Audio | Visual |", "|---|---|---|---|"]
    for k in CONDITIONS:
        L.append(f"| {LABEL[k]} | " + " | ".join(_fmt(rows[(m, k)]["mmd2"], rows[(m, k)]["mmd2_ci"]) for m in mods) + " |")
    ref = res["reference_valid_vs_test_from_p13"]
    L.append("| Valid vs test (P13 reference) | " + " | ".join(_fmt(ref[m]["mmd2"], ref[m]["mmd2_ci"]) for m in mods) + " |")
    L += ["", "## k-NN distance shift [95% CI] (secondary; mean d₅(intervened) − d₅(original), z-units)", "",
          "| Intervention | Text | Audio | Visual |", "|---|---|---|---|"]
    for k in CONDITIONS:
        L.append(f"| {LABEL[k]} | " + " | ".join(_fmt(rows[(m, k)]["knn_shift"], rows[(m, k)]["knn_shift_ci"], 3) for m in mods) + " |")
    L.append("| Valid vs test (P13 reference) | " + " | ".join(_fmt(ref[m]["knn_shift"], ref[m]["knn_shift_ci"], 3) for m in mods) + " |")
    L += ["", "## Paired differences, proposed − conventional (Gate G1)", "",
          "| Modality | Versus | Δ MMD² [95% CI] | Result | Δ k-NN shift [95% CI] | Result | Secondary in G1 |", "|---|---|---|---|---|---|---|"]
    for m in mods:
        for r in res["comparisons"][m]:
            L.append(f"| {m} | {LABEL[r['versus']]} | {r['delta_mmd2']:+.4f} [{r['delta_mmd2_ci'][0]:+.4f}, {r['delta_mmd2_ci'][1]:+.4f}] | "
                     f"{r['mmd2_result']} | {r['delta_knn']:+.3f} [{r['delta_knn_ci'][0]:+.3f}, {r['delta_knn_ci'][1]:+.3f}] | {r['knn_result']} | "
                     f"{'yes' if r['secondary_in_gate'] else 'no (by construction)'} |")
    L += ["", "## Candidate reuse (per modality and split)", "",
          f"Cut-off τ (pre-registered from train/valid only): " + ", ".join(f"{m} {t:.5f}" for m, t in res["reuse"]["tau"].items()) + ".", "",
          "| Modality | Split | Originals | Distinct candidates | Max reuse | Reuse p50 / p90 / p99 | Top-1 / 5 / 10 share | Served by reuse 1 / 2–5 / 6–10 / 11–20 / >20 | Excluded by τ |",
          "|---|---|---:|---:|---:|---|---|---|---:|"]
    for m in mods:
        for s, st in res["reuse"]["statistics"][m].items():
            p, t, b = st["reuse_percentiles"], st["top_k_share"], st["reuse_distribution"]
            L.append(f"| {m} | {s} | {st['originals']} | {st['distinct_candidates']} | {st['max_reuse']} | {p['50']:.0f} / {p['90']:.1f} / {p['99']:.1f} | "
                     f"{t['1']:.3f} / {t['5']:.3f} / {t['10']:.3f} | " + " / ".join(f"{b[k]['originals_share']:.2f}" for k in b) +
                     f" | {st['excluded_share']:.3f} |")
    sens = res["reuse_sensitivity"]
    srows = {(r["modality"], r["condition"]): r for r in sens["rows"]}
    L += ["", "## Reuse sensitivity analysis (descriptive; does not change G1)", "",
          "Test originals whose candidate is highly reused are excluded; candidates are not re-selected. Rows kept: " +
          ", ".join(f"{m} {v['kept']} of {v['kept'] + v['excluded']}" for m, v in sens["rows_per_modality"].items()) + ".", "",
          "| Intervention | Text MMD² | Audio MMD² | Visual MMD² |", "|---|---|---|---|"]
    for k in TABLE:
        L.append(f"| {LABEL[k]} | " + " | ".join(_fmt(srows[(m, k)]["mmd2"], srows[(m, k)]["mmd2_ci"]) for m in mods) + " |")
    L += ["", "| Modality | Versus | Δ MMD² [95% CI] | Result | Δ k-NN shift [95% CI] | Result |", "|---|---|---|---|---|---|"]
    for m in mods:
        for r in sens["comparisons"][m]:
            L.append(f"| {m} | {LABEL[r['versus']]} | {r['delta_mmd2']:+.4f} [{r['delta_mmd2_ci'][0]:+.4f}, {r['delta_mmd2_ci'][1]:+.4f}] | "
                     f"{r['mmd2_result']} | {r['delta_knn']:+.3f} [{r['delta_knn_ci'][0]:+.3f}, {r['delta_knn_ci'][1]:+.3f}] | {r['knn_result']} |")
    sg = sens["descriptive_g1_pattern"]
    L += ["", f"Descriptive only: on the kept rows the G1 rule would read {sg['outcome']} ({sg['primary_lower_count']} of 9 lower, "
          f"{sg['primary_higher_count']} higher). G1 is judged on the main analysis only.", "",
          "Bandwidths (P13): " + ", ".join(f"{m} {s:.3f}" for m, s in res["bandwidth"].items()) + ". "
          "Proposed/random rows whose training row has an identical twin in the training set (kept as a neighbour): " +
          ", ".join(f"{m} {d['proposed_rows_with_identical_other_training_row']}/{d['random_rows_with_identical_other_training_row']}"
                    for m, d in res["duplicates"].items()) + ".", "",
          "Figures: " + ", ".join(f"`{f}`" for f in res["figures"])]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
