"""P20: stability of modality attribution across random seeds and intervention choices, as pre-registered in
analysis/STABILITY_SPEC.md, with Gate G4 judged by analysis/GATE_CRITERIA.md.

- Random seeds = the 5 frozen baseline seed models. Per test row, the attribution vector of an intervention under one
  model is (|CMC_T|, |CMC_A|, |CMC_V|), recomputed from P19's stored predictions (analysis.cmc.per_sample); its
  ordering is the modality ranking. Seed stability = per-row agreement (Spearman, Kendall tau-b, pairwise ranking
  agreement) between every pair of models, averaged over the 10 pairs and the 457 test rows.
- Intervention variants = the intervention choices (zero, mean, noise mild/medium/severe, proposed, random reference):
  per-row agreement between two interventions under the same model, set-level rankings by mean C_m, and sample-level
  reproducibility of CMC_m across models. All descriptive; G4 uses the seed stability of pairwise ranking agreement.
- Uncertainty: 1,000 paired resamples of the test rows, RNG derive_seed(0, "bootstrap", "P20"), shared by everything.
  CMC is a counterfactual contribution estimate, not a causal effect (SR4).

    .venv/Scripts/python -m experiments.p20_attribution_stability
"""
from __future__ import annotations

import argparse
import json
import sys
from itertools import combinations
from typing import Any

import numpy as np
import pandas as pd

from analysis.cmc import CONDITIONS, MODALITIES, PREDICTIONS, estimate, per_sample
from analysis.semantic import ci
from analysis.stability import (CHANCE, PAIR_NAMES, STATS, agreement, defined, difference, g4, population_reference,
                                sample_correlations, seed_stability, set_ranking, vectors, weights)
from common import ch_sims
from common import features as F
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed, numpy_rng
from models.frozen import load_record

PROMPT, SLUG, TITLE = "P20", "attribution_stability", "Measure attribution stability"
RESULTS = PROJECT_ROOT / "results"
TABLE = ("zero", "mean", "noise_medium", "proposed")              # Table 8 rows; random follows as reference
SHOWN = TABLE + ("random",)
GATE_VERSUS = ("zero", "mean", "noise_medium")                    # G4 comparisons
VERSUS = GATE_VERSUS + ("random",)                                # proposed - X, the last one descriptive
CROSS = list(combinations(SHOWN, 2)) + [("noise_mild", "noise_medium"), ("noise_medium", "noise_severe"),
                                        ("noise_mild", "noise_severe")]
LABEL = {"zero": "Zero", "mean": "Mean", "noise_mild": "Noise (mild)", "noise_medium": "Noise (medium)",
         "noise_severe": "Noise (severe)", "proposed": "Proposed", "random": "Random training (reference)"}
SHORT_LABEL = {**LABEL, "random": "Random (ref.)"}
STAT_LABEL = {"spearman": "Spearman ρ", "kendall": "Kendall τ_b", "agreement": "Ranking agreement (PA)"}
NAME = {"text": "Text", "audio": "Audio", "visual": "Visual"}
COLORS = {"zero": "#2a78d6", "mean": "#eb6834", "noise_medium": "#1baf7a", "proposed": "#eda100", "random": "#e87ba4"}  # P16 slots
INK, INK_2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
BLUES = ["#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#5598e7", "#3987e5", "#2a78d6", "#256abf",
         "#1c5cab", "#184f95", "#104281", "#0d366b"]
TOL = 1e-12


