"""P19: Counterfactual Modality Contribution (CMC) of every intervention, as pre-registered in analysis/CMC_SPEC.md.

- For each target modality m and each intervention (zero, mean, noise mild/medium/severe, the proposed P14 candidate,
  and the random training replacement as reference), the raw pooled r_m of all 457 test rows is replaced and the 5
  frozen baseline models are run (checksums asserted; never retrained).
- CMC_m = L(y, yhat_CF,m) - L(y, yhat), with L the clipped absolute error (analysis/cmc.py); normalized
  C_m = |CMC_m| / sum_k |CMC_k| per row. A counterfactual contribution estimate, not a causal effect (SR4).
- Every reported number is recomputed from the stored predictions.csv through analysis.cmc.per_sample, the same path
  P20, P23 and P25 use. Uncertainty: 1,000 paired resamples of the test rows, RNG derive_seed(0, "bootstrap", "P19").

    .venv/Scripts/python -m experiments.p19_compute_cmc
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

import numpy as np
import pandas as pd

from analysis.cmc import CONDITIONS, MODALITIES, estimate, paired, per_sample, sign_shares
from common import ch_sims
from common import features as F
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed, numpy_rng
from interventions.conventional import NOISE_SEVERITY, gaussian_noise, mean_replace, zero_mask
from models.frozen import FrozenBaseline, load_record

PROMPT, SLUG, TITLE = "P19", "compute_cmc", "Compute CMC"
RESULTS = PROJECT_ROOT / "results"
TABLE = ("zero", "mean", "noise_medium", "proposed")            # Table 7 rows; random follows as reference
FIGURE = ("zero", "mean", "noise_medium", "proposed", "random")
VERSUS = ("zero", "mean", "noise_medium", "random")              # descriptive proposed - X differences
STORED = {"zero": ("p10_zero_masking", "zero"), "mean": ("p11_mean_replacement", "train_mean"),
          **{f"noise_{s}": ("p12_noise_intervention", s) for s in NOISE_SEVERITY}}
LABEL = {"zero": "Zero", "mean": "Mean", "noise_mild": "Noise (mild)", "noise_medium": "Noise (medium)",
         "noise_severe": "Noise (severe)", "proposed": "Proposed", "random": "Random training (reference)"}
NAME = {"text": "Text", "audio": "Audio", "visual": "Visual"}
COLORS = {"zero": "#2a78d6", "mean": "#eb6834", "noise_medium": "#1baf7a", "proposed": "#eda100", "random": "#e87ba4"}  # P16 slots
INK, INK_2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
TOL = 1e-6


def strip(q: Any) -> Any:
    """Drop bootstrap draws for JSON output."""
    if isinstance(q, dict):
        return {k: strip(v) for k, v in q.items() if k != "draws"}
    return q


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: {TITLE}"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "cmc", config) as run:
        log = run.logger
        results_dir = output_dir("results", PROMPT, SLUG)
        record = load_record()  # asserts every frozen checksum
        models = FrozenBaseline.load_all()
        primary = int(record["primary_seed"])
        seeds = [mdl.seed for mdl in models]
        manifest = F.load_manifest()
        masks = {s: F.usable(manifest, s) for s in ("train", "test")}
        ids_all = manifest["id"].to_numpy()
        row_of = pd.Series(np.arange(len(manifest)), index=manifest["id"])
        raw, stats = F.load_pooled("raw"), F.load_normalization()
        y_by_id = pd.Series(F.load_labels(manifest)["M"].to_numpy(dtype=np.float64), index=manifest["id"])

        # frozen inputs: P11 training means and P14 candidates (checksums)
        p11 = json.loads((RESULTS / "p11_mean_replacement/results.json").read_text(encoding="utf-8"))
        means_entry = p11["metadata"]["train_means"]
        assert ch_sims.sha256_file(PROJECT_ROOT / means_entry["path"]) == means_entry["sha256"], "train_means.json differs from P11"
        means = json.loads((PROJECT_ROOT / means_entry["path"]).read_text(encoding="utf-8"))
        p14 = json.loads((RESULTS / "p14_candidate_replacements/candidates.json").read_text(encoding="utf-8"))
        cand_sha = ch_sims.sha256_file(RESULTS / "p14_candidate_replacements/candidates.csv")
        assert cand_sha == p14["artifacts"]["candidates.csv"]["sha256"], "candidates.csv differs from P14"
        cand = pd.read_csv(RESULTS / "p14_candidate_replacements/candidates.csv",
                           dtype={"id": str, "candidate_id": str, "random_candidate_id": str})

        test_rows = np.flatnonzero(masks["test"])
        ids = ids_all[test_rows]
        n = len(ids)
        r_test = {m: raw[m][test_rows] for m in MODALITIES}
        log.info("%s: %d test rows, %d frozen models (primary seed %d), %d conditions x %d modalities",
                 PROMPT, n, len(models), primary, len(CONDITIONS), len(MODALITIES))

        # check 1: originals reproduce P09's frozen reference predictions
        orig = {mdl.seed: mdl.predict_raw(r_test) for mdl in models}
        ref = pd.read_csv(RESULTS / "p09_freeze_baseline/frozen_reference_predictions.csv", dtype={"id": str})
        ref = ref[ref["split"] == "test"]
        check_ref = max(float(np.abs(orig[s] - ref[ref["seed"] == s].set_index("id")["pred"].loc[ids].to_numpy()).max())
                        for s in seeds)
        assert check_ref <= TOL, f"originals differ from P09 reference predictions by {check_ref}"

        # intervened inputs: one modality replaced, the other two unchanged
        test_cand = cand[cand["split"] == "test"]
        preds: dict[str, dict[str, dict[int, np.ndarray]]] = {c: {} for c in CONDITIONS}
        candidate_rows: dict[str, int] = {}
        for m in MODALITIES:
            cm = test_cand[test_cand["modality"] == m].set_index("id").loc[ids]
            assert len(cm) == n and cm["candidate_id"].notna().all() and cm["random_candidate_id"].notna().all()
            c_rows, rand_rows = row_of.loc[cm["candidate_id"]].to_numpy(), row_of.loc[cm["random_candidate_id"]].to_numpy()
            assert masks["train"][c_rows].all() and masks["train"][rand_rows].all(), "candidates must be usable training rows"
            candidate_rows[m] = n
            inputs = {"zero": zero_mask(r_test, m), "mean": mean_replace(r_test, m, np.asarray(means[m])),
                      **{f"noise_{s}": gaussian_noise(r_test, m, stats[m][1], s) for s in NOISE_SEVERITY},
                      "proposed": {**r_test, m: raw[m][c_rows]}, "random": {**r_test, m: raw[m][rand_rows]}}
            for c, r_int in inputs.items():
                assert all(np.array_equal(r_int[k], r_test[k]) for k in MODALITIES if k != m), (m, c, "non-target changed")
                preds[c][m] = {mdl.seed: mdl.predict_raw(r_int) for mdl in models}

        # check 2: conventional predictions reproduce P10-P12's stored predictions (7 decimals)
        check_stored = {}
        for c, (folder, label) in STORED.items():
            st = pd.read_csv(RESULTS / folder / "predictions.csv", dtype={"id": str})
            worst = 0.0
            for m in MODALITIES:
                for s in seeds:
                    sel = st[(st["modality"] == m) & (st["condition"] == label) & (st["model_seed"] == s)].set_index("id")
                    worst = max(worst, float(np.abs(preds[c][m][s] - sel["pred"].loc[ids].to_numpy()).max()))
            check_stored[c] = worst
            assert worst <= TOL, f"{c}: predictions differ from {folder} by {worst}"

        # store predictions (ids and predictions only), then compute everything from the stored file
        rows = [pd.DataFrame({"id": ids, "model_seed": s, "modality": "none", "condition": "original", "pred": orig[s]})
                for s in seeds]
        rows += [pd.DataFrame({"id": ids, "model_seed": s, "modality": m, "condition": c, "pred": preds[c][m][s]})
                 for c in CONDITIONS for m in MODALITIES for s in seeds]
        table = pd.concat(rows, ignore_index=True)
        table.to_csv(results_dir / "predictions.csv", index=False, lineterminator="\n", float_format="%.7f")
        pred_sha = ch_sims.sha256_file(results_dir / "predictions.csv")
        stored = pd.read_csv(results_dir / "predictions.csv", dtype={"id": str})
        per_seed = {s: per_sample(stored, y_by_id, s) for s in seeds}
        assert all((per_seed[s][0] == ids).all() for s in seeds)
        y = y_by_id.loc[ids].to_numpy()

        resamples = int(config["statistics"]["bootstrap_resamples"])
        boot = numpy_rng(derive_seed(0, "bootstrap", PROMPT)).integers(0, n, size=(resamples, n))
        _, cmc_p, norm_p = per_seed[primary]
        main_q: dict[str, dict[str, Any]] = {}
        for c in CONDITIONS:
            main_q[c] = {}
            for m in MODALITIES:
                shift = np.abs(preds[c][m][primary] - orig[primary])
                main_q[c][m] = {
                    "cmc": estimate(cmc_p[c][m], boot), "normalized": estimate(norm_p[c][m], boot),
                    "sign_shares": sign_shares(cmc_p[c][m]), "prediction_shift": estimate(shift, boot),
                    "mae_original": float(np.mean(np.abs(np.clip(orig[primary], -1, 1) - np.clip(y, -1, 1)))),
                    "mae_intervened": float(np.mean(np.abs(np.clip(preds[c][m][primary], -1, 1) - np.clip(y, -1, 1)))),
                    "normalized_undefined_rows": int(np.isnan(norm_p[c][m]).sum())}

        # check 3: the primary model's conventional mean CMC equals P10-P12's MAE change
        check_mae = {}
        for c, (folder, label) in STORED.items():
            res = json.loads((RESULTS / folder / "results.json").read_text(encoding="utf-8"))
            for e in res["conditions"]:
                if e["condition"] == label:
                    d = abs(main_q[c][e["modality"]]["cmc"]["estimate"] - e["primary"]["mae_change"])
                    check_mae[f"{c}/{e['modality']}"] = d
                    assert d <= TOL, (c, e["modality"], "mean CMC differs from the stored MAE change", d)
        # stored vs in-memory predictions (rounding to 7 decimals only)
        check_round = max(float(np.abs(stored["pred"].to_numpy() - table["pred"].to_numpy()).max()), 0.0)

        seed_summary = {c: {m: {} for m in MODALITIES} for c in CONDITIONS}
        for c in CONDITIONS:
            for m in MODALITIES:
                for q in ("cmc", "normalized"):
                    vals = {s: float(np.nanmean((per_seed[s][1] if q == "cmc" else per_seed[s][2])[c][m])) for s in seeds}
                    seed_summary[c][m][q] = {"mean": float(np.mean(list(vals.values()))),
                                             "std": float(np.std(list(vals.values()), ddof=1)), "per_seed": vals}
                seed_summary[c][m]["normalized_undefined_rows"] = {s: int(np.isnan(per_seed[s][2][c][m]).sum()) for s in seeds}

        diffs = [{"target": m, "versus": v, **paired(cmc_p["proposed"][m], cmc_p[v][m], boot)} for m in MODALITIES for v in VERSUS]

        for c in CONDITIONS:
            for m in MODALITIES:
                q = main_q[c][m]
                log.info("%-13s %-6s CMC %+.4f [%+.4f, %+.4f] | C %.3f [%.3f, %.3f] (%d rows) | +%.2f / -%.2f / 0 %.2f | 5 seeds %+.4f +/- %.4f",
                         c, m, q["cmc"]["estimate"], *q["cmc"]["ci"], q["normalized"]["estimate"], *q["normalized"]["ci"],
                         q["normalized"]["rows"], q["sign_shares"]["positive"], q["sign_shares"]["negative"], q["sign_shares"]["zero"],
                         seed_summary[c][m]["cmc"]["mean"], seed_summary[c][m]["cmc"]["std"])
                run.log_metrics(condition=c, modality=m, cmc=q["cmc"]["estimate"], normalized=q["normalized"]["estimate"])
        for r in diffs:
            log.info("proposed - %-12s %-6s %+.4f [%+.4f, %+.4f] %s", r["versus"], r["target"], r["difference"], *r["ci"], r["result"])
        log.info("checks: P09 reference %.2e, stored conventional %s, MAE change %.2e, rounding %.2e",
                 check_ref, {k: f"{v:.1e}" for k, v in check_stored.items()}, max(check_mae.values()), check_round)

        fig_dir = output_dir("figures", PROMPT, SLUG)
        figs = [figure_distributions(cmc_p, main_q, n, fig_dir), figure_normalized(main_q, n, fig_dir)]
        res = {"prompt": PROMPT, "title": TITLE, "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
               "git_commit": run.meta["environment"]["git"]["commit"], "spec": "analysis/CMC_SPEC.md",
               "definition": {"loss": "L(y, yhat) = |clip(yhat, -1, 1) - clip(y, -1, 1)|, y = CH-SIMS multimodal label M",
                              "cmc": "CMC_m = L(y, yhat_CF,m) - L(y, yhat); > 0 means the intervention increased the error",
                              "normalized": "C_m = |CMC_m| / sum_k |CMC_k| per row and intervention; undefined when the sum is 0",
                              "wording": "counterfactual contribution estimate, not a causal effect (SR4)"},
               "frozen_record": "frozen_baseline.json", "primary_seed": primary, "seeds": seeds, "test_rows": n,
               "rows_with_candidate": candidate_rows, "bootstrap_resamples": resamples,
               "bootstrap_seed": f"derive_seed(0, 'bootstrap', '{PROMPT}')", "candidates_sha256": cand_sha,
               "predictions": {"path": f"results/{PROMPT.lower()}_{SLUG}/predictions.csv", "sha256": pred_sha,
                               "rows": int(len(table)), "note": "ids and predictions only; labels are never stored"},
               "checks": {"originals_vs_p09_reference_max_abs": check_ref, "conventional_vs_stored_predictions_max_abs": check_stored,
                          "conventional_mean_cmc_vs_mae_change_max_abs": max(check_mae.values()),
                          "stored_vs_in_memory_predictions_max_abs": check_round, "tolerance": TOL},
               "primary": {c: {m: strip(main_q[c][m]) for m in MODALITIES} for c in CONDITIONS},
               "seeds_summary": seed_summary, "proposed_minus": diffs, "figures": figs}
        write_json(results_dir / "cmc.json", res)
        csv = [{"quantity": q, "target": m, "condition": c, "estimate": main_q[c][m][q]["estimate"],
                "ci_low": main_q[c][m][q]["ci"][0], "ci_high": main_q[c][m][q]["ci"][1], "rows": main_q[c][m][q]["rows"],
                "seeds_mean": seed_summary[c][m][q]["mean"], "seeds_std": seed_summary[c][m][q]["std"]}
               for q in ("cmc", "normalized") for c in CONDITIONS for m in MODALITIES]
        pd.DataFrame(csv).to_csv(results_dir / "cmc_table.csv", index=False, lineterminator="\n")
        pd.DataFrame([{k: v for k, v in r.items() if k != "ci"} | {"ci_low": r["ci"][0], "ci_high": r["ci"][1]} for r in diffs]
                     ).to_csv(results_dir / "paired_differences.csv", index=False, lineterminator="\n")
        write_report(results_dir / "report.md", res)
    return 0


def _axes(ax) -> None:
    ax.set_facecolor(SURFACE)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(colors=MUTED, labelsize=8, length=0)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def figure_distributions(cmc_p: dict[str, Any], q: dict[str, Any], n: int, fig_dir) -> str:
    """F5: per target modality, the per-sample raw CMC of the primary model under each intervention (dots), its
    interquartile range and median (box), and the mean with its 95% bootstrap CI."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    jitter = np.random.default_rng(derive_seed(0, "P19", "figure-jitter"))
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.0), facecolor=SURFACE, sharex=True, sharey=True)
    lo = min(float(np.min(cmc_p[c][m])) for c in FIGURE for m in MODALITIES)
    hi = max(float(np.max(cmc_p[c][m])) for c in FIGURE for m in MODALITIES)
    for ax, m in zip(axes, MODALITIES):
        _axes(ax)
        ax.axvline(0, color=AXIS, linewidth=1.2, zorder=1)
        for y, c in enumerate(FIGURE):
            v = cmc_p[c][m]
            ax.scatter(v, y + jitter.uniform(-0.28, 0.28, len(v)), s=5, color=COLORS[c], alpha=0.35, linewidths=0, zorder=2)
            q1, med, q3 = np.percentile(v, [25, 50, 75])
            ax.add_patch(plt.Rectangle((q1, y - 0.32), q3 - q1, 0.64, fill=False, edgecolor=INK_2, linewidth=1.0, zorder=3))
            ax.vlines(med, y - 0.32, y + 0.32, color=INK_2, linewidth=1.6, zorder=3)
            e = q[c][m]["cmc"]
            ax.hlines(y, *e["ci"], color=INK, linewidth=2.2, zorder=4)
            ax.plot(e["estimate"], y, marker="D", markersize=7, markerfacecolor=COLORS[c], markeredgecolor=INK,
                    markeredgewidth=1.0, linestyle="", zorder=5)
            ax.annotate(f"{e['estimate']:+.3f}", (hi + 0.6, y), xytext=(0, 0), textcoords="offset points", ha="right",
                        va="center", color=INK_2, fontsize=7.5)
        ax.axvspan(hi + 0.12, hi + 0.65, color=SURFACE, zorder=1.5, linewidth=0)  # label column, clear of the data
        ax.annotate("mean", (hi + 0.6, -0.5), ha="right", va="center", color=MUTED, fontsize=7)
        ax.set_yticks(range(len(FIGURE)), [LABEL[c] if c != "random" else "Random training\n(reference)" for c in FIGURE])
        ax.tick_params(axis="y", colors=INK_2, labelsize=8.5)
        ax.set_ylim(len(FIGURE) - 0.4, -0.6)
        ax.set_xlim(lo - 0.05, hi + 0.65)
        ax.set_xticks([t for t in np.arange(-2.0, 2.01, 0.5) if lo - 0.05 <= t <= hi + 0.05])
        ax.set_title(f"{NAME[m]} intervened", color=INK, fontsize=10, loc="left")
        ax.set_xlabel("CMC = L(y, ŷ_CF) − L(y, ŷ)   (positive: error increased)", color=INK_2, fontsize=8)
    handles = [Line2D([], [], marker="D", markersize=7, markerfacecolor=MUTED, markeredgecolor=INK, linestyle="", label="mean"),
               Line2D([], [], color=INK, linewidth=2.2, label="95% bootstrap CI of the mean"),
               plt.Rectangle((0, 0), 1, 1, fill=False, edgecolor=INK_2, label="median and interquartile range"),
               Line2D([], [], marker="o", markersize=4, color=MUTED, alpha=0.6, linestyle="", label="one test sample")]
    fig.suptitle(f"Counterfactual contribution estimates per test sample (frozen baseline, primary model; {n} test rows)",
                 x=0.01, y=0.985, ha="left", color=INK, fontsize=12)
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.005, 0.935), ncol=4, frameon=False, fontsize=8.5, labelcolor=INK_2)
    fig.text(0.01, 0.012, "L = absolute error with prediction and label clipped to [−1, 1]. Noise = medium severity (s = 1.0). "
             "Proposed = P14 distribution-preserving candidate; random = uniform training draw (CANDIDATE_SPEC §7).\n"
             "Counterfactual contribution estimates, not causal effects. Mean value printed in the column at the right of each panel. "
             "CI: 1,000 bootstrap resamples of test rows, shared by every condition.", color=MUTED, fontsize=7.5, linespacing=1.5)
    fig.tight_layout(rect=(0, 0.07, 1, 0.92))
    path = fig_dir / "cmc_distributions.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return path.relative_to(PROJECT_ROOT).as_posix()


