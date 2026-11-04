"""P23: Weight–Contribution Gap between learned modality weights and normalized CMC, as pre-registered in
analysis/WCG_SPEC.md.

- Learned importance: the per-sample weights of the gating model (P21) and the attention model (P22) on the original
  457 test rows, from their checksummed CPU loaders (they must equal the saved weights.csv).
- Primary comparison (Saanvi's answer A, before any computation): each model's own CMC. The intervened inputs of P19
  (zero, mean, noise mild/medium/severe, proposed P14 candidate, random reference; unchanged, SR3) are run through
  the 5 seed models of each family; CMC_m = L(y, yhat_CF,m) - L(y, yhat) and C_m = |CMC_m| / sum_k |CMC_k| per row
  (analysis/cmc.py). Secondary: the frozen baseline's P19 CMC.
- Per row: WCG = (1/3) sum_m |w_m - C_m|, and Spearman, Kendall tau-b and pairwise ranking agreement between the
  weights and |CMC| (analysis/wcg.py). References: equal weights, and weights and contributions paired at random.
- Every number comes from the stored predictions.csv through analysis.cmc.per_sample. Uncertainty: 1,000 paired
  resamples of the test rows, RNG derive_seed(0, "bootstrap", "P23"). WCG is an agreement diagnostic, not evidence of
  causal faithfulness; CMC is a counterfactual contribution estimate, not a causal effect (SR4).

    .venv/Scripts/python -m experiments.p23_weight_contribution_gap
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from analysis.cmc import CONDITIONS, MODALITIES, PREDICTIONS, estimate, per_sample
from analysis.semantic import ci
from analysis.stability import agreement, defined, difference, set_ranking, vectors, weights
from analysis.wcg import ALL_STATS, columns, pair_matrices, per_row, row_correlations, uniform, unpaired_estimate
from common import ch_sims
from common import features as F
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed, numpy_rng
from interventions.conventional import NOISE_SEVERITY, gaussian_noise, mean_replace, zero_mask
from models.attention import AttentionModel
from models.frozen import FrozenBaseline, load_record as load_frozen_record
from models.gating import GatingModel

PROMPT, SLUG, TITLE = "P23", "weight_contribution_gap", "Compute Weight–Contribution Gap"
RESULTS = PROJECT_ROOT / "results"
FAMILIES = ("gating", "attention")
LOADERS = {"gating": GatingModel, "attention": AttentionModel}
SOURCE = {"gating": "p21_gating_model", "attention": "p22_attention_model"}
FAMILY = {"gating": "Gating", "attention": "Attention"}
TABLE = ("zero", "mean", "noise_medium", "proposed")            # Supplementary S3 rows; random follows as reference
SHOWN = TABLE + ("random",)
VERSUS = ("zero", "mean", "noise_medium", "random")              # descriptive proposed - X differences
WCOLS = [f"w_{m}" for m in MODALITIES]
LABEL = {"zero": "Zero", "mean": "Mean", "noise_mild": "Noise (mild)", "noise_medium": "Noise (medium)",
         "noise_severe": "Noise (severe)", "proposed": "Proposed", "random": "Random training (reference)"}
STAT_LABEL = {"wcg": "WCG", "spearman": "Spearman ρ", "kendall": "Kendall τ_b", "agreement": "Ranking agreement (PA)"}
NAME = {"text": "Text", "audio": "Audio", "visual": "Visual"}
COLORS = {"zero": "#2a78d6", "mean": "#eb6834", "noise_medium": "#1baf7a", "proposed": "#eda100", "random": "#e87ba4"}  # P16 slots
MODEL_COLOR = {"gating": "#008300", "attention": "#4a3aa7"}      # P21 / P22 reference slots 6 and 7
INK, INK_2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
TOL = 1e-6


def strip(q: Any) -> Any:
    """Drop bootstrap draws for JSON output."""
    if isinstance(q, dict):
        return {k: strip(v) for k, v in q.items() if not k.endswith("draws")}
    if isinstance(q, list):
        return [strip(v) for v in q]
    return q


def compare(w: np.ndarray, cmc_c: dict[str, np.ndarray], norm_c: dict[str, np.ndarray], boot: np.ndarray,
            counts: np.ndarray) -> dict[str, Any]:
    """WCG_SPEC §4-§5 for one model, intervention and CMC source: per-row means with CIs, the uniform-weight and
    unpaired references, and the paired differences to them."""
    c, a = columns(norm_c), vectors(cmc_c)
    rows = per_row(w, c, a)
    out: dict[str, Any] = {k: estimate(rows[k], boot) for k in ALL_STATS}
    out["uniform_wcg"] = estimate(uniform(c), boot)
    out["wcg_minus_uniform"] = difference(out["wcg"], out["uniform_wcg"])
    mats = pair_matrices(w, c, a)
    out["unpaired"] = {k: unpaired_estimate(mats[k], counts) for k in ALL_STATS}
    out["minus_unpaired"] = {k: difference(out[k], out["unpaired"][k]) for k in ALL_STATS}
    out["excluded_rows"] = {"wcg": int(np.isnan(rows["wcg"]).sum()), "ranking": int((~defined(a)).sum())}
    return out


def points(q: dict[str, Any]) -> dict[str, float]:
    """The point estimates of one compare() result, for the 5-seed summaries."""
    return {**{k: q[k]["estimate"] for k in ALL_STATS}, "uniform_wcg": q["uniform_wcg"]["estimate"],
            **{f"unpaired_{k}": q["unpaired"][k]["estimate"] for k in ALL_STATS}}


def seed_summary(per_seed: dict[int, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    keys = points(next(iter(per_seed.values())))
    vals = {s: points(q) for s, q in per_seed.items()}
    return {k: {"mean": float(np.mean([v[k] for v in vals.values()])), "std": float(np.std([v[k] for v in vals.values()], ddof=1)),
                "per_seed": {str(s): v[k] for s, v in vals.items()}} for k in keys}


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: {TITLE}"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "wcg", config) as run:
        log = run.logger
        results_dir = output_dir("results", PROMPT, SLUG)
        frozen_record = load_frozen_record()  # asserts every frozen checksum
        frozen = FrozenBaseline.load_all()
        primary, seeds = int(frozen_record["primary_seed"]), [mdl.seed for mdl in frozen]
        models = {f: LOADERS[f].load_all() for f in FAMILIES}  # assert the gating / attention checksums
        for f in FAMILIES:
            assert [mdl.seed for mdl in models[f]] == seeds, f
        manifest = F.load_manifest()
        masks = {s: F.usable(manifest, s) for s in ("train", "test")}
        ids_all = manifest["id"].to_numpy()
        row_of = pd.Series(np.arange(len(manifest)), index=manifest["id"])
        raw, stats = F.load_pooled("raw"), F.load_normalization()
        y_by_id = pd.Series(F.load_labels(manifest)["M"].to_numpy(dtype=np.float64), index=manifest["id"])

        # check 3: frozen inputs (P11 training means, P14 candidates)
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
        log.info("%s: %d test rows; %s x %d seed models (primary %d); %d conditions x %d modalities", PROMPT, n,
                 "/".join(FAMILIES), len(seeds), primary, len(CONDITIONS), len(MODALITIES))

        # P19's intervened inputs, rebuilt with the same functions and files (check 4: non-targets unchanged)
        test_cand = cand[cand["split"] == "test"]
        inputs: dict[str, dict[str, dict[str, np.ndarray]]] = {c: {} for c in CONDITIONS}
        for m in MODALITIES:
            cm = test_cand[test_cand["modality"] == m].set_index("id").loc[ids]
            assert len(cm) == n and cm["candidate_id"].notna().all() and cm["random_candidate_id"].notna().all()
            c_rows, rand_rows = row_of.loc[cm["candidate_id"]].to_numpy(), row_of.loc[cm["random_candidate_id"]].to_numpy()
            assert masks["train"][c_rows].all() and masks["train"][rand_rows].all(), "candidates must be usable training rows"
            built = {"zero": zero_mask(r_test, m), "mean": mean_replace(r_test, m, np.asarray(means[m])),
                     **{f"noise_{s}": gaussian_noise(r_test, m, stats[m][1], s) for s in NOISE_SEVERITY},
                     "proposed": {**r_test, m: raw[m][c_rows]}, "random": {**r_test, m: raw[m][rand_rows]}}
            for c, r_int in built.items():
                assert all(np.array_equal(r_int[k], r_test[k]) for k in MODALITIES if k != m), (m, c, "non-target changed")
                inputs[c][m] = r_int

        # check 1: the frozen baseline on these inputs reproduces P19's stored predictions
        p19 = json.loads((RESULTS / "p19_compute_cmc/cmc.json").read_text(encoding="utf-8"))
        p19_sha = ch_sims.sha256_file(PREDICTIONS)
        assert p19_sha == p19["predictions"]["sha256"], "P19 predictions.csv differs from its record"
        p19_pred = pd.read_csv(PREDICTIONS, dtype={"id": str})
        p19_by = {k: g.set_index("id")["pred"] for k, g in p19_pred.groupby(["model_seed", "modality", "condition"])}
        check_p19 = 0.0
        for mdl in frozen:
            check_p19 = max(check_p19, float(np.abs(mdl.predict_raw(r_test) - p19_by[(mdl.seed, "none", "original")].loc[ids].to_numpy()).max()))
            for c in CONDITIONS:
                for m in MODALITIES:
                    d = np.abs(mdl.predict_raw(inputs[c][m]) - p19_by[(mdl.seed, m, c)].loc[ids].to_numpy()).max()
                    check_p19 = max(check_p19, float(d))
        assert check_p19 <= TOL, f"P23 inputs do not reproduce P19's frozen predictions ({check_p19})"

        # check 2: the loaders' weights and predictions on the original rows are P21's / P22's saved ones
        W: dict[str, dict[int, np.ndarray]] = {f: {} for f in FAMILIES}
        orig: dict[str, dict[int, np.ndarray]] = {f: {} for f in FAMILIES}
        check_w: dict[str, dict[str, float]] = {}
        weights_src = {}
        for f in FAMILIES:
            res_f = json.loads((RESULTS / SOURCE[f] / "results.json").read_text(encoding="utf-8"))
            entry = res_f["weights_csv"]
            actual = ch_sims.sha256_file(PROJECT_ROOT / entry["path"])
            assert actual == entry["sha256"], f"{entry['path']}: sha256 {actual} != recorded {entry['sha256']}"
            weights_src[f] = entry
            saved = pd.read_csv(PROJECT_ROOT / entry["path"], dtype={"id": str})
            saved = saved[saved["split"] == "test"].set_index(["seed", "id"])
            dp = dw = ds = 0.0
            for mdl in models[f]:
                yhat, w = mdl.predict_raw(r_test)
                w = w.astype(np.float64)
                sv = saved.loc[mdl.seed].loc[ids]
                dp = max(dp, float(np.abs(yhat - sv["pred"].to_numpy()).max()))
                dw = max(dw, float(np.abs(w - sv[WCOLS].to_numpy()).max()))
                ds = max(ds, float(np.abs(w.sum(axis=1) - 1).max()))
                assert w.min() >= 0 and w.max() <= 1, f
                W[f][mdl.seed], orig[f][mdl.seed] = w, yhat
            check_w[f] = {"prediction_max_abs": dp, "weights_max_abs": dw, "weight_sum_max_abs_dev": ds}
            assert max(dp, dw, ds) <= TOL, (f, check_w[f])

        # predictions of every gating / attention model on every intervened input; stored, then re-read
        rows = []
        for f in FAMILIES:
            for mdl in models[f]:
                rows.append(pd.DataFrame({"id": ids, "model": f, "model_seed": mdl.seed, "modality": "none",
                                          "condition": "original", "pred": orig[f][mdl.seed]}))
                for c in CONDITIONS:
                    for m in MODALITIES:
                        rows.append(pd.DataFrame({"id": ids, "model": f, "model_seed": mdl.seed, "modality": m,
                                                  "condition": c, "pred": mdl.predict_raw(inputs[c][m])[0]}))
        table = pd.concat(rows, ignore_index=True)
        table.to_csv(results_dir / "predictions.csv", index=False, lineterminator="\n", float_format="%.7f")
        pred_sha = ch_sims.sha256_file(results_dir / "predictions.csv")
        stored = pd.read_csv(results_dir / "predictions.csv", dtype={"id": str})
        check_round = float(np.abs(stored["pred"].to_numpy() - table["pred"].to_numpy()).max())
        assert check_round <= TOL, check_round
        own = {f: {s: per_sample(stored[stored["model"] == f].drop(columns="model"), y_by_id, s) for s in seeds} for f in FAMILIES}
        base = {s: per_sample(p19_pred, y_by_id, s) for s in seeds}
        assert all((own[f][s][0] == ids).all() for f in FAMILIES for s in seeds) and all((base[s][0] == ids).all() for s in seeds)

        resamples = int(config["statistics"]["bootstrap_resamples"])
        boot = numpy_rng(derive_seed(0, "bootstrap", PROMPT)).integers(0, n, size=(resamples, n))
        counts = weights(boot, n)

        # §4-§5 (primary: own CMC; §7.4 secondary: the frozen baseline's CMC), every seed
        main_q: dict[str, dict[str, dict[int, Any]]] = {f: {c: {} for c in CONDITIONS} for f in FAMILIES}
        sec_q: dict[str, dict[str, dict[int, Any]]] = {f: {c: {} for c in CONDITIONS} for f in FAMILIES}
        for f in FAMILIES:
            for s in seeds:
                for c in CONDITIONS:
                    main_q[f][c][s] = compare(W[f][s], own[f][s][1][c], own[f][s][2][c], boot, counts)
                    sec_q[f][c][s] = compare(W[f][s], base[s][1][c], base[s][2][c], boot, counts)
            log.info("%s: per-row comparisons done", f)

        # §6 proposed - X (primary model, own CMC)
        diffs = {f: {k: {v: difference(main_q[f]["proposed"][primary][k], main_q[f][v][primary][k]) for v in VERSUS}
                     for k in ALL_STATS} for f in FAMILIES}

        # §7.1 own-model CMC summary
        own_summary: dict[str, Any] = {f: {c: {} for c in CONDITIONS} for f in FAMILIES}
        for f in FAMILIES:
            for c in CONDITIONS:
                for m in MODALITIES:
                    e = {"cmc": estimate(own[f][primary][1][c][m], boot), "normalized": estimate(own[f][primary][2][c][m], boot),
                         "normalized_undefined_rows": {str(s): int(np.isnan(own[f][s][2][c][m]).sum()) for s in seeds}}
                    for q, k in (("cmc", 1), ("normalized", 2)):
                        vals = [float(np.nanmean(own[f][s][k][c][m])) for s in seeds]
                        e[q]["seeds_mean"], e[q]["seeds_std"] = float(np.mean(vals)), float(np.std(vals, ddof=1))
                    own_summary[f][c][m] = e

        # §7.2 sample-level correlation per modality (w_m vs C_m across rows)
        sample_q: dict[str, Any] = {f: {c: {} for c in CONDITIONS} for f in FAMILIES}
        for f in FAMILIES:
            for c in CONDITIONS:
                for j, m in enumerate(MODALITIES):
                    r = row_correlations(W[f][primary][:, j], own[f][primary][2][c][m], boot)
                    others = {s: row_correlations(W[f][s][:, j], own[f][s][2][c][m]) for s in seeds}
                    sample_q[f][c][m] = {k: {"estimate": r[k], "ci": ci(r[f"{k}_draws"]),
                                             "seeds_mean": float(np.mean([o[k] for o in others.values()])),
                                             "seeds_std": float(np.std([o[k] for o in others.values()], ddof=1))}
                                         for k in ("spearman", "kendall")}
            log.info("%s: sample-level correlations done", f)

        # §7.3 set-level rankings; §7.5 own CMC ranking vs the frozen baseline's
        set_q = {f: {"weights": {str(s): set_ranking({m: W[f][s][:, j] for j, m in enumerate(MODALITIES)}) for s in seeds},
                     "own_cmc": {c: {str(s): set_ranking(own[f][s][2][c]) for s in seeds} for c in CONDITIONS}}
                 for f in FAMILIES}
        set_q["frozen_baseline_cmc"] = {c: {str(s): set_ranking(base[s][2][c]) for s in seeds} for c in CONDITIONS}
        own_vs_base = {f: {c: estimate(agreement(vectors(own[f][primary][1][c]), vectors(base[primary][1][c]))["agreement"], boot)
                           for c in CONDITIONS} for f in FAMILIES}

        for f in FAMILIES:
            for c in CONDITIONS:
                q = main_q[f][c][primary]
                log.info("%-9s %-13s WCG %.4f [%.4f, %.4f] (uniform %.4f, unpaired %.4f) | rho %.3f | tau %.3f | PA %.3f "
                         "(unpaired %.3f) | excluded %s", f, c, q["wcg"]["estimate"], *q["wcg"]["ci"], q["uniform_wcg"]["estimate"],
                         q["unpaired"]["wcg"]["estimate"], q["spearman"]["estimate"], q["kendall"]["estimate"],
                         q["agreement"]["estimate"], q["unpaired"]["agreement"]["estimate"], q["excluded_rows"])
                run.log_metrics(model=f, condition=c, wcg=q["wcg"]["estimate"], spearman=q["spearman"]["estimate"],
                                kendall=q["kendall"]["estimate"], agreement=q["agreement"]["estimate"])
        log.info("checks: P19 inputs %.2e, weights %s, rounding %.2e", check_p19, check_w, check_round)

        fig_dir = output_dir("figures", PROMPT, SLUG)
        figs = [figure_weight_vs_contribution(W, own, own_summary, sample_q, primary, n, fig_dir),
                figure_wcg(W, own, main_q, primary, n, fig_dir)]
        res = {"prompt": PROMPT, "title": TITLE, "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
               "git_commit": run.meta["environment"]["git"]["commit"], "spec": "analysis/WCG_SPEC.md",
               "definition": {"weights": "w_m = the model's per-sample modality weight on the original test row (gate weights, "
                                         "P21; attention weights, P22); w_m in (0, 1), sum 1",
                              "contribution": "C_m = |CMC_m| / sum_k |CMC_k| per row and intervention, CMC_m = L(y, yhat_CF,m) - "
                                              "L(y, yhat) of the same model (primary) or the frozen baseline (secondary)",
                              "normalization": "both are per-sample compositions on the same simplex; no further rescaling",
                              "wcg": "WCG = (1/3) sum_m |w_m - C_m| per row; mean over rows",
                              "ranking": "Spearman rho, Kendall tau-b, pairwise ranking agreement between w and |CMC| per row",
                              "wording": "agreement diagnostic, not evidence of causal faithfulness; CMC is a counterfactual "
                                         "contribution estimate, not a causal effect (SR4)"},
               "decision_which_cmc": "Answer A (Saanvi, 2026-11-04, before any computation): own-model CMC primary, frozen "
                                     "baseline's P19 CMC secondary",
               "primary_seed": primary, "seeds": seeds, "test_rows": n, "bootstrap_resamples": resamples,
               "bootstrap_seed": f"derive_seed(0, 'bootstrap', '{PROMPT}')",
               "inputs": {"p19_predictions_sha256": p19_sha, "candidates_sha256": cand_sha, "train_means": means_entry,
                          "weights_csv": weights_src},
               "predictions": {"path": f"results/{PROMPT.lower()}_{SLUG}/predictions.csv", "sha256": pred_sha, "rows": int(len(table)),
                               "note": "ids and predictions only; labels, per-row CMC, C and WCG are never stored"},
               "checks": {"frozen_on_p23_inputs_vs_p19_max_abs": check_p19, "weights_vs_saved": check_w,
                          "stored_vs_in_memory_predictions_max_abs": check_round, "tolerance": TOL},
               "own_cmc": {f: {c: strip(main_q[f][c][primary]) for c in CONDITIONS} for f in FAMILIES},
               "own_cmc_seeds": {f: {c: seed_summary(main_q[f][c]) for c in CONDITIONS} for f in FAMILIES},
               "proposed_minus": {f: strip(diffs[f]) for f in FAMILIES},
               "frozen_baseline_cmc": {f: {c: strip(sec_q[f][c][primary]) for c in CONDITIONS} for f in FAMILIES},
               "frozen_baseline_cmc_seeds": {f: {c: seed_summary(sec_q[f][c]) for c in CONDITIONS} for f in FAMILIES},
               "own_cmc_summary": {f: strip(own_summary[f]) for f in FAMILIES},
               "sample_correlations": sample_q, "set_rankings": set_q,
               "own_vs_frozen_ranking_agreement": {f: strip(own_vs_base[f]) for f in FAMILIES}, "figures": figs}
        write_json(results_dir / "wcg.json", res)
        csv = []
        for comp, key in (("own", "own_cmc"), ("frozen_baseline", "frozen_baseline_cmc")):
            for f in FAMILIES:
                for c in CONDITIONS:
                    q, sq = res[key][f][c], res[f"{key}_seeds"][f][c]
                    for k in ALL_STATS:
                        csv.append({"comparison": comp, "model": f, "condition": c, "statistic": k, "estimate": q[k]["estimate"],
                                    "ci_low": q[k]["ci"][0], "ci_high": q[k]["ci"][1], "rows": q[k]["rows"],
                                    "seeds_mean": sq[k]["mean"], "seeds_std": sq[k]["std"]})
                        csv.append({"comparison": comp, "model": f, "condition": c, "statistic": f"unpaired_{k}",
                                    "estimate": q["unpaired"][k]["estimate"], "ci_low": q["unpaired"][k]["ci"][0],
                                    "ci_high": q["unpaired"][k]["ci"][1], "rows": n * n,
                                    "seeds_mean": sq[f"unpaired_{k}"]["mean"], "seeds_std": sq[f"unpaired_{k}"]["std"]})
                    csv.append({"comparison": comp, "model": f, "condition": c, "statistic": "uniform_wcg",
                                "estimate": q["uniform_wcg"]["estimate"], "ci_low": q["uniform_wcg"]["ci"][0],
                                "ci_high": q["uniform_wcg"]["ci"][1], "rows": q["uniform_wcg"]["rows"],
                                "seeds_mean": sq["uniform_wcg"]["mean"], "seeds_std": sq["uniform_wcg"]["std"]})
        pd.DataFrame(csv).to_csv(results_dir / "wcg_table.csv", index=False, lineterminator="\n")
        write_report(results_dir / "report.md", res)
    return 0


def _axes(ax, grid_axis: str = "x") -> None:
    ax.set_facecolor(SURFACE)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
    ax.tick_params(colors=MUTED, labelsize=8, length=0)
    if grid_axis in ("x", "both"):
        ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    if grid_axis in ("y", "both"):
        ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def figure_weight_vs_contribution(W, own, summary, sample_q, primary: int, n: int, fig_dir: Path) -> str:
    """F6: per model family (rows) and modality (first three columns), the per-row learned weight w_m against the
    model's own normalized contribution C_m under the proposed intervention, with the line w = C; last column: mean
    w_m (the model's weights) and mean C_m under each intervention, with 95% bootstrap CIs."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    fig, axes = plt.subplots(2, 4, figsize=(16, 7.8), facecolor=SURFACE, gridspec_kw={"width_ratios": [1, 1, 1, 1.25]})
    offsets = dict(zip(SHOWN, np.linspace(-0.26, 0.26, len(SHOWN))))
    for r, f in enumerate(FAMILIES):
        w, c_norm = W[f][primary], own[f][primary][2]
        for j, m in enumerate(MODALITIES):
            ax = axes[r, j]
            _axes(ax, "both")
            ax.plot([0, 1], [0, 1], color=AXIS, linewidth=1.2, linestyle=(0, (4, 3)), zorder=1)
            ax.scatter(w[:, j], c_norm["proposed"][m], s=9, color=COLORS["proposed"], alpha=0.55, linewidths=0, zorder=2)
            ax.set_xlim(0, 1)
            ax.set_ylim(-0.02, 1.02)
            ax.set_xticks(np.arange(0, 1.01, 0.25))
            ax.set_yticks(np.arange(0, 1.01, 0.25))
            ax.set_aspect("equal", adjustable="box")
            e = sample_q[f]["proposed"][m]["spearman"]
            ax.set_title(f"ρ {e['estimate']:+.2f} [{e['ci'][0]:+.2f}, {e['ci'][1]:+.2f}]", color=INK_2, fontsize=8, loc="right")
            ax.annotate("w = C", (0.86, 0.80), color=MUTED, fontsize=7, rotation=45, ha="center", va="center")
            ax.set_title(f"{FAMILY[f]} · {NAME[m]}", color=INK, fontsize=9.5, loc="left")
            ax.set_xlabel(f"learned weight w_{m[0].upper()}", color=INK_2, fontsize=8)
            if j == 0:
                ax.set_ylabel("own C_m, proposed intervention", color=INK_2, fontsize=8)
        bx = axes[r, 3]
        _axes(bx, "x")
        bx.axvline(1 / 3, color=AXIS, linewidth=1.2, linestyle=(0, (4, 3)), zorder=1)
        for y, m in enumerate(MODALITIES):
            j = MODALITIES.index(m)
            mw = float(w[:, j].mean())
            bx.plot(mw, y, marker="|", markersize=26, markeredgewidth=2.6, color=MODEL_COLOR[f], linestyle="", zorder=4)
            for cnd in SHOWN:
                e = summary[f][cnd][m]["normalized"]
                yy = y + offsets[cnd]
                bx.hlines(yy, *e["ci"], color=COLORS[cnd], linewidth=1.8, zorder=2)
                style = dict(marker="D", markersize=6, markerfacecolor=SURFACE, markeredgecolor=COLORS[cnd], markeredgewidth=1.8) \
                    if cnd == "random" else dict(marker="o", markersize=7, markerfacecolor=COLORS[cnd], markeredgecolor=SURFACE,
                                                  markeredgewidth=1.2)
                bx.plot(e["estimate"], yy, linestyle="", zorder=3, **style)
        bx.set_yticks(range(len(MODALITIES)), [NAME[m] for m in MODALITIES])
        bx.tick_params(axis="y", colors=INK_2, labelsize=8.5)
        bx.set_ylim(len(MODALITIES) - 0.5, -0.6)
        bx.set_xlim(0, 0.8)
        bx.set_xlabel("mean over test rows", color=INK_2, fontsize=8)
        bx.set_title(f"{FAMILY[f]}: mean w_m vs mean own C_m", color=INK, fontsize=9.5, loc="left")
    handles = [Line2D([], [], marker="o", markersize=5, color=COLORS["proposed"], alpha=0.7, linestyle="",
                      label="one test row (proposed)")]
    handles += [Line2D([], [], marker="|", markersize=12, markeredgewidth=2.4, color=MODEL_COLOR[f], linestyle="",
                       label=f"mean learned weight, {FAMILY[f].lower()}") for f in FAMILIES]
    for cnd in SHOWN:
        style = dict(marker="D", markersize=6, markerfacecolor=SURFACE, markeredgecolor=COLORS[cnd], markeredgewidth=1.8) \
            if cnd == "random" else dict(marker="o", markersize=7, markerfacecolor=COLORS[cnd], markeredgecolor=SURFACE, markeredgewidth=1.2)
        handles.append(Line2D([], [], color=COLORS[cnd], linewidth=1.8, label=f"mean C_m, {LABEL[cnd].lower()}", **style))
    fig.suptitle(f"Learned modality weight versus counterfactual contribution ({n} test rows, primary models)", x=0.01, y=0.988,
                 ha="left", color=INK, fontsize=12)
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.005, 0.955), ncol=4, frameon=False, fontsize=8, labelcolor=INK_2)
    fig.text(0.01, 0.012, "C_m = |CMC_m| / Σ_k |CMC_k| of the same model (own CMC); w_m = the model's gate (P21) or attention (P22) "
             "weight on the original row. Both sum to 1 per row. Dashed: w = C (scatter) and equal share 1/3 (right).\n"
             "ρ = Spearman correlation of w_m and C_m across the test rows (proposed). Whiskers: 95% bootstrap CI (1,000 resamples). "
             "Noise = medium severity.\nAn agreement diagnostic: learned weights are not counterfactual contribution estimates, and "
             "neither is a causal effect.", color=MUTED, fontsize=7.5, linespacing=1.5)
    fig.tight_layout(rect=(0, 0.085, 1, 0.905))
    path = fig_dir / "weight_vs_contribution.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return path.relative_to(PROJECT_ROOT).as_posix()