def strip(q: Any) -> Any:
    """Drop bootstrap draws (and per-row arrays) for JSON output."""
    if isinstance(q, dict):
        return {k: strip(v) for k, v in q.items() if not k.endswith("draws")}
    if isinstance(q, list):
        return [strip(v) for v in q]
    return q


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: {TITLE}"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "stability", config) as run:
        log = run.logger
        results_dir = output_dir("results", PROMPT, SLUG)
        record = load_record()  # asserts every frozen checksum
        primary, seeds = int(record["primary_seed"]), [int(s) for s in record["seeds"]]
        p19 = json.loads((RESULTS / "p19_compute_cmc/cmc.json").read_text(encoding="utf-8"))
        pred_sha = ch_sims.sha256_file(PREDICTIONS)
        assert pred_sha == p19["predictions"]["sha256"], "predictions.csv differs from P19"
        assert p19["seeds"] == seeds and p19["primary_seed"] == primary

        manifest = F.load_manifest()
        y = pd.Series(F.load_labels(manifest)["M"].to_numpy(dtype=np.float64), index=manifest["id"])
        pred = pd.read_csv(PREDICTIONS, dtype={"id": str})
        per_seed = {s: per_sample(pred, y, s) for s in seeds}
        ids = per_seed[primary][0]
        assert all((per_seed[s][0] == ids).all() for s in seeds)
        n = len(ids)
        assert n == p19["test_rows"] == 457

        # consistency with P19: the primary model's mean CMC and mean C reproduce cmc.json
        check_p19 = 0.0
        for c in CONDITIONS:
            for m in MODALITIES:
                check_p19 = max(check_p19, abs(float(np.mean(per_seed[primary][1][c][m])) - p19["primary"][c][m]["cmc"]["estimate"]),
                                abs(float(np.nanmean(per_seed[primary][2][c][m])) - p19["primary"][c][m]["normalized"]["estimate"]))
        assert check_p19 <= TOL, f"recomputed CMC differs from P19 by {check_p19}"

        vecs = {c: {s: vectors(per_seed[s][1][c]) for s in seeds} for c in CONDITIONS}
        undefined = {c: {s: int((~defined(vecs[c][s])).sum()) for s in seeds} for c in CONDITIONS}
        resamples = int(config["statistics"]["bootstrap_resamples"])
        boot = numpy_rng(derive_seed(0, "bootstrap", PROMPT)).integers(0, n, size=(resamples, n))
        w = weights(boot, n)
        log.info("%s: %d test rows, %d frozen models (primary %d), %d resamples; undefined rankings %s",
                 PROMPT, n, len(seeds), primary, resamples, {c: sum(v.values()) for c, v in undefined.items()})

        # 1. seed stability (Table 8, H3, G4)
        seed_q: dict[str, Any] = {}
        for c in CONDITIONS:
            st = seed_stability([vecs[c][s] for s in seeds])
            pairs = [f"{seeds[i]}-{seeds[j]}" for i, j in st["pairs"]]
            q: dict[str, Any] = {"excluded_rows": int(np.isnan(st["per_row"]["agreement"]).sum()),
                                 "evaluated_cases": int(np.isfinite(st["per_pair"]["agreement"]).sum())}
            for s_ in STATS:
                e = estimate(st["per_row"][s_], boot)
                pair_means = [float(np.nanmean(st["per_pair"][s_][:, p])) for p in range(len(pairs))]
                q[s_] = {**e, "per_seed_pair": dict(zip(pairs, pair_means)), "seed_pairs_min": min(pair_means),
                         "seed_pairs_max": max(pair_means), "seed_pairs_std": float(np.std(pair_means, ddof=1))}
            q["modality_pairs"] = {k: estimate(v, boot) for k, v in st["modality_pairs"].items()}
            ref = population_reference([vecs[c][s] for s in seeds], w)
            q["population_reference"] = {"estimate": population_reference([vecs[c][s] for s in seeds]), "ci": ci(ref), "draws": ref}
            q["agreement_minus_population_reference"] = difference(q["agreement"], q["population_reference"])
            seed_q[c] = q

        diffs = {s_: {v: difference(seed_q["proposed"][s_], seed_q[v][s_]) for v in VERSUS} for s_ in STATS}
        gate = g4({v: diffs["agreement"][v] for v in GATE_VERSUS}, seed_q["proposed"]["agreement"]["ci"])
        gate_desc = {s_: g4({v: diffs[s_][v] for v in GATE_VERSUS}, seed_q["proposed"][s_]["ci"], CHANCE[s_])
                     for s_ in ("spearman", "kendall")}

        # 2. cross-intervention agreement (same model, two interventions)
        cross_q = []
        for a, b in CROSS:
            per_model = {s: agreement(vecs[a][s], vecs[b][s]) for s in seeds}
            e = {"a": a, "b": b, "rows": int(np.isfinite(per_model[primary]["agreement"]).sum())}
            for s_ in STATS:
                vals = [float(np.nanmean(per_model[s][s_])) for s in seeds]
                e[s_] = {**estimate(per_model[primary][s_], boot), "seeds_mean": float(np.mean(vals)),
                         "seeds_std": float(np.std(vals, ddof=1)), "per_seed": dict(zip(map(str, seeds), vals))}
            cross_q.append(e)

        # 3. set-level modality ranking by mean C_m
        set_q = {}
        for c in CONDITIONS:
            by_model = {s: set_ranking(per_seed[s][2][c]) for s in seeds}
            draws = set_ranking(per_seed[primary][2][c], w)
            set_q[c] = {"primary": by_model[primary], "per_model": {str(s): r for s, r in by_model.items()},
                        "models_equal_to_primary": int(sum(r == by_model[primary] for r in by_model.values())),
                        "bootstrap_share_equal_to_primary": float(np.mean([r == by_model[primary] for r in draws])),
                        "bootstrap_rankings": {r: int(k) for r, k in zip(*np.unique(draws, return_counts=True))}}

        # 4. sample-level reproducibility of CMC_m across models
        sample_q = {c: {} for c in CONDITIONS}
        pairs = list(combinations(seeds, 2))
        for c in CONDITIONS:
            for m in MODALITIES:
                rs = [sample_correlations(per_seed[s][1][c][m], per_seed[t][1][c][m], boot) for s, t in pairs]
                sample_q[c][m] = {}
                for s_ in ("spearman", "kendall"):
                    vals = [r[s_] for r in rs]
                    sample_q[c][m][s_] = {"estimate": float(np.mean(vals)),
                                          "ci": ci(np.mean([r[f"{s_}_draws"] for r in rs], axis=0)),
                                          "seed_pairs_min": float(np.min(vals)), "seed_pairs_max": float(np.max(vals))}
            log.info("sample-level %s done", c)

        for c in CONDITIONS:
            q = seed_q[c]
            log.info("%-13s PA %.3f [%.3f, %.3f] | tau %.3f [%.3f, %.3f] | rho %.3f [%.3f, %.3f] | pop.ref %.3f | "
                     "pairs %.3f-%.3f | excluded %d | set %s (%d/5, boot %.3f)",
                     c, q["agreement"]["estimate"], *q["agreement"]["ci"], q["kendall"]["estimate"], *q["kendall"]["ci"],
                     q["spearman"]["estimate"], *q["spearman"]["ci"], q["population_reference"]["estimate"],
                     q["agreement"]["seed_pairs_min"], q["agreement"]["seed_pairs_max"], q["excluded_rows"],
                     set_q[c]["primary"], set_q[c]["models_equal_to_primary"], set_q[c]["bootstrap_share_equal_to_primary"])
            run.log_metrics(condition=c, agreement=q["agreement"]["estimate"], kendall=q["kendall"]["estimate"],
                            spearman=q["spearman"]["estimate"])
        for s_ in STATS:
            for v in VERSUS:
                d = diffs[s_][v]
                log.info("proposed - %-12s %-9s %+.4f [%+.4f, %+.4f] %s", v, s_, d["difference"], *d["ci"], d["result"])
        log.info("G4 (pairwise ranking agreement): %s; descriptive with Spearman %s, Kendall %s", gate,
                 gate_desc["spearman"], gate_desc["kendall"])

        fig_dir = output_dir("figures", PROMPT, SLUG)
        figs = [figure(seed_q, cross_q, n, fig_dir)]
        res = {"prompt": PROMPT, "title": TITLE, "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
               "git_commit": run.meta["environment"]["git"]["commit"], "spec": "analysis/STABILITY_SPEC.md",
               "gate_criteria": "analysis/GATE_CRITERIA.md#g4-p20-is-attribution-stable-pre-registered-in-p20",
               "definition": {"attribution": "a_{I,s}(x) = (|CMC_T|, |CMC_A|, |CMC_V|) per test row, intervention and frozen model; "
                                             "its ordering is the modality ranking (same as C_m)",
                              "agreement": "pairwise ranking agreement, Kendall tau-b and Spearman rho over the three modalities",
                              "seed_stability": "per row, mean agreement over the 10 pairs of the 5 frozen seed models; mean over rows",
                              "random_seeds": "the 5 frozen baseline seed models (seeds 0-4); inputs are model-independent",
                              "wording": "counterfactual contribution estimates, not causal effects (SR4)"},
               "primary_seed": primary, "seeds": seeds, "test_rows": n, "bootstrap_resamples": resamples,
               "bootstrap_seed": f"derive_seed(0, 'bootstrap', '{PROMPT}')",
               "predictions": {"path": "results/p19_compute_cmc/predictions.csv", "sha256": pred_sha},
               "checks": {"recomputed_vs_p19_primary_means_max_abs": check_p19, "tolerance": TOL},
               "undefined_rankings": undefined,
               "seed_stability": {c: strip(seed_q[c]) for c in CONDITIONS},
               "proposed_minus": {s_: strip(diffs[s_]) for s_ in STATS},
               "g4": {"statistic": "agreement", "versus": list(GATE_VERSUS), "floor": CHANCE["agreement"],
                      "proposed_ci": seed_q["proposed"]["agreement"]["ci"],
                      "differences": strip({v: diffs["agreement"][v] for v in GATE_VERSUS}), "outcome": gate,
                      "descriptive_same_rule": gate_desc},
               "cross_intervention": strip(cross_q), "set_level_ranking": set_q, "sample_reproducibility": sample_q,
               "figures": figs}
        write_json(results_dir / "stability.json", res)
        rows = [{"condition": c, "statistic": s_, "estimate": seed_q[c][s_]["estimate"], "ci_low": seed_q[c][s_]["ci"][0],
                 "ci_high": seed_q[c][s_]["ci"][1], "rows": seed_q[c][s_]["rows"], "seed_pairs_min": seed_q[c][s_]["seed_pairs_min"],
                 "seed_pairs_max": seed_q[c][s_]["seed_pairs_max"], "seed_pairs_std": seed_q[c][s_]["seed_pairs_std"]}
                for c in CONDITIONS for s_ in STATS]
        pd.DataFrame(rows).to_csv(results_dir / "stability_table.csv", index=False, lineterminator="\n")
        pd.DataFrame([{"a": e["a"], "b": e["b"], "statistic": s_, "estimate": e[s_]["estimate"], "ci_low": e[s_]["ci"][0],
                       "ci_high": e[s_]["ci"][1], "rows": e[s_]["rows"], "seeds_mean": e[s_]["seeds_mean"],
                       "seeds_std": e[s_]["seeds_std"]} for e in cross_q for s_ in STATS]
                     ).to_csv(results_dir / "cross_intervention.csv", index=False, lineterminator="\n")
        pd.DataFrame([{"condition": c, "modality": m, "statistic": s_, "estimate": sample_q[c][m][s_]["estimate"],
                       "ci_low": sample_q[c][m][s_]["ci"][0], "ci_high": sample_q[c][m][s_]["ci"][1],
                       "seed_pairs_min": sample_q[c][m][s_]["seed_pairs_min"], "seed_pairs_max": sample_q[c][m][s_]["seed_pairs_max"]}
                      for c in CONDITIONS for m in MODALITIES for s_ in ("spearman", "kendall")]
                     ).to_csv(results_dir / "sample_reproducibility.csv", index=False, lineterminator="\n")
        write_report(results_dir / "report.md", res)
    return 0