def figure_normalized(q: dict[str, Any], n: int, fig_dir) -> str:
    """Supporting figure: mean normalized contribution C_m per intervention and modality, with 95% bootstrap CIs."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    fig, ax = plt.subplots(figsize=(9, 4.8), facecolor=SURFACE)
    _axes(ax)
    offsets = dict(zip(FIGURE, np.linspace(-0.3, 0.3, len(FIGURE))))
    ax.axvline(1 / 3, color=AXIS, linewidth=1.2, linestyle=(0, (4, 3)), zorder=1)
    ax.annotate("equal share (1/3)", (1 / 3, -0.5), xytext=(4, 0), textcoords="offset points", color=MUTED, fontsize=7.5, va="center")
    for y, m in enumerate(MODALITIES):
        for c in FIGURE:
            e = q[c][m]["normalized"]
            yy = y + offsets[c]
            ax.hlines(yy, *e["ci"], color=COLORS[c], linewidth=1.8, zorder=2)
            style = dict(marker="D", markersize=6, markerfacecolor=SURFACE, markeredgecolor=COLORS[c], markeredgewidth=1.8) \
                if c == "random" else dict(marker="o", markersize=7, markerfacecolor=COLORS[c], markeredgecolor=SURFACE, markeredgewidth=1.2)
            ax.plot(e["estimate"], yy, linestyle="", zorder=3, **style)
    ax.set_yticks(range(len(MODALITIES)), [NAME[m] for m in MODALITIES])
    ax.tick_params(axis="y", colors=INK_2, labelsize=9)
    ax.set_ylim(len(MODALITIES) - 0.5, -0.7)
    ax.set_xlim(0, 1)
    ax.set_xlabel("Mean normalized contribution C_m = |CMC_m| / Σ_k |CMC_k|", color=INK_2, fontsize=8.5)
    handles = []
    for c in FIGURE:
        style = dict(marker="D", markersize=6, markerfacecolor=SURFACE, markeredgecolor=COLORS[c], markeredgewidth=1.8) \
            if c == "random" else dict(marker="o", markersize=7, markerfacecolor=COLORS[c], markeredgecolor=SURFACE, markeredgewidth=1.2)
        handles.append(Line2D([], [], color=COLORS[c], linewidth=1.8, label=LABEL[c], **style))
    fig.suptitle(f"Normalized counterfactual contribution per modality ({n} test rows, primary model)", x=0.01, y=0.985,
                 ha="left", color=INK, fontsize=11)
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.005, 0.93), ncol=3, frameon=False, fontsize=8, labelcolor=INK_2)
    fig.text(0.01, 0.015, "Per test row, the three modalities' shares of one intervention sum to 1. Whiskers: 95% bootstrap CI "
             "(1,000 resamples). Noise = medium severity.", color=MUTED, fontsize=7.5)
    fig.tight_layout(rect=(0, 0.05, 1, 0.86))
    path = fig_dir / "cmc_normalized.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return path.relative_to(PROJECT_ROOT).as_posix()


def _fmt(v: dict[str, Any], d: int = 3, sign: bool = True) -> str:
    f = f"+.{d}f" if sign else f".{d}f"
    return f"{v['estimate']:{f}} [{v['ci'][0]:{f}}, {v['ci'][1]:{f}}]"


def table7(p: dict[str, Any], q: str, conditions) -> list[str]:
    sign = q == "cmc"
    L = [f"| Intervention | Text {'CMC' if sign else 'C'} | Audio {'CMC' if sign else 'C'} | Visual {'CMC' if sign else 'C'} |",
         "|---|---|---|---|"]
    for c in conditions:
        name = LABEL[c] if c != "random" else "*Random training (reference)*"
        L.append(f"| {name} | " + " | ".join(_fmt(p[c][m][q], 3, sign) for m in MODALITIES) + " |")
    return L


def write_report(path, res: dict[str, Any]) -> None:
    p, s, d = res["primary"], res["seeds_summary"], res["definition"]
    ck = res["checks"]
    L = [f"# {PROMPT} — {TITLE}: report", "",
         f"Definitions pre-registered in `{res['spec']}`. {res['test_rows']} test rows; frozen baseline (`{res['frozen_record']}`, "
         f"checksums asserted), primary model seed {res['primary_seed']}, 5-seed summaries over seeds {res['seeds']}. "
         f"{res['bootstrap_resamples']} paired bootstrap resamples ({res['bootstrap_seed']}). Run `{res['run_dir']}`, commit "
         f"`{(res['git_commit'] or '')[:12]}`.", "",
         f"- **Loss:** {d['loss']}.", f"- **CMC:** {d['cmc']}.", f"- **Normalized:** {d['normalized']}.",
         f"- **Wording:** {d['wording']}.", "",
         "## Table 7 — raw CMC (primary model, mean [95% CI], loss units)", ""]
    L += table7(p, "cmc", TABLE + ("random",))
    L += ["", "## Table 7 — normalized contribution C_m (primary model, mean [95% CI])", ""]
    L += table7(p, "normalized", TABLE + ("random",))
    und = {f"{c}/{m}": p[c][m]["normalized_undefined_rows"] for c in res["primary"] for m in MODALITIES if p[c][m]["normalized_undefined_rows"]}
    L += ["", "Rows with C undefined (all three CMC exactly 0), excluded from the normalized means: " +
          (", ".join(f"{k.split('/')[0]} {v}" for k, v in und.items() if k.endswith("/text")) or "none") + ".", "",
          "## All noise severities (primary model)", ""]
    L += table7(p, "cmc", ("noise_mild", "noise_medium", "noise_severe"))
    L += [""] + table7(p, "normalized", ("noise_mild", "noise_medium", "noise_severe"))
    L += ["", "## 5 frozen seed models (mean ± std of the per-model mean, ddof = 1)", "",
          "| Intervention | Text CMC | Audio CMC | Visual CMC | Text C | Audio C | Visual C |", "|---|---|---|---|---|---|---|"]
    for c in CONDITIONS:
        L.append(f"| {LABEL[c]} | " + " | ".join(f"{s[c][m]['cmc']['mean']:+.3f} ± {s[c][m]['cmc']['std']:.3f}" for m in MODALITIES) +
                 " | " + " | ".join(f"{s[c][m]['normalized']['mean']:.3f} ± {s[c][m]['normalized']['std']:.3f}" for m in MODALITIES) + " |")
    L += ["", "## Proposed − other interventions, raw CMC (paired, primary model; descriptive, not a hypothesis test)", "",
          "| Target | − zero | − mean | − noise (medium) | − random |", "|---|---|---|---|---|"]
    by = {(r["target"], r["versus"]): r for r in res["proposed_minus"]}
    for m in MODALITIES:
        L.append(f"| {NAME[m]} | " + " | ".join(f"{by[m, v]['difference']:+.3f} [{by[m, v]['ci'][0]:+.3f}, {by[m, v]['ci'][1]:+.3f}] "
                                                 f"{by[m, v]['result']}" for v in VERSUS) + " |")
    L += ["", "A larger or smaller CMC is not by itself better. Whether CMC from one intervention is more valid is RQ3/RQ4 (P20, P25).", "",
          "## Sign of CMC, prediction shift and MAE (primary model)", "",
          "| Target | Intervention | CMC > 0 | CMC < 0 | CMC = 0 | Prediction shift [95% CI] | MAE original → intervened |",
          "|---|---|---:|---:|---:|---|---|"]
    for m in MODALITIES:
        for c in CONDITIONS:
            q = p[c][m]
            sh = q["sign_shares"]
            L.append(f"| {NAME[m]} | {LABEL[c]} | {sh['positive']:.3f} | {sh['negative']:.3f} | {sh['zero']:.3f} | "
                     f"{_fmt(q['prediction_shift'], 3, False)} | {q['mae_original']:.4f} → {q['mae_intervened']:.4f} |")
    L += ["", "## Consistency checks (all asserted by the run)", "",
          f"- Originals vs P09 frozen reference predictions: max |difference| {ck['originals_vs_p09_reference_max_abs']:.1e}.",
          "- Conventional predictions vs P10–P12 stored predictions: max |difference| " +
          ", ".join(f"{k} {v:.1e}" for k, v in ck["conventional_vs_stored_predictions_max_abs"].items()) + ".",
          f"- Conventional mean CMC (primary) vs P10–P12 MAE change: max |difference| {ck['conventional_mean_cmc_vs_mae_change_max_abs']:.1e}.",
          f"- Stored (7 decimals) vs in-memory predictions: max |difference| {ck['stored_vs_in_memory_predictions_max_abs']:.1e}. "
          "Every number above is computed from the stored file through `analysis.cmc.per_sample`.", "",
          f"Per-sample predictions: `{res['predictions']['path']}` (sha256 `{res['predictions']['sha256'][:12]}…`, "
          f"{res['predictions']['rows']} rows; {res['predictions']['note']}). Figures: " + ", ".join(f"`{f}`" for f in res["figures"])]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
