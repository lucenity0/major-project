"""P24: controlled modality corruption (temporal occlusion), as pre-registered in corruption/CORRUPTION_SPEC.md.

- For each modality m and severity (mild 0.25, medium 0.50, severe 0.75), a contiguous block of that fraction of the
  valid time steps is removed and r_m is recomputed from the remaining steps (text: re-encoded by the pinned
  bert-base-chinese; audio/visual: mean over the remaining frames). The other two modalities stay unchanged.
- The 5 frozen baseline models (checksums asserted; never retrained) are run on the usable validation and test rows.
- Prediction degradation: CS_m = L(y, yhat_corr,m) - L(y, yhat) (analysis/sensitivity.py), its mean (the MAE change),
  the prediction shift, the representation displacement, the 5-seed summary and the severity monotonicity, all
  computed from the stored predictions.csv. Uncertainty: 1,000 resamples of rows per split,
  RNG derive_seed(0, "bootstrap", "P24", split).
- No relationship with any CMC is computed here (P25, Gate G5). Nothing is selected, tuned or calibrated.

    .venv/Scripts/python -m experiments.p24_controlled_corruption
"""
from __future__ import annotations

import argparse
import sys
import time
from typing import Any

import numpy as np
import pandas as pd

from analysis.cmc import estimate, paired, sign_shares
from analysis.sensitivity import SEVERITIES, per_sample
from common import ch_sims
from common import features as F
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed, numpy_rng
from corruption.occlusion import (MODALITIES, SEVERITY, TEXT_ENCODER, TextEncoder, block, draws, pooled_frames, sequences,
                                  steps, text_ids)
from models.frozen import FrozenBaseline, load_record

PROMPT, SLUG, TITLE = "P24", "controlled_corruption", "Create controlled modality corruption"
RESULTS = PROJECT_ROOT / "results"
SPLITS = ("valid", "test")
SPLIT_NAME = {"valid": "Validation", "test": "Test"}
NAME = {"text": "Text", "audio": "Audio", "visual": "Visual"}
SEV_NAME = {"mild": "Mild", "medium": "Medium", "severe": "Severe"}
SEV_COLOR = {"mild": "#86b6ef", "medium": "#2a78d6", "severe": "#104281"}   # one hue, light -> dark (P20 ramp)
SPLIT_COLOR = {"test": "#2a78d6", "valid": "#898781"}
INK, INK_2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
TEXT_TOL = 1e-4   # CORRUPTION_SPEC C1
TOL = 1e-6        # C3