def _axes(ax, grid_axis: str = "x") -> None:
    ax.set_facecolor(SURFACE)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(colors=MUTED, labelsize=8, length=0)
    getattr(ax, f"{grid_axis}axis").grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def figure(seed_q: dict[str, Any], cross_q: list[dict[str, Any]], n: int, fig_dir) -> str:
    """Supporting figure: (a) seed stability of the per-row modality ranking per intervention, three statistics, with
    95% CIs, chance level and (PA) the population-ranking reference; (b) cross-intervention PA, primary model."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import BoundaryNorm, ListedColormap
    from matplotlib.lines import Line2D

    fig = plt.figure(figsize=(15, 5.6), facecolor=SURFACE)
    gs = fig.add_gridspec(1, 4, width_ratios=[1, 1, 1, 1.25], wspace=0.35)
    lim = {"spearman": (-0.05, 1.0), "kendall": (-0.05, 1.0), "agreement": (0.4, 1.0)}
    for k, s_ in enumerate(("spearman", "kendall", "agreement")):
        ax = fig.add_subplot(gs[0, k])
        _axes(ax)
        lo, hi = lim[s_]
        if lo <= CHANCE[s_] <= hi:
            ax.axvline(CHANCE[s_], color=AXIS, linewidth=1.2, linestyle=(0, (4, 3)), zorder=1)
            ax.annotate("chance", (CHANCE[s_], len(SHOWN) - 0.45), xytext=(3, 0), textcoords="offset points",
                        color=MUTED, fontsize=7, va="center")
        for y, c in enumerate(SHOWN):
            e = seed_q[c][s_]
            ax.hlines(y, *e["ci"], color=INK, linewidth=2.0, zorder=3)
            ax.plot(e["estimate"], y, marker="o", markersize=8, markerfacecolor=COLORS[c], markeredgecolor=SURFACE,
                    markeredgewidth=1.5, linestyle="", zorder=4)
            if s_ == "agreement":
                r = seed_q[c]["population_reference"]
                ax.plot(r["estimate"], y, marker="|", markersize=12, markeredgewidth=2.0, color=MUTED, linestyle="", zorder=2)
            ax.annotate(f"{e['estimate']:.3f}", (e["ci"][1], y), xytext=(5, 0), textcoords="offset points", va="center",
                        color=INK_2, fontsize=7.5)
        ax.set_xlim(lo, hi)
        ax.set_ylim(len(SHOWN) - 0.3, -0.7)
        ax.set_yticks(range(len(SHOWN)), [SHORT_LABEL[c] for c in SHOWN] if k == 0 else [])
        ax.tick_params(axis="y", colors=INK_2, labelsize=8.5)
        ax.set_title(STAT_LABEL[s_], color=INK, fontsize=10, loc="left")
        ax.set_xlabel("seed stability (mean over rows and 10 model pairs)", color=INK_2, fontsize=7.5)

    ax = fig.add_subplot(gs[0, 3])
    ax.set_facecolor(SURFACE)
    order = list(SHOWN)
    mat = np.full((len(order), len(order)), np.nan)
    by = {(e["a"], e["b"]): e["agreement"]["estimate"] for e in cross_q}
    for (a, b), v in by.items():
        if a in order and b in order:
            i, j = order.index(a), order.index(b)
            mat[max(i, j), min(i, j)] = v
    vals = mat[np.isfinite(mat)]
    bounds = np.linspace(0.5, 1.0, len(BLUES) + 1)
    cmap, norm = ListedColormap(BLUES), BoundaryNorm(bounds, len(BLUES))
    ax.imshow(np.ma.masked_invalid(mat), cmap=cmap, norm=norm, aspect="equal")
    for i in range(len(order)):
        for j in range(len(order)):
            if np.isfinite(mat[i, j]):
                level = int(np.clip(np.searchsorted(bounds, mat[i, j]) - 1, 0, len(BLUES) - 1))
                ax.text(j, i, f"{mat[i, j]:.3f}", ha="center", va="center", fontsize=8.5,
                        color=SURFACE if level >= 7 else INK)
    for x in np.arange(-0.5, len(order), 1.0):  # 2px surface gaps between cells
        ax.axhline(x, color=SURFACE, linewidth=2)
        ax.axvline(x, color=SURFACE, linewidth=2)
    ax.set_xticks(range(len(order) - 1), [SHORT_LABEL[c] for c in order[:-1]], rotation=30, ha="right")
    ax.set_yticks(range(1, len(order)), [SHORT_LABEL[c] for c in order[1:]])
    ax.set_xlim(-0.5, len(order) - 1.5)
    ax.set_ylim(len(order) - 0.5, 0.5)
    for side in ax.spines.values():
        side.set_visible(False)
    ax.tick_params(colors=INK_2, labelsize=8, length=0)
    ax.set_title("Agreement between interventions", color=INK, fontsize=10, loc="left", pad=26)
    ax.annotate(f"PA, primary model; range {vals.min():.3f}–{vals.max():.3f}\ncolour: ≤ 0.5 (chance) lightest → 1.0 darkest", (0, 1), xycoords="axes fraction",
                xytext=(0, 4), textcoords="offset points", va="bottom", color=MUTED, fontsize=7)

    handles = [Line2D([], [], marker="o", markersize=8, markerfacecolor=MUTED, markeredgecolor=SURFACE, linestyle="", label="estimate"),
               Line2D([], [], color=INK, linewidth=2.0, label="95% bootstrap CI"),
               Line2D([], [], marker="|", markersize=12, markeredgewidth=2.0, color=MUTED, linestyle="",
                      label="population-ranking reference (PA)"),
               Line2D([], [], color=AXIS, linewidth=1.2, linestyle=(0, (4, 3)), label="chance level")]
    fig.suptitle(f"Stability of the per-sample modality ranking across the 5 frozen seed models and across interventions ({n} test rows)",
                 x=0.01, y=0.985, ha="left", color=INK, fontsize=12)
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.005, 0.94), ncol=4, frameon=False, fontsize=8.5, labelcolor=INK_2)
    fig.text(0.01, 0.015, "Modality ranking per test row = ordering of (|CMC_T|, |CMC_A|, |CMC_V|). Left: agreement between two frozen "
             "seed models on the same row and intervention, averaged over the 10 model pairs. Right: agreement between two interventions "
             "on the same row, primary model.\nNoise = medium severity. CI: 1,000 bootstrap resamples of test rows, shared by every "
             "quantity. Counterfactual contribution estimates, not causal effects.", color=MUTED, fontsize=7.5, linespacing=1.5)
    fig.subplots_adjust(left=0.085, right=0.985, top=0.83, bottom=0.2)
    path = fig_dir / "attribution_stability.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return path.relative_to(PROJECT_ROOT).as_posix()


def _fmt(v: dict[str, Any], d: int = 3, sign: bool = False) -> str:
    f = f"+.{d}f" if sign else f".{d}f"
    return f"{v['estimate']:{f}} [{v['ci'][0]:{f}}, {v['ci'][1]:{f}}]"


def _diff(v: dict[str, Any]) -> str:
    return f"{v['difference']:+.3f} [{v['ci'][0]:+.3f}, {v['ci'][1]:+.3f}] {v['result']}"


def table8(seed: dict[str, Any], conditions) -> list[str]:
    L = ["| Intervention | Spearman ↑ | Kendall ↑ | Ranking agreement ↑ |", "|---|---|---|---|"]
    for c in conditions:
        name = LABEL[c] if c != "random" else "*Random training (reference)*"
        L.append(f"| {name} | " + " | ".join(_fmt(seed[c][s_]) for s_ in STATS) + " |")
    return L


def write_report(path, res: dict[str, Any]) -> None:
    s, d, g = res["seed_stability"], res["proposed_minus"], res["g4"]
    L = [f"# {PROMPT} — {TITLE}: report", "",
         f"Definitions pre-registered in `{res['spec']}`; Gate G4 in `analysis/GATE_CRITERIA.md`. {res['test_rows']} test rows; "
         f"CMC recomputed from `{res['predictions']['path']}` (sha256 `{res['predictions']['sha256'][:12]}…`, checked against P19) "
         f"for the 5 frozen seed models {res['seeds']} (primary {res['primary_seed']}). {res['bootstrap_resamples']} paired bootstrap "
         f"resamples ({res['bootstrap_seed']}). Run `{res['run_dir']}`, commit `{(res['git_commit'] or '')[:12]}`.", "",
         f"- **Attribution:** {res['definition']['attribution']}.", f"- **Agreement:** {res['definition']['agreement']}.",
         f"- **Seed stability:** {res['definition']['seed_stability']}.", f"- **Random seeds:** {res['definition']['random_seeds']}.",
         f"- **Wording:** {res['definition']['wording']}.", "",
         "## Table 8 — seed stability of the per-row modality ranking (estimate [95% CI])", ""]
    L += table8(s, SHOWN)
    L += ["", "Chance level for two independent random rankings: Spearman 0, Kendall 0, ranking agreement 0.5.", "",
          "## Gate G4", "",
          f"Primary statistic: ranking agreement. Proposed {_fmt(s['proposed']['agreement'])}; floor 0.5 "
          f"({'met' if g['proposed_ci'][0] > g['floor'] else 'not met'}).", "",
          "| Proposed − | Ranking agreement (G4) | Kendall (descriptive) | Spearman (descriptive) |", "|---|---|---|---|"]
    for v in VERSUS:
        L.append(f"| {LABEL[v]} | {_diff(d['agreement'][v])} | {_diff(d['kendall'][v])} | {_diff(d['spearman'][v])} |")
    L += ["", f"**G4 outcome: {g['outcome']}.** The same rule with Spearman: {g['descriptive_same_rule']['spearman']}; with "
          f"Kendall: {g['descriptive_same_rule']['kendall']} (descriptive, does not change G4). Proposed − random is descriptive.", "",
          "## All conditions, with the spread over the 10 seed-model pairs", "",
          "| Intervention | Ranking agreement | min–max over pairs (std) | Kendall | Spearman | Rows excluded | Population reference (PA) | PA − reference |",
          "|---|---|---|---|---|---:|---|---|"]
    for c in CONDITIONS:
        q = s[c]
        L.append(f"| {LABEL[c]} | {_fmt(q['agreement'])} | {q['agreement']['seed_pairs_min']:.3f}–{q['agreement']['seed_pairs_max']:.3f} "
                 f"({q['agreement']['seed_pairs_std']:.3f}) | {_fmt(q['kendall'])} | {_fmt(q['spearman'])} | {q['excluded_rows']} | "
                 f"{_fmt(q['population_reference'])} | {_diff(q['agreement_minus_population_reference'])} |")
    L += ["", "Rankings undefined (all three |CMC| equal), summed over the 5 models (per model, seeds 0–4): " +
          "; ".join(f"{LABEL[c]} {sum(v.values())} ({', '.join(map(str, v.values()))})"
                    for c, v in res["undefined_rankings"].items() if sum(v.values())) +
          ". A row is excluded from seed stability only when no model pair has two defined rankings.", "",
          "## Agreement per modality pair (share of row × seed-pair cases with the same order)", "",
          "| Intervention | " + " | ".join(PAIR_NAMES) + " |", "|---|---|---|---|"]
    for c in CONDITIONS:
        L.append(f"| {LABEL[c]} | " + " | ".join(_fmt(s[c]["modality_pairs"][p]) for p in PAIR_NAMES) + " |")
    L += ["", "## Cross-intervention agreement (same row and model; primary model [95% CI]; 5-seed mean ± std)", "",
          "| Interventions | Ranking agreement | Kendall | Spearman | 5-seed PA | Rows |", "|---|---|---|---|---|---:|"]
    for e in res["cross_intervention"]:
        L.append(f"| {LABEL[e['a']]} – {LABEL[e['b']]} | {_fmt(e['agreement'])} | {_fmt(e['kendall'])} | {_fmt(e['spearman'])} | "
                 f"{e['agreement']['seeds_mean']:.3f} ± {e['agreement']['seeds_std']:.3f} | {e['rows']} |")
    L += ["", "Agreement between two interventions is not by itself evidence for either one's validity (RQ4, P25).", "",
          "## Set-level modality ranking (by mean C_m)", "",
          "| Intervention | Primary model | Models with the same ranking | Bootstrap share reproducing it | Rankings per model (seeds 0–4) |",
          "|---|---|---:|---:|---|"]
    for c in CONDITIONS:
        q = res["set_level_ranking"][c]
        L.append(f"| {LABEL[c]} | {q['primary']} | {q['models_equal_to_primary']} / 5 | {q['bootstrap_share_equal_to_primary']:.3f} | "
                 + "; ".join(q["per_model"].values()) + " |")
    L += ["", "## Sample-level reproducibility of CMC_m across the frozen models (mean over 10 pairs [95% CI])", "",
          "| Intervention | Text ρ | Audio ρ | Visual ρ | Text τ_b | Audio τ_b | Visual τ_b |", "|---|---|---|---|---|---|---|"]
    for c in CONDITIONS:
        sq = res["sample_reproducibility"][c]
        L.append(f"| {LABEL[c]} | " + " | ".join(_fmt(sq[m]["spearman"]) for m in MODALITIES) + " | " +
                 " | ".join(_fmt(sq[m]["kendall"]) for m in MODALITIES) + " |")
    L += ["", "## Checks", "",
          f"- Recomputed primary-model mean CMC and mean C vs P19 `cmc.json`: max |difference| "
          f"{res['checks']['recomputed_vs_p19_primary_means_max_abs']:.1e} (asserted ≤ {res['checks']['tolerance']:.0e}).",
          f"- `predictions.csv` SHA-256 equals P19's record; frozen checksums asserted (`load_record`).", "",
          "CIs reflect resampling test rows with the 5 frozen models held fixed; they do not cover the uncertainty of having only "
          "5 seed models (see the spread over seed pairs).", "", "Figures: " + ", ".join(f"`{f}`" for f in res["figures"])]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