def figure_wcg(W, own, q, primary: int, n: int, fig_dir: Path) -> str:
    """F7: per model family, the per-row WCG of the primary model under each intervention (dots), its median and IQR
    (box), the mean with its 95% bootstrap CI, and the means of the uniform-weight and unpaired references."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    jitter = np.random.default_rng(derive_seed(0, PROMPT, "figure-jitter"))
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.2), facecolor=SURFACE, sharex=True, sharey=True)
    xmax = 2 / 3
    for ax, f in zip(axes, FAMILIES):
        _axes(ax, "x")
        for y, cnd in enumerate(SHOWN):
            v = per_row(W[f][primary], columns(own[f][primary][2][cnd]), vectors(own[f][primary][1][cnd]))["wcg"]
            v = v[np.isfinite(v)]
            ax.scatter(v, y + jitter.uniform(-0.28, 0.28, len(v)), s=5, color=COLORS[cnd], alpha=0.35, linewidths=0, zorder=2)
            q1, med, q3 = np.percentile(v, [25, 50, 75])
            ax.add_patch(plt.Rectangle((q1, y - 0.32), q3 - q1, 0.64, fill=False, edgecolor=INK_2, linewidth=1.0, zorder=3))
            ax.vlines(med, y - 0.32, y + 0.32, color=INK_2, linewidth=1.6, zorder=3)
            e = q[f][cnd][primary]
            ax.hlines(y, *e["wcg"]["ci"], color=INK, linewidth=2.2, zorder=4)
            ax.plot(e["wcg"]["estimate"], y, marker="D", markersize=7, markerfacecolor=COLORS[cnd], markeredgecolor=INK,
                    markeredgewidth=1.0, linestyle="", zorder=6)
            ax.plot(e["uniform_wcg"]["estimate"], y - 0.43, marker="v", markersize=7, color=INK_2, linestyle="", zorder=5)
            ax.plot(e["unpaired"]["wcg"]["estimate"], y + 0.43, marker="^", markersize=7, markerfacecolor=SURFACE,
                    markeredgecolor=INK_2, markeredgewidth=1.4, linestyle="", zorder=5)
            ax.annotate(f"{e['wcg']['estimate']:.3f}", (xmax + 0.1, y), ha="right", va="center", color=INK_2, fontsize=7.5)
        ax.annotate("mean", (xmax + 0.1, -0.62), ha="right", va="center", color=MUTED, fontsize=7)
        ax.set_yticks(range(len(SHOWN)), [LABEL[c] if c != "random" else "Random training\n(reference)" for c in SHOWN])
        ax.tick_params(axis="y", colors=INK_2, labelsize=8.5)
        ax.set_ylim(len(SHOWN) - 0.4, -0.75)
        ax.set_xlim(0, xmax + 0.1)
        ax.set_xticks(np.arange(0, 0.61, 0.1))
        ax.set_title(f"{FAMILY[f]} model (own CMC)", color=INK, fontsize=10, loc="left")
        ax.set_xlabel("WCG = (1/3) Σ_m |w_m − C_m| on one test row   (0 = identical profiles, 2/3 = maximum)", color=INK_2, fontsize=8)
    handles = [Line2D([], [], marker="D", markersize=7, markerfacecolor=MUTED, markeredgecolor=INK, linestyle="", label="mean WCG"),
               Line2D([], [], color=INK, linewidth=2.2, label="95% bootstrap CI of the mean"),
               plt.Rectangle((0, 0), 1, 1, fill=False, edgecolor=INK_2, label="median and interquartile range"),
               Line2D([], [], marker="o", markersize=4, color=MUTED, alpha=0.6, linestyle="", label="one test row"),
               Line2D([], [], marker="v", markersize=7, color=INK_2, linestyle="", label="mean WCG of equal weights (1/3 each), above the box"),
               Line2D([], [], marker="^", markersize=7, markerfacecolor=SURFACE, markeredgecolor=INK_2, markeredgewidth=1.4,
                      linestyle="", label="mean WCG with rows paired at random, below the box")]
    fig.suptitle(f"Weight–Contribution Gap per test row ({n} test rows, primary models)", x=0.01, y=0.985, ha="left",
                 color=INK, fontsize=12)
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.005, 0.935), ncol=3, frameon=False, fontsize=8.5, labelcolor=INK_2)
    fig.text(0.01, 0.012, "w_m = learned weight on the original row; C_m = |CMC_m| / Σ_k |CMC_k| of the same model. Noise = medium "
             "severity. Mean printed at the right of each panel. CI: 1,000 bootstrap resamples of test rows.\n"
             "A low WCG is an agreement diagnostic, not evidence of causal faithfulness.", color=MUTED, fontsize=7.5, linespacing=1.5)
    fig.tight_layout(rect=(0, 0.07, 1, 0.885))
    path = fig_dir / "wcg_distribution.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return path.relative_to(PROJECT_ROOT).as_posix()


def _f(e: dict[str, Any], d: int = 3, sign: bool = False) -> str:
    fm = f"+.{d}f" if sign else f".{d}f"
    return f"{e['estimate']:{fm}} [{e['ci'][0]:{fm}}, {e['ci'][1]:{fm}}]"


def _d(e: dict[str, Any], d: int = 3) -> str:
    return f"{e['difference']:+.{d}f} [{e['ci'][0]:+.{d}f}, {e['ci'][1]:+.{d}f}] {e['result']}"


def _ms(s: dict[str, Any], signed: bool) -> str:
    return f"{s['mean']:+.3f} ± {s['std']:.3f}" if signed else f"{s['mean']:.3f} ± {s['std']:.3f}"


def _cname(c: str) -> str:
    return LABEL[c] if c != "random" else "*Random training (reference)*"


def s3_block(res: dict[str, Any], key: str, conditions) -> list[str]:
    L = ["| Model | Intervention | Spearman ↑ | Kendall ↑ | Ranking agreement ↑ | WCG ↓ |", "|---|---|---|---|---|---|"]
    for f in FAMILIES:
        for c in conditions:
            q = res[key][f][c]
            L.append(f"| {FAMILY[f]} | {_cname(c)} | {_f(q['spearman'], 3, True)} | {_f(q['kendall'], 3, True)} | "
                     f"{_f(q['agreement'])} | {_f(q['wcg'])} |")
    return L


def seeds_block(res: dict[str, Any], key: str, conditions) -> list[str]:
    L = ["| Model | Intervention | Spearman | Kendall | Ranking agreement | WCG |", "|---|---|---|---|---|---|"]
    for f in FAMILIES:
        for c in conditions:
            s = res[f"{key}_seeds"][f][c]
            L.append(f"| {FAMILY[f]} | {_cname(c)} | {_ms(s['spearman'], True)} | {_ms(s['kendall'], True)} | "
                     f"{_ms(s['agreement'], False)} | {_ms(s['wcg'], False)} |")
    return L


def reference_block(res: dict[str, Any], key: str, conditions) -> list[str]:
    L = ["| Model | Intervention | WCG | Equal weights | WCG − equal | Unpaired | WCG − unpaired | PA | Unpaired PA | PA − unpaired |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for f in FAMILIES:
        for c in conditions:
            q = res[key][f][c]
            L.append(f"| {FAMILY[f]} | {_cname(c)} | {q['wcg']['estimate']:.3f} | {q['uniform_wcg']['estimate']:.3f} | "
                     f"{_d(q['wcg_minus_uniform'])} | {q['unpaired']['wcg']['estimate']:.3f} | {_d(q['minus_unpaired']['wcg'])} | "
                     f"{q['agreement']['estimate']:.3f} | {q['unpaired']['agreement']['estimate']:.3f} | "
                     f"{_d(q['minus_unpaired']['agreement'])} |")
    return L


def write_report(path: Path, res: dict[str, Any]) -> None:
    d, ck, seeds = res["definition"], res["checks"], res["seeds"]
    L = [f"# {PROMPT} — {TITLE}: report", "",
         f"Definitions pre-registered in `{res['spec']}`. {res['test_rows']} test rows; gating (P21) and attention (P22) models, "
         f"5 seed models each (checksums asserted), primary seed {res['primary_seed']}. {res['bootstrap_resamples']} paired "
         f"bootstrap resamples ({res['bootstrap_seed']}), shared by every quantity. Run `{res['run_dir']}`, commit "
         f"`{(res['git_commit'] or '')[:12]}`.", "",
         f"- **Which CMC:** {res['decision_which_cmc']}.",
         f"- **Weights:** {d['weights']}.", f"- **Contribution:** {d['contribution']}.",
         f"- **Normalization:** {d['normalization']}.", f"- **WCG:** {d['wcg']}.", f"- **Ranking:** {d['ranking']}.",
         f"- **Wording:** {d['wording']}.", "",
         "## Supplementary S3 — learned weights vs own-model CMC (primary model, mean over rows [95% CI])", ""]
    L += s3_block(res, "own_cmc", SHOWN)
    L += ["", "Chance levels: Spearman 0, Kendall 0, ranking agreement 0.5. WCG ranges from 0 (identical profiles) to 2/3.", "",
          "### 5 seed models (mean ± std of the per-model means, ddof = 1; seed k's weights vs seed k's own CMC)", ""]
    L += seeds_block(res, "own_cmc", SHOWN)
    L += ["", "## References (own CMC, primary model; differences paired, [95% CI])", "",
          "Equal weights = WCG of (1/3, 1/3, 1/3) against the same C. Unpaired = the statistic between the weights of row i and "
          "the contribution of row j over all row pairs (both marginals kept, per-sample pairing removed).", ""]
    L += reference_block(res, "own_cmc", SHOWN)
    L += ["", "Spearman and Kendall against their unpaired references:", "",
          "| Model | Intervention | ρ − unpaired ρ | τ_b − unpaired τ_b |", "|---|---|---|---|"]
    for f in FAMILIES:
        for c in SHOWN:
            q = res["own_cmc"][f][c]
            L.append(f"| {FAMILY[f]} | {_cname(c)} | {_d(q['minus_unpaired']['spearman'])} | {_d(q['minus_unpaired']['kendall'])} |")
    L += ["", "## Proposed − other interventions (own CMC, primary model; paired; descriptive)", "",
          "Closer agreement with a model's learned weights is not evidence that an intervention gives a more valid attribution "
          "(WCG_SPEC §6). For WCG, \"lower\" means closer.", "",
          "| Model | Statistic | − zero | − mean | − noise (medium) | − random |", "|---|---|---|---|---|---|"]
    for f in FAMILIES:
        for k in ALL_STATS:
            L.append(f"| {FAMILY[f]} | {STAT_LABEL[k]} | " + " | ".join(_d(res["proposed_minus"][f][k][v]) for v in VERSUS) + " |")
    L += ["", "## All noise severities (own CMC, primary model)", ""]
    L += s3_block(res, "own_cmc", ("noise_mild", "noise_medium", "noise_severe"))
    L += ["", "## Excluded rows (own CMC, primary model)", "",
          "| Model | Intervention | WCG (C undefined) | Ranking statistics (ranking undefined) |", "|---|---|---:|---:|"]
    for f in FAMILIES:
        for c in CONDITIONS:
            ex = res["own_cmc"][f][c]["excluded_rows"]
            L.append(f"| {FAMILY[f]} | {LABEL[c]} | {ex['wcg']} | {ex['ranking']} |")
    for f in FAMILIES:
        s = res["own_cmc_summary"][f]
        L += ["", f"## Own-model CMC — {FAMILY[f].lower()} model (primary [95% CI])", "",
              "| Intervention | Text CMC | Audio CMC | Visual CMC | Text C | Audio C | Visual C |", "|---|---|---|---|---|---|---|"]
        for c in CONDITIONS:
            L.append(f"| {LABEL[c]} | " + " | ".join(_f(s[c][m]["cmc"], 3, True) for m in MODALITIES) + " | "
                     + " | ".join(_f(s[c][m]["normalized"]) for m in MODALITIES) + " |")
        L += ["", "5 seed models (mean ± std of the per-model means):", "",
              "| Intervention | Text CMC | Audio CMC | Visual CMC | Text C | Audio C | Visual C |", "|---|---|---|---|---|---|---|"]
        for c in CONDITIONS:
            L.append(f"| {LABEL[c]} | " + " | ".join(f"{s[c][m]['cmc']['seeds_mean']:+.3f} ± {s[c][m]['cmc']['seeds_std']:.3f}"
                                                   for m in MODALITIES) + " | "
                     + " | ".join(f"{s[c][m]['normalized']['seeds_mean']:.3f} ± {s[c][m]['normalized']['seeds_std']:.3f}"
                                  for m in MODALITIES) + " |")
    L += ["", "## Sample-level correlation per modality: w_m vs own C_m across test rows (primary [95% CI])", "",
          "| Model | Intervention | Text ρ | Audio ρ | Visual ρ | Text τ_b | Audio τ_b | Visual τ_b |", "|---|---|---|---|---|---|---|---|"]
    for f in FAMILIES:
        for c in SHOWN:
            q = res["sample_correlations"][f][c]
            L.append(f"| {FAMILY[f]} | {_cname(c)} | " + " | ".join(_f(q[m]["spearman"], 3, True) for m in MODALITIES) + " | "
                     + " | ".join(_f(q[m]["kendall"], 3, True) for m in MODALITIES) + " |")
    L += ["", "5 seed models (Spearman ρ, mean ± std):", "", "| Model | Intervention | Text ρ | Audio ρ | Visual ρ |", "|---|---|---|---|---|"]
    for f in FAMILIES:
        for c in SHOWN:
            q = res["sample_correlations"][f][c]
            L.append(f"| {FAMILY[f]} | {_cname(c)} | " + " | ".join(
                f"{q[m]['spearman']['seeds_mean']:+.3f} ± {q[m]['spearman']['seeds_std']:.3f}" for m in MODALITIES) + " |")
    sr = res["set_rankings"]
    L += ["", "## Set-level modality ranking (by mean w_m and by mean C_m)", "",
          "| Source | " + " | ".join(f"seed {s}" for s in seeds) + " |", "|---|" + "---|" * len(seeds)]
    for f in FAMILIES:
        L.append(f"| {FAMILY[f]} weights | " + " | ".join(sr[f]["weights"][str(s)] for s in seeds) + " |")
        for c in SHOWN:
            L.append(f"| {FAMILY[f]} own C, {LABEL[c].lower()} | " + " | ".join(sr[f]["own_cmc"][c][str(s)] for s in seeds) + " |")
    for c in SHOWN:
        L.append(f"| Frozen baseline C, {LABEL[c].lower()} | " + " | ".join(sr["frozen_baseline_cmc"][c][str(s)] for s in seeds) + " |")
    L += ["", "## Secondary — learned weights vs the frozen baseline's CMC (P19)", "",
          "Seed k's weights against frozen seed k's CMC (pairing by seed number only; different models).", "",
          "**Primary pair (seed 0 vs seed 0), mean [95% CI]**", ""]
    L += s3_block(res, "frozen_baseline_cmc", SHOWN)
    L += ["", "**5 same-seed pairs (mean ± std)**", ""]
    L += seeds_block(res, "frozen_baseline_cmc", SHOWN)
    L += ["", "**References (primary pair)**", ""]
    L += reference_block(res, "frozen_baseline_cmc", SHOWN)
    L += ["", "## Own CMC ranking vs the frozen baseline's CMC ranking (per-row PA, seed 0 vs seed 0 [95% CI])", "",
          "| Intervention | Gating | Attention |", "|---|---|---|"]
    for c in CONDITIONS:
        L.append(f"| {LABEL[c]} | " + " | ".join(_f(res["own_vs_frozen_ranking_agreement"][f][c]) for f in FAMILIES) + " |")
    L += ["", "## Checks (all asserted by the run)", "",
          f"- The 5 frozen baseline models on P23's intervened inputs reproduce P19's stored predictions: max |Δ| "
          f"{ck['frozen_on_p23_inputs_vs_p19_max_abs']:.1e} (≤ {ck['tolerance']:g}).",
          "- The loaders' test predictions and weights equal P21's / P22's `weights.csv` (checksums asserted): " +
          "; ".join(f"{f} prediction {v['prediction_max_abs']:.1e}, weights {v['weights_max_abs']:.1e}, |Σw − 1| "
                    f"{v['weight_sum_max_abs_dev']:.1e}" for f, v in ck["weights_vs_saved"].items()) + ".",
          f"- Stored (7 decimals) vs in-memory predictions: max |Δ| {ck['stored_vs_in_memory_predictions_max_abs']:.1e}. Every "
          "number is computed from the stored file through `analysis.cmc.per_sample`.",
          "- P11 training means and P14 candidates match their checksums; every candidate is a usable training row; every "
          "intervened input leaves the non-target modalities unchanged.", "",
          "WCG is an agreement diagnostic. A low WCG is not evidence of causal faithfulness, and learned weights are not ground "
          "truth for modality contribution (SR4).", "",
          "## Files", "",
          f"- `predictions.csv`: {res['predictions']['rows']} rows, sha256 `{res['predictions']['sha256'][:12]}…` "
          f"({res['predictions']['note']})",
          "- `wcg.json`: every estimate with its CI, references, differences, descriptive analyses and checks",
          "- `wcg_table.csv`: long format (comparison × model × condition × statistic; primary estimate, CI, rows, 5-seed mean "
          "and std)",
          *[f"- `{p}`" for p in res["figures"]]]
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