def strip(q: Any) -> Any:
    """Drop bootstrap draws for JSON output."""
    if isinstance(q, dict):
        return {k: strip(v) for k, v in q.items() if k != "draws"}
    if isinstance(q, list):
        return [strip(v) for v in q]
    return q


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: {TITLE}"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "corruption", config) as run:
        log = run.logger
        results_dir = output_dir("results", PROMPT, SLUG)
        record = load_record()  # asserts every frozen checksum
        models = FrozenBaseline.load_all()
        primary = int(record["primary_seed"])
        seeds = [mdl.seed for mdl in models]
        manifest = F.load_manifest()
        raw, stats = F.load_pooled("raw"), F.load_normalization()
        y_by_id = pd.Series(F.load_labels(manifest)["M"].to_numpy(dtype=np.float64), index=manifest["id"])
        spec = F.load_spec()
        pkl = ch_sims.resolve(spec["source"]["path"])
        assert ch_sims.sha256_file(pkl) == spec["source"]["sha256"], "unaligned_39.pkl differs from the frozen pipeline's source"
        feats = ch_sims.load_features(pkl)

        u = {m: draws(m, len(manifest)) for m in MODALITIES}
        split_rows = {s: np.flatnonzero(F.usable(manifest, s)) for s in SPLITS}
        eval_rows = np.concatenate([split_rows[s] for s in SPLITS])
        eval_split = np.concatenate([[s] * len(split_rows[s]) for s in SPLITS])
        ids_eval = manifest["id"].to_numpy()[eval_rows]
        n_eval = len(eval_rows)
        seqs = sequences(feats, list(ids_eval), spec["dropped_visual_dims"])
        del feats
        log.info("%s: %d validation + %d test rows, %d frozen models (primary seed %d), %d modalities x %d severities",
                 PROMPT, len(split_rows["valid"]), len(split_rows["test"]), len(models), primary, len(MODALITIES), len(SEVERITY))

        # corrupted raw pooled representations, with checks C1 (text encoder), C2 (audio/visual pooling), C4 (blocks)
        encoder = TextEncoder()
        corrupted = {m: {s: np.empty((n_eval, raw[m].shape[1]), dtype=np.float32) for s in SEVERITIES} for m in MODALITIES}
        meta = {m: {"T": np.empty(n_eval, dtype=int), **{f"k_{s}": np.empty(n_eval, dtype=int) for s in SEVERITIES},
                    **{f"start_{s}": np.empty(n_eval, dtype=int) for s in SEVERITIES}} for m in MODALITIES}
        check_text = 0.0
        t0 = time.perf_counter()
        for j, row in enumerate(eval_rows):
            for m in MODALITIES:
                seq = seqs[m][j]
                T = steps(m, seq)
                if m == "text":
                    check_text = max(check_text, float(np.abs(encoder.pooled(seq) - raw[m][row]).max()))
                else:
                    assert np.array_equal(pooled_frames(seq, 0, 0).astype(np.float32), raw[m][row]), (m, ids_eval[j], "C2")
                spans = []
                meta[m]["T"][j] = T
                for s in SEVERITIES:
                    start, k = block(T, SEVERITY[s], float(u[m][row]))
                    meta[m][f"k_{s}"][j], meta[m][f"start_{s}"][j] = k, start
                    spans.append(set(range(start, start + k)))
                    if k == 0:
                        corrupted[m][s][j] = raw[m][row]
                    elif m == "text":
                        corrupted[m][s][j] = encoder.pooled(text_ids(seq, start, k)).astype(np.float32)
                    else:
                        corrupted[m][s][j] = pooled_frames(seq, start, k).astype(np.float32)
                assert spans[0] <= spans[1] <= spans[2], (m, ids_eval[j], "C4 nesting")
                assert (meta[m]["k_mild"][j] == 0) == (T == 1), (m, ids_eval[j], "C4 k = 0 only where T = 1")
            if (j + 1) % 200 == 0:
                log.info("corrupted %d / %d rows (%.0f s)", j + 1, n_eval, time.perf_counter() - t0)
        assert check_text <= TEXT_TOL, f"C1: re-encoded text differs from stored r_T by {check_text}"
        log.info("C1 text re-encoding max |difference| %.2e (tolerance %.0e); C2 audio/visual pooling exact; C4 nested", check_text, TEXT_TOL)

        # predictions of every frozen model; C3 (P09 reference) and C5 (non-target modalities unchanged)
        ref = pd.read_csv(RESULTS / "p09_freeze_baseline/frozen_reference_predictions.csv", dtype={"id": str})
        frames, check_ref = [], 0.0
        offset = 0
        pos: dict[str, slice] = {}
        for sp in SPLITS:
            rows = split_rows[sp]
            sl = slice(offset, offset + len(rows))
            pos[sp] = sl
            offset += len(rows)
            ids = ids_eval[sl]
            r_split = {m: raw[m][rows] for m in MODALITIES}
            for mdl in models:
                orig = mdl.predict_raw(r_split)
                rs = ref[(ref["split"] == sp) & (ref["seed"] == mdl.seed)].set_index("id")["pred"].loc[ids].to_numpy()
                check_ref = max(check_ref, float(np.abs(orig - rs).max()))
                frames.append(pd.DataFrame({"id": ids, "split": sp, "model_seed": mdl.seed, "modality": "none", "severity": "none", "pred": orig}))
            for m in MODALITIES:
                for s in SEVERITIES:
                    r_int = {**r_split, m: corrupted[m][s][sl]}
                    assert all(np.array_equal(r_int[k], raw[k][rows]) for k in MODALITIES if k != m), (sp, m, s, "C5")
                    for mdl in models:
                        frames.append(pd.DataFrame({"id": ids, "split": sp, "model_seed": mdl.seed, "modality": m,
                                                    "severity": s, "pred": mdl.predict_raw(r_int)}))
        assert check_ref <= TOL, f"C3: originals differ from P09 reference predictions by {check_ref}"
        table = pd.concat(frames, ignore_index=True)
        table.to_csv(results_dir / "predictions.csv", index=False, lineterminator="\n", float_format="%.7f")
        pred_sha = ch_sims.sha256_file(results_dir / "predictions.csv")
        blocks = pd.concat([pd.DataFrame({"id": ids_eval, "split": eval_split, "modality": m, "T": meta[m]["T"],
                                          "u": u[m][eval_rows], **{f"{q}_{s}": meta[m][f"{q}_{s}"] for s in SEVERITIES for q in ("k", "start")}})
                            for m in MODALITIES], ignore_index=True)
        blocks.to_csv(results_dir / "corruption_blocks.csv", index=False, lineterminator="\n")
        blocks_sha = ch_sims.sha256_file(results_dir / "corruption_blocks.csv")

        # everything below is computed from the stored predictions
        stored = pd.read_csv(results_dir / "predictions.csv", dtype={"id": str})
        check_round = float(np.abs(stored["pred"].to_numpy() - table["pred"].to_numpy()).max())
        resamples = int(config["statistics"]["bootstrap_resamples"])
        out: dict[str, Any] = {}
        cs_test_primary = None
        for sp in SPLITS:
            sl, rows = pos[sp], split_rows[sp]
            n = len(rows)
            per_seed = {s: per_sample(stored, y_by_id, s, sp) for s in seeds}
            ids = per_seed[primary][0]
            assert (ids == ids_eval[sl]).all() and all((per_seed[s][0] == ids).all() for s in seeds)
            cs = per_seed[primary][1]
            if sp == "test":
                cs_test_primary = cs
            boot = numpy_rng(derive_seed(0, "bootstrap", PROMPT, sp)).integers(0, n, size=(resamples, n))
            p_sel = stored[(stored["split"] == sp) & (stored["model_seed"] == primary)]
            orig = p_sel[p_sel["severity"] == "none"].set_index("id")["pred"].loc[ids].to_numpy()
            y = y_by_id.loc[ids].to_numpy()
            mae_orig = float(np.mean(np.abs(np.clip(orig, -1, 1) - np.clip(y, -1, 1))))
            out[sp] = {"rows": n, "mae_original": mae_orig, "conditions": {}, "monotonicity": {}, "seeds_summary": {}}
            for m in MODALITIES:
                z0 = F.normalize(m, raw[m][rows], stats)
                T = meta[m]["T"][sl]
                for s in SEVERITIES:
                    corr = p_sel[(p_sel["severity"] == s) & (p_sel["modality"] == m)].set_index("id")["pred"].loc[ids].to_numpy()
                    rep = corrupted[m][s][sl]
                    disp = np.sqrt(np.mean((F.normalize(m, rep, stats).astype(np.float64) - z0) ** 2, axis=1))
                    k = meta[m][f"k_{s}"][sl]
                    out[sp]["conditions"][f"{m}/{s}"] = {
                        "modality": m, "severity": s, "fraction": SEVERITY[s],
                        "cs": estimate(cs[s][m], boot), "prediction_shift": estimate(np.abs(corr - orig), boot),
                        "displacement_rms_z": estimate(disp, boot), "sign_shares": sign_shares(cs[s][m]),
                        "mae_original": mae_orig, "mae_corrupted": float(np.mean(np.abs(np.clip(corr, -1, 1) - np.clip(y, -1, 1)))),
                        "removed_fraction_mean": float(np.mean(k / T)), "rows_k0": int((k == 0).sum()),
                        "rows_unchanged": int(sum(np.array_equal(rep[i], raw[m][rows[i]]) for i in range(n))),
                        "steps_T": {"min": int(T.min()), "median": float(np.median(T)), "max": int(T.max())}}
                out[sp]["monotonicity"][m] = {
                    "medium_minus_mild": paired(cs["medium"][m], cs["mild"][m], boot),
                    "severe_minus_medium": paired(cs["severe"][m], cs["medium"][m], boot)}
                for s in SEVERITIES:
                    sel = stored[(stored["split"] == sp) & (stored["modality"].isin(["none", m])) & (stored["severity"].isin(["none", s]))]
                    shift = {}
                    for sd in seeds:
                        q = sel[sel["model_seed"] == sd]
                        o = q[q["severity"] == "none"].set_index("id")["pred"].loc[ids].to_numpy()
                        c = q[q["severity"] == s].set_index("id")["pred"].loc[ids].to_numpy()
                        shift[sd] = float(np.mean(np.abs(c - o)))
                    vals = {sd: float(np.mean(per_seed[sd][1][s][m])) for sd in seeds}
                    out[sp]["seeds_summary"][f"{m}/{s}"] = {
                        "cs": {"mean": float(np.mean(list(vals.values()))), "std": float(np.std(list(vals.values()), ddof=1)), "per_seed": vals},
                        "prediction_shift": {"mean": float(np.mean(list(shift.values()))), "std": float(np.std(list(shift.values()), ddof=1)),
                                             "per_seed": shift}}
            for key, q in out[sp]["conditions"].items():
                log.info("%-5s %-14s CS %+.4f [%+.4f, %+.4f] | shift %.4f | disp %.3f | +%.2f/-%.2f/0 %.2f | removed %.3f | k0 %d unchanged %d | 5 seeds %+.4f +/- %.4f",
                         sp, key, q["cs"]["estimate"], *q["cs"]["ci"], q["prediction_shift"]["estimate"], q["displacement_rms_z"]["estimate"],
                         q["sign_shares"]["positive"], q["sign_shares"]["negative"], q["sign_shares"]["zero"], q["removed_fraction_mean"],
                         q["rows_k0"], q["rows_unchanged"], out[sp]["seeds_summary"][key]["cs"]["mean"], out[sp]["seeds_summary"][key]["cs"]["std"])
                run.log_metrics(split=sp, condition=key, cs=q["cs"]["estimate"], shift=q["prediction_shift"]["estimate"])
            for m, d in out[sp]["monotonicity"].items():
                log.info("%-5s %-6s medium-mild %+.4f [%+.4f, %+.4f] %s | severe-medium %+.4f [%+.4f, %+.4f] %s", sp, m,
                         d["medium_minus_mild"]["difference"], *d["medium_minus_mild"]["ci"], d["medium_minus_mild"]["result"],
                         d["severe_minus_medium"]["difference"], *d["severe_minus_medium"]["ci"], d["severe_minus_medium"]["result"])
        log.info("checks: C1 text %.2e, C3 P09 reference %.2e, stored rounding %.2e", check_text, check_ref, check_round)

        fig_dir = output_dir("figures", PROMPT, SLUG)
        figs = [figure_curve(out, fig_dir), figure_distributions(cs_test_primary, out["test"], fig_dir)]
        res = {"prompt": PROMPT, "title": TITLE, "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
               "git_commit": run.meta["environment"]["git"]["commit"], "spec": "corruption/CORRUPTION_SPEC.md",
               "definition": {"corruption": "temporal occlusion: a contiguous block of k = min(T - 1, floor(p T + 0.5)) valid steps is "
                                            "removed, start floor(u (T - k + 1)), u shared by the severities (nested blocks); "
                                            "r_m recomputed from the remaining steps",
                              "severities": SEVERITY, "text_encoder": TEXT_ENCODER,
                              "cs": "CS_m = L(y, yhat_corr,m) - L(y, yhat), L = |clip(yhat) - clip(y)|; > 0: the corruption increased the error",
                              "wording": "behavioral sensitivity measure, not a causal effect (SR4)"},
               "frozen_record": "frozen_baseline.json", "primary_seed": primary, "seeds": seeds,
               "rows": {sp: int(len(split_rows[sp])) for sp in SPLITS}, "bootstrap_resamples": resamples,
               "bootstrap_seed": f"derive_seed(0, 'bootstrap', '{PROMPT}', split)",
               "draw_seed": "default_rng(derive_seed(0, 'P24', 'occlusion', modality)).random(2281), manifest order",
               "predictions": {"path": f"results/{PROMPT.lower()}_{SLUG}/predictions.csv", "sha256": pred_sha, "rows": int(len(table)),
                               "note": "ids and predictions only; labels are never stored"},
               "blocks": {"path": f"results/{PROMPT.lower()}_{SLUG}/corruption_blocks.csv", "sha256": blocks_sha, "rows": int(len(blocks))},
               "checks": {"C1_text_reencoding_max_abs": check_text, "C1_tolerance": TEXT_TOL, "C2_audio_visual_pooling": "exact",
                          "C3_originals_vs_p09_reference_max_abs": check_ref, "C3_tolerance": TOL, "C4_blocks": "nested; k = 0 only where T = 1",
                          "C5_non_target_unchanged": "exact", "stored_vs_in_memory_predictions_max_abs": check_round},
               "results": strip(out), "figures": figs}
        write_json(results_dir / "degradation.json", res)
        csv = [{"split": sp, "modality": q["modality"], "severity": q["severity"], "fraction": q["fraction"],
                "mean_cs": q["cs"]["estimate"], "cs_ci_low": q["cs"]["ci"][0], "cs_ci_high": q["cs"]["ci"][1],
                "prediction_shift": q["prediction_shift"]["estimate"], "shift_ci_low": q["prediction_shift"]["ci"][0],
                "shift_ci_high": q["prediction_shift"]["ci"][1], "displacement_rms_z": q["displacement_rms_z"]["estimate"],
                "cs_positive": q["sign_shares"]["positive"], "cs_negative": q["sign_shares"]["negative"], "cs_zero": q["sign_shares"]["zero"],
                "mae_original": q["mae_original"], "mae_corrupted": q["mae_corrupted"], "removed_fraction_mean": q["removed_fraction_mean"],
                "rows": q["cs"]["rows"], "rows_k0": q["rows_k0"], "rows_unchanged": q["rows_unchanged"],
                "seeds_mean_cs": out[sp]["seeds_summary"][key]["cs"]["mean"], "seeds_std_cs": out[sp]["seeds_summary"][key]["cs"]["std"]}
               for sp in SPLITS for key, q in out[sp]["conditions"].items()]
        pd.DataFrame(csv).to_csv(results_dir / "degradation_table.csv", index=False, lineterminator="\n")
        write_report(results_dir / "report.md", res)
    return 0


def _axes(ax, grid: str = "y") -> None:
    ax.set_facecolor(SURFACE)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(colors=MUTED, labelsize=8, length=0)
    (ax.yaxis if grid == "y" else ax.xaxis).grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def figure_curve(out: dict[str, Any], fig_dir) -> str:
    """Prediction degradation: mean CS per modality against severity, test and validation, with 95% bootstrap CIs."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    fig, axes = plt.subplots(1, 3, figsize=(13, 4.6), facecolor=SURFACE)
    x = np.array([SEVERITY[s] for s in SEVERITIES])
    off = {"test": -0.012, "valid": 0.012}
    for ax, m in zip(axes, MODALITIES):
        _axes(ax)
        ax.axhline(0, color=AXIS, linewidth=1.2, zorder=1)
        for sp in ("valid", "test"):
            e = [out[sp]["conditions"][f"{m}/{s}"]["cs"] for s in SEVERITIES]
            est = np.array([q["estimate"] for q in e])
            lo, hi = np.array([q["ci"][0] for q in e]), np.array([q["ci"][1] for q in e])
            xs = x + off[sp]
            ax.plot(xs, est, color=SPLIT_COLOR[sp], linewidth=2, linestyle="-" if sp == "test" else (0, (4, 3)), zorder=2)
            ax.vlines(xs, lo, hi, color=SPLIT_COLOR[sp], linewidth=1.6, zorder=3)
            ax.plot(xs, est, linestyle="", marker="o", markersize=8, zorder=4,
                    markerfacecolor=SPLIT_COLOR[sp] if sp == "test" else SURFACE, markeredgecolor=SURFACE if sp == "test" else SPLIT_COLOR[sp],
                    markeredgewidth=1.5 if sp == "test" else 1.8)
        ax.set_xticks(x, [f"{SEV_NAME[s]}\n{int(SEVERITY[s] * 100)}% missing" for s in SEVERITIES])
        ax.tick_params(axis="x", colors=INK_2, labelsize=8.5)
        ax.set_xlim(0.12, 0.88)
        ax.set_title(f"{NAME[m]} occluded", color=INK, fontsize=10, loc="left")
        ax.set_ylabel("Mean CS (MAE change)", color=INK_2, fontsize=8.5)
    handles = [Line2D([], [], color=SPLIT_COLOR["test"], linewidth=2, marker="o", markersize=7, markerfacecolor=SPLIT_COLOR["test"],
                      markeredgecolor=SURFACE, label=f"Test ({out['test']['rows']} rows)"),
               Line2D([], [], color=SPLIT_COLOR["valid"], linewidth=2, linestyle=(0, (4, 3)), marker="o", markersize=7,
                      markerfacecolor=SURFACE, markeredgecolor=SPLIT_COLOR["valid"], label=f"Validation ({out['valid']['rows']} rows, reference)"),
               Line2D([], [], color=INK_2, linewidth=1.6, label="95% bootstrap CI")]
    fig.suptitle("Prediction degradation under temporal occlusion (frozen baseline, primary model)", x=0.01, y=0.985, ha="left",
                 color=INK, fontsize=12)
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.005, 0.93), ncol=3, frameon=False, fontsize=8.5, labelcolor=INK_2)
    fig.text(0.01, 0.015, "CS = L(y, ŷ_corrupted) − L(y, ŷ); its mean is the MAE change (positive: error increased). A contiguous block "
             "of the modality's valid steps is missing; the other two modalities are unchanged.\nThe y-axis scale differs between panels. "
             "CI: 1,000 bootstrap resamples of rows per split. A behavioral sensitivity measure, not a causal effect.",
             color=MUTED, fontsize=7.5, linespacing=1.5)
    fig.tight_layout(rect=(0, 0.08, 1, 0.88))
    path = fig_dir / "degradation_curve.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return path.relative_to(PROJECT_ROOT).as_posix()


def figure_distributions(cs: dict[str, dict[str, np.ndarray]], q: dict[str, Any], fig_dir) -> str:
    """Per-sample CS on test (primary model) per modality and severity: dots, median and IQR, mean with 95% CI."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    jitter = np.random.default_rng(derive_seed(0, "P24", "figure-jitter"))
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.4), facecolor=SURFACE)
    for ax, m in zip(axes, MODALITIES):
        _axes(ax, grid="x")
        ax.axvline(0, color=AXIS, linewidth=1.2, zorder=1)
        for yy, s in enumerate(SEVERITIES):
            v = cs[s][m]
            ax.scatter(v, yy + jitter.uniform(-0.28, 0.28, len(v)), s=5, color=SEV_COLOR[s], alpha=0.4, linewidths=0, zorder=2)
            q1, med, q3 = np.percentile(v, [25, 50, 75])
            ax.add_patch(plt.Rectangle((q1, yy - 0.32), q3 - q1, 0.64, fill=False, edgecolor=INK_2, linewidth=1.0, zorder=3))
            ax.vlines(med, yy - 0.32, yy + 0.32, color=INK_2, linewidth=1.6, zorder=3)
            e = q["conditions"][f"{m}/{s}"]["cs"]
            ax.hlines(yy, *e["ci"], color=INK, linewidth=2.2, zorder=4)
            ax.plot(e["estimate"], yy, marker="D", markersize=7, markerfacecolor=SEV_COLOR[s], markeredgecolor=INK,
                    markeredgewidth=1.0, linestyle="", zorder=5)
        ax.set_yticks(range(len(SEVERITIES)), [f"{SEV_NAME[s]} ({int(SEVERITY[s] * 100)}%)" for s in SEVERITIES])
        ax.tick_params(axis="y", colors=INK_2, labelsize=8.5)
        ax.set_ylim(len(SEVERITIES) - 0.4, -0.6)
        ax.set_title(f"{NAME[m]} occluded", color=INK, fontsize=10, loc="left")
        ax.set_xlabel("CS = L(y, ŷ_corrupted) − L(y, ŷ)", color=INK_2, fontsize=8)
    handles = [Line2D([], [], marker="D", markersize=7, markerfacecolor=MUTED, markeredgecolor=INK, linestyle="", label="mean"),
               Line2D([], [], color=INK, linewidth=2.2, label="95% bootstrap CI of the mean"),
               plt.Rectangle((0, 0), 1, 1, fill=False, edgecolor=INK_2, label="median and interquartile range"),
               Line2D([], [], marker="o", markersize=4, color=MUTED, alpha=0.6, linestyle="", label="one test sample")]
    fig.suptitle(f"Corruption sensitivity per test sample (primary model; {q['rows']} test rows)", x=0.01, y=0.985, ha="left",
                 color=INK, fontsize=12)
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.005, 0.93), ncol=4, frameon=False, fontsize=8.5, labelcolor=INK_2)
    fig.text(0.01, 0.015, "Severity = share of the modality's valid steps missing (one contiguous block, nested across severities). "
             "The x-axis scale differs between panels. CI: 1,000 bootstrap resamples of test rows.", color=MUTED, fontsize=7.5)
    fig.tight_layout(rect=(0, 0.05, 1, 0.88))
    path = fig_dir / "cs_distributions.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return path.relative_to(PROJECT_ROOT).as_posix()


def _fmt(v: dict[str, Any], d: int = 4, sign: bool = True) -> str:
    f = f"+.{d}f" if sign else f".{d}f"
    return f"{v['estimate']:{f}} [{v['ci'][0]:{f}}, {v['ci'][1]:{f}}]"


def write_report(path, res: dict[str, Any]) -> None:
    r, ck = res["results"], res["checks"]
    L = [f"# {PROMPT} — {TITLE}: report", "",
         f"Corruption pre-registered in `{res['spec']}` (Gate G5 in `analysis/GATE_CRITERIA.md`). Frozen baseline "
         f"(`{res['frozen_record']}`, checksums asserted), primary model seed {res['primary_seed']}, 5-seed summaries over seeds "
         f"{res['seeds']}. Rows: {res['rows']['valid']} validation, {res['rows']['test']} test. {res['bootstrap_resamples']} bootstrap "
         f"resamples per split ({res['bootstrap_seed']}). Run `{res['run_dir']}`, commit `{(res['git_commit'] or '')[:12]}`.", "",
         f"- **Corruption:** {res['definition']['corruption']}. Severities: " +
         ", ".join(f"{s} {p}" for s, p in res["definition"]["severities"].items()) + ".",
         f"- **Text** is re-encoded by `{res['definition']['text_encoder']['repo']}` (revision "
         f"`{res['definition']['text_encoder']['revision'][:7]}`); audio and visual are re-pooled from the remaining frames.",
         f"- **CS:** {res['definition']['cs']}.", f"- **Wording:** {res['definition']['wording']}.", ""]
    for sp in ("test", "valid"):
        L += [f"## Prediction degradation — {SPLIT_NAME[sp].lower()} ({r[sp]['rows']} rows; primary model; original MAE "
              f"{r[sp]['mae_original']:.4f})", "",
              "| Modality | Severity | Mean CS = MAE change [95% CI] | Prediction shift [95% CI] | Displacement (RMS z) | CS > 0 / < 0 / = 0 | "
              "MAE corrupted | 5 seeds mean CS |", "|---|---|---|---|---|---|---|---|"]
        for key, q in r[sp]["conditions"].items():
            sh, ss = q["sign_shares"], r[sp]["seeds_summary"][key]["cs"]
            L.append(f"| {NAME[q['modality']]} | {SEV_NAME[q['severity']]} ({int(q['fraction'] * 100)}%) | {_fmt(q['cs'])} | "
                     f"{_fmt(q['prediction_shift'], 4, False)} | {q['displacement_rms_z']['estimate']:.3f} | "
                     f"{sh['positive']:.2f} / {sh['negative']:.2f} / {sh['zero']:.2f} | {q['mae_corrupted']:.4f} | "
                     f"{ss['mean']:+.4f} ± {ss['std']:.4f} |")
        L += ["", f"**Severity monotonicity ({SPLIT_NAME[sp].lower()}, paired differences of mean CS; descriptive)**", "",
              "| Modality | Medium − mild | Severe − medium |", "|---|---|---|"]
        for m, d in r[sp]["monotonicity"].items():
            a, b = d["medium_minus_mild"], d["severe_minus_medium"]
            L.append(f"| {NAME[m]} | {a['difference']:+.4f} [{a['ci'][0]:+.4f}, {a['ci'][1]:+.4f}] {a['result']} | "
                     f"{b['difference']:+.4f} [{b['ci'][0]:+.4f}, {b['ci'][1]:+.4f}] {b['result']} |")
        L += ["", f"**Corruption actually applied ({SPLIT_NAME[sp].lower()})**", "",
              "| Modality | Valid steps T (min / median / max) | Severity | Mean fraction removed k/T | Rows with k = 0 | Rows unchanged |",
              "|---|---|---|---:|---:|---:|"]
        for key, q in r[sp]["conditions"].items():
            t = q["steps_T"]
            L.append(f"| {NAME[q['modality']]} | {t['min']} / {t['median']:g} / {t['max']} | {SEV_NAME[q['severity']]} | "
                     f"{q['removed_fraction_mean']:.3f} | {q['rows_k0']} | {q['rows_unchanged']} |")
        L.append("")
    L += ["## 5 frozen seed models (mean ± std of the per-model mean, ddof = 1)", "",
          "| Split | Modality | Severity | Mean CS | Prediction shift |", "|---|---|---|---|---|"]
    for sp in ("test", "valid"):
        for key, s in r[sp]["seeds_summary"].items():
            m, sev = key.split("/")
            L.append(f"| {SPLIT_NAME[sp]} | {NAME[m]} | {SEV_NAME[sev]} | {s['cs']['mean']:+.4f} ± {s['cs']['std']:.4f} | "
                     f"{s['prediction_shift']['mean']:.4f} ± {s['prediction_shift']['std']:.4f} |")
    L += ["", "## Checks (all asserted by the run)", "",
          f"- C1: re-encoding the uncorrupted text reproduces the stored r_T, max |difference| {ck['C1_text_reencoding_max_abs']:.1e} "
          f"(tolerance {ck['C1_tolerance']:.0e}).",
          f"- C2: uncorrupted audio and visual pooling reproduces the stored r_A and r_V ({ck['C2_audio_visual_pooling']}).",
          f"- C3: originals vs P09 frozen reference predictions, max |difference| {ck['C3_originals_vs_p09_reference_max_abs']:.1e}.",
          f"- C4: blocks {ck['C4_blocks']}. C5: non-target modalities unchanged ({ck['C5_non_target_unchanged']}).",
          f"- Stored (7 decimals) vs in-memory predictions: max |difference| {ck['stored_vs_in_memory_predictions_max_abs']:.1e}. Every "
          "number above is computed from the stored file through `analysis.sensitivity.per_sample`.", "",
          "No relationship between CS and any CMC is computed here. That is P25 (Table 9, Gate G5).", "",
          f"Per-sample predictions: `{res['predictions']['path']}` (sha256 `{res['predictions']['sha256'][:12]}…`, {res['predictions']['rows']} "
          f"rows; {res['predictions']['note']}). Blocks: `{res['blocks']['path']}` (sha256 `{res['blocks']['sha256'][:12]}…`). Figures: " +
          ", ".join(f"`{f}`" for f in res["figures"])]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
