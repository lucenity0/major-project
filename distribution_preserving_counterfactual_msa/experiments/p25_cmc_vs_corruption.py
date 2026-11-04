"""P25: CMC against controlled-corruption sensitivity (behavioral validation), with Gate G5 judged by the criterion
pre-registered in P24 (analysis/GATE_CRITERIA.md, section "G5 (P25)").

- CMC_m(x; I) per test row for every intervention I, recomputed from P19's predictions (analysis.cmc.per_sample);
  CS_m(x; s) = L(y, yhat_corr,m) - L(y, yhat) per test row for every severity s, recomputed from P24's predictions
  (analysis.sensitivity.per_sample). Same 457 test rows, same frozen models, same loss; signed values.
- Primary statistic: Spearman rho(I, s) over the 1,371 pooled (test row, modality) pairs; secondary: rho_m(I, s)
  within one modality; Kendall tau-b alongside (analysis/behavioral.py).
- Uncertainty: 1,000 cluster-bootstrap resamples of test rows, RNG derive_seed(0, "bootstrap", "P25"), shared by every
  intervention, severity and statistic (paired differences). Headline: primary model (seed 0); 5-seed mean +/- std.
- Behavioral validation (an agreement diagnostic), not causal proof (SR4). Nothing is selected or tuned.

    .venv/Scripts/python -m experiments.p25_cmc_vs_corruption
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from typing import Any

import numpy as np
import pandas as pd

from analysis import cmc as CMC
from analysis import sensitivity as CS
from analysis.behavioral import SCOPES, STATS, correlation, difference, g5, matrix, scope_values, spearman, kendall
from analysis.cmc import CONDITIONS, MODALITIES
from analysis.sensitivity import SEVERITIES
from common import ch_sims
from common import features as F
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed, numpy_rng
from models.frozen import load_record

PROMPT, SLUG, TITLE = "P25", "cmc_vs_corruption", "Compare CMC with corruption sensitivity"
RESULTS = PROJECT_ROOT / "results"
GATE_SET = ("zero", "mean", "noise_medium", "proposed")             # Table 9 rows
SHOWN = GATE_SET + ("random",)
GATE_VERSUS = ("zero", "mean", "noise_medium")                      # G5 comparisons
VERSUS = GATE_VERSUS + ("random", "noise_mild", "noise_severe")      # the last three descriptive
LABEL = {"zero": "Zero", "mean": "Mean", "noise_mild": "Noise (mild)", "noise_medium": "Noise (medium)",
         "noise_severe": "Noise (severe)", "proposed": "Proposed", "random": "Random training (reference)"}
SHORT_LABEL = {**LABEL, "random": "Random (ref.)"}
NAME = {"pooled": "Pooled", "text": "Text", "audio": "Audio", "visual": "Visual"}
SEV_NAME = {"mild": "Mild", "medium": "Medium", "severe": "Severe"}
STAT_LABEL = {"spearman": "Spearman ρ", "kendall": "Kendall τ_b"}
DEF_LABEL = {"cmc": "CMC", "cs": "CS", "loss": "Loss", "pooled": "Pooled", "within_modality": "Within modality",
             "bootstrap": "Bootstrap", "wording": "Wording"}
COLORS = {"zero": "#2a78d6", "mean": "#eb6834", "noise_medium": "#1baf7a", "proposed": "#eda100", "random": "#e87ba4"}  # P16 slots
INK, INK_2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
TOL = 1e-12


def strip(q: Any) -> Any:
    """Drop bootstrap draws for JSON output."""
    if isinstance(q, dict):
        return {k: strip(v) for k, v in q.items() if k != "draws"}
    if isinstance(q, list):
        return [strip(v) for v in q]
    return q


def inputs(pred19: pd.DataFrame, pred24: pd.DataFrame, y: pd.Series, seed: int) -> tuple[np.ndarray, dict, dict]:
    """Per-row CMC (condition -> modality) and CS (severity -> modality) of one frozen model, in P19's test-id order."""
    ids, cmc, _ = CMC.per_sample(pred19, y, seed)
    ids_cs, cs = CS.per_sample(pred24, y, seed, "test")
    assert sorted(ids) == sorted(ids_cs) and len(set(ids)) == len(ids), "P19 and P24 test rows differ"
    pos = pd.Series(np.arange(len(ids_cs)), index=ids_cs).loc[ids].to_numpy()
    return ids, cmc, {s: {m: cs[s][m][pos] for m in MODALITIES} for s in SEVERITIES}


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: {TITLE}"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "behavioral", config) as run:
        log = run.logger
        results_dir = output_dir("results", PROMPT, SLUG)
        record = load_record()  # asserts every frozen checksum
        primary, seeds = int(record["primary_seed"]), [int(s) for s in record["seeds"]]
        p19 = json.loads((RESULTS / "p19_compute_cmc/cmc.json").read_text(encoding="utf-8"))
        p24 = json.loads((RESULTS / "p24_controlled_corruption/degradation.json").read_text(encoding="utf-8"))
        sha19, sha24 = ch_sims.sha256_file(CMC.PREDICTIONS), ch_sims.sha256_file(CS.PREDICTIONS)
        assert sha19 == p19["predictions"]["sha256"], "P19 predictions.csv differs from its record"
        assert sha24 == p24["predictions"]["sha256"], "P24 predictions.csv differs from its record"
        assert p19["seeds"] == seeds == p24["seeds"] and p19["primary_seed"] == primary == p24["primary_seed"]

        manifest = F.load_manifest()
        y = pd.Series(F.load_labels(manifest)["M"].to_numpy(dtype=np.float64), index=manifest["id"])
        pred19 = pd.read_csv(CMC.PREDICTIONS, dtype={"id": str})
        pred24 = pd.read_csv(CS.PREDICTIONS, dtype={"id": str})
        per_seed = {s: inputs(pred19, pred24, y, s) for s in seeds}
        ids = per_seed[primary][0]
        assert all((per_seed[s][0] == ids).all() for s in seeds)
        n = len(ids)
        assert n == p19["test_rows"] == p24["results"]["test"]["rows"] == 457

        # consistency: the primary model's mean CMC and mean CS reproduce P19 and P24
        check19 = max(abs(float(np.mean(per_seed[primary][1][c][m])) - p19["primary"][c][m]["cmc"]["estimate"])
                      for c in CONDITIONS for m in MODALITIES)
        check24 = max(abs(float(np.mean(per_seed[primary][2][s][m])) - p24["results"]["test"]["conditions"][f"{m}/{s}"]["cs"]["estimate"])
                      for s in SEVERITIES for m in MODALITIES)
        assert check19 <= TOL and check24 <= TOL, (check19, check24)

        A = {c: matrix(per_seed[primary][1][c]) for c in CONDITIONS}
        B = {s: matrix(per_seed[primary][2][s]) for s in SEVERITIES}
        resamples = int(config["statistics"]["bootstrap_resamples"])
        boot = numpy_rng(derive_seed(0, "bootstrap", PROMPT)).integers(0, n, size=(resamples, n))
        log.info("%s: %d test rows (%d pooled pairs), %d frozen models (primary %d), %d cluster-bootstrap resamples",
                 PROMPT, n, 3 * n, len(seeds), primary, resamples)

        # 1. correlations: condition -> severity -> statistic -> scope
        t0 = time.perf_counter()
        q: dict[str, Any] = {c: {s: {st: {} for st in STATS} for s in SEVERITIES} for c in CONDITIONS}
        for c in CONDITIONS:
            for s in SEVERITIES:
                for st in STATS:
                    for sc in SCOPES:
                        q[c][s][st][sc] = correlation(A[c], B[s], boot, st, sc)
            log.info("correlations %-12s done (%.0f s)", c, time.perf_counter() - t0)

        # 2. paired differences proposed - I: statistic -> severity -> versus -> scope
        diffs = {st: {s: {v: {sc: difference(q["proposed"][s][st][sc], q[v][s][st][sc]) for sc in SCOPES}
                          for v in VERSUS} for s in SEVERITIES} for st in STATS}

        # 3. Gate G5 (Spearman, pooled; guard (c) within modality at medium) and the descriptive recomputations
        def gate(st: str, scope: str = "pooled", guarded: bool = True) -> str:
            guard = {m: {v: diffs[st]["medium"][v][m] for v in GATE_VERSUS} for m in MODALITIES} if guarded else None
            return g5({s: q["proposed"][s][st][scope] for s in SEVERITIES},
                      {s: {v: diffs[st][s][v][scope] for v in GATE_VERSUS} for s in SEVERITIES}, guard)

        outcome = gate("spearman")
        conditions_g5 = {
            "a": {s: bool(q["proposed"][s]["spearman"]["pooled"]["ci"][0] > 0) for s in SEVERITIES},
            "b": {s: {v: diffs["spearman"][s][v]["pooled"]["result"] for v in GATE_VERSUS} for s in SEVERITIES},
            "c": {m: {v: diffs["spearman"]["medium"][v][m]["result"] for v in GATE_VERSUS} for m in MODALITIES}}
        descriptive = {"kendall_same_rule": gate("kendall"),
                       "within_modality_a_b": {st: {m: gate(st, m, guarded=False) for m in MODALITIES} for st in STATS}}

        # 4. the 5 frozen models, each with its own CMC and CS (point estimates)
        seed_q: dict[str, Any] = {c: {s: {st: {} for st in STATS} for s in SEVERITIES} for c in CONDITIONS}
        for c in CONDITIONS:
            for s in SEVERITIES:
                for st, f in (("spearman", spearman), ("kendall", kendall)):
                    for sc in SCOPES:
                        vals = [float(f(scope_values(matrix(per_seed[k][1][c]), sc)[None, :],
                                        scope_values(matrix(per_seed[k][2][s]), sc)[None, :])[0]) for k in seeds]
                        seed_q[c][s][st][sc] = {"mean": float(np.mean(vals)), "std": float(np.std(vals, ddof=1)),
                                                "per_seed": dict(zip(map(str, seeds), vals))}
        seed_rule = {}
        for k in seeds:   # descriptive: does each model's own pooled rho put the proposed first at every severity?
            rho = {c: {s: seed_q[c][s]["spearman"]["pooled"]["per_seed"][str(k)] for s in SEVERITIES} for c in GATE_SET}
            seed_rule[str(k)] = {s: bool(all(rho["proposed"][s] > rho[v][s] for v in GATE_VERSUS)) for s in SEVERITIES}

        undefined = {c: {s: {st: {sc: q[c][s][st][sc]["undefined_resamples"] for sc in SCOPES} for st in STATS}
                         for s in SEVERITIES} for c in CONDITIONS}
        total_undefined = int(sum(v for c in undefined.values() for s in c.values() for st in s.values() for v in st.values()))
        for s in SEVERITIES:
            for c in SHOWN:
                e = q[c][s]["spearman"]["pooled"]
                log.info("%-6s %-13s rho %+.3f [%+.3f, %+.3f] | tau %+.3f | T %+.3f A %+.3f V %+.3f | 5 seeds %+.3f +/- %.3f",
                         s, c, e["estimate"], *e["ci"], q[c][s]["kendall"]["pooled"]["estimate"],
                         *(q[c][s]["spearman"][m]["estimate"] for m in MODALITIES),
                         seed_q[c][s]["spearman"]["pooled"]["mean"], seed_q[c][s]["spearman"]["pooled"]["std"])
                run.log_metrics(condition=c, severity=s, spearman=e["estimate"], kendall=q[c][s]["kendall"]["pooled"]["estimate"])
            for v in VERSUS:
                d = diffs["spearman"][s][v]["pooled"]
                log.info("%-6s proposed - %-13s %+.4f [%+.4f, %+.4f] %s", s, v, d["difference"], *d["ci"], d["result"])
        log.info("G5: %s; conditions %s; Kendall same rule %s; within-modality (a)+(b) %s; undefined resamples %d",
                 outcome, conditions_g5, descriptive["kendall_same_rule"], descriptive["within_modality_a_b"], total_undefined)

        fig_dir = output_dir("figures", PROMPT, SLUG)
        figs = [figure_f8(q, n, fig_dir), figure_ranks(A, B, n, fig_dir)]
        res = {"prompt": PROMPT, "title": TITLE, "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
               "git_commit": run.meta["environment"]["git"]["commit"],
               "gate_criteria": "analysis/GATE_CRITERIA.md#g5-p25-does-cmc-relate-to-corruption-sensitivity-pre-registered-in-p24",
               "definition": {"cmc": "CMC_m(x; I) = L(y, yhat_CF,m) - L(y, yhat), from results/p19_compute_cmc/predictions.csv",
                              "cs": "CS_m(x; s) = L(y, yhat_corr,m) - L(y, yhat), from results/p24_controlled_corruption/predictions.csv",
                              "loss": "L(y, yhat) = |clip(yhat, -1, 1) - clip(y, -1, 1)|, y the multimodal label M",
                              "pooled": "Spearman rho over the 3n (test row, modality) pairs; signed values; average ranks for ties",
                              "within_modality": "the same over the n test rows of one modality",
                              "bootstrap": "cluster bootstrap by test row (a resampled row brings its three pairs), shared by "
                                           "every intervention, severity and statistic; 95% percentile intervals",
                              "wording": "behavioral validation (an agreement diagnostic), not causal proof (SR4)"},
               "primary_seed": primary, "seeds": seeds, "test_rows": n, "pooled_pairs": 3 * n, "bootstrap_resamples": resamples,
               "bootstrap_seed": f"derive_seed(0, 'bootstrap', '{PROMPT}')",
               "inputs": {"p19_predictions": {"path": "results/p19_compute_cmc/predictions.csv", "sha256": sha19},
                          "p24_predictions": {"path": "results/p24_controlled_corruption/predictions.csv", "sha256": sha24}},
               "checks": {"mean_cmc_vs_p19_max_abs": check19, "mean_cs_vs_p24_max_abs": check24, "tolerance": TOL},
               "undefined_resamples_total": total_undefined,
               "correlations": strip(q), "proposed_minus": strip(diffs), "seeds_summary": seed_q,
               "seeds_proposed_highest_pooled_rho": seed_rule,
               "g5": {"statistic": "spearman", "scope": "pooled", "versus": list(GATE_VERSUS), "floor": 0.0,
                      "proposed": {s: strip(q["proposed"][s]["spearman"]["pooled"]) for s in SEVERITIES},
                      "conditions": conditions_g5, "outcome": outcome, "descriptive": descriptive},
               "figures": figs}
        write_json(results_dir / "behavioral.json", res)
        rows = [{"condition": c, "severity": s, "statistic": st, "scope": sc, "estimate": q[c][s][st][sc]["estimate"],
                 "ci_low": q[c][s][st][sc]["ci"][0], "ci_high": q[c][s][st][sc]["ci"][1], "pairs": q[c][s][st][sc]["pairs"],
                 "undefined_resamples": q[c][s][st][sc]["undefined_resamples"], "seeds_mean": seed_q[c][s][st][sc]["mean"],
                 "seeds_std": seed_q[c][s][st][sc]["std"]}
                for c in CONDITIONS for s in SEVERITIES for st in STATS for sc in SCOPES]
        pd.DataFrame(rows).to_csv(results_dir / "behavioral_table.csv", index=False, lineterminator="\n")
        pd.DataFrame([{"statistic": st, "severity": s, "versus": v, "scope": sc, "difference": d["difference"],
                       "ci_low": d["ci"][0], "ci_high": d["ci"][1], "result": d["result"],
                       "undefined_resamples": d["undefined_resamples"], "in_gate": st == "spearman" and v in GATE_VERSUS
                       and (sc == "pooled" or s == "medium")}
                      for st in STATS for s in SEVERITIES for v in VERSUS for sc in SCOPES
                      for d in [diffs[st][s][v][sc]]]).to_csv(results_dir / "differences.csv", index=False, lineterminator="\n")
        write_report(results_dir / "report.md", res)
    return 0


def _axes(ax, grid_axis: str = "x") -> None:
    ax.set_facecolor(SURFACE)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(colors=MUTED, labelsize=8, length=0)
    (ax if grid_axis == "both" else getattr(ax, f"{grid_axis}axis")).grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def figure_f8(q: dict[str, Any], n: int, fig_dir) -> str:
    """F8: Spearman correlation between CMC and corruption sensitivity per intervention with 95% CIs. Top: pooled over
    (row, modality) pairs at each severity (the G5 statistic). Bottom: within each modality at the medium severity
    (guard (c))."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    fig, axes = plt.subplots(2, 3, figsize=(13.5, 7.6), facecolor=SURFACE)
    panels = [[("spearman", s, "pooled", f"Pooled · {SEV_NAME[s].lower()} ({p}% occluded)") for s, p in zip(SEVERITIES, (25, 50, 75))],
              [("spearman", "medium", m, f"{NAME[m]} only · medium (50% occluded)") for m in MODALITIES]]
    for r, row in enumerate(panels):
        vals = [v for st, s, sc, _ in row for c in SHOWN for v in q[c][s][st][sc]["ci"]]
        lo, hi = min(0.0, min(vals)), max(vals)
        pad = 0.08 * (hi - lo)
        for k, (st, s, sc, title) in enumerate(row):
            ax = axes[r, k]
            _axes(ax)
            ax.axvline(0, color=AXIS, linewidth=1.2, linestyle=(0, (4, 3)), zorder=1)
            for yy, c in enumerate(SHOWN):
                e = q[c][s][st][sc]
                ax.hlines(yy, *e["ci"], color=COLORS[c], linewidth=2.0, zorder=3)
                style = dict(marker="D", markersize=6, markerfacecolor=SURFACE, markeredgecolor=COLORS[c], markeredgewidth=1.8) \
                    if c == "random" else dict(marker="o", markersize=8, markerfacecolor=COLORS[c], markeredgecolor=SURFACE, markeredgewidth=1.5)
                ax.plot(e["estimate"], yy, linestyle="", zorder=4, **style)
                ax.annotate(f"{e['estimate']:+.3f}", (e["ci"][1], yy), xytext=(5, 0), textcoords="offset points", va="center",
                            color=INK_2, fontsize=7.5)
            ax.set_xlim(lo - pad, hi + 2.2 * pad)
            ax.set_ylim(len(SHOWN) - 0.4, -0.6)
            ax.set_yticks(range(len(SHOWN)), [SHORT_LABEL[c] for c in SHOWN] if k == 0 else [])
            ax.tick_params(axis="y", colors=INK_2, labelsize=8.5)
            ax.set_title(title, color=INK, fontsize=10, loc="left")
            ax.set_xlabel("Spearman ρ (CMC, corruption sensitivity)", color=INK_2, fontsize=7.5)
    handles = [Line2D([], [], color=COLORS[c], linewidth=2.0, label=LABEL[c],
                      **(dict(marker="D", markersize=6, markerfacecolor=SURFACE, markeredgecolor=COLORS[c], markeredgewidth=1.8)
                         if c == "random" else dict(marker="o", markersize=8, markerfacecolor=COLORS[c], markeredgecolor=SURFACE)))
               for c in SHOWN] + [Line2D([], [], color=AXIS, linewidth=1.2, linestyle=(0, (4, 3)), label="no association (ρ = 0)")]
    fig.suptitle(f"Counterfactual contribution versus corruption sensitivity ({n} test rows, primary frozen model)",
                 x=0.01, y=0.985, ha="left", color=INK, fontsize=12)
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.005, 0.95), ncol=6, frameon=False, fontsize=8.5, labelcolor=INK_2)
    fig.text(0.01, 0.012, "Top: Spearman ρ between CMC_m and CS_m over the 1,371 pooled (test row, modality) pairs, the Gate 5 statistic, at "
             "each occlusion severity. Bottom: the same within one modality (457 rows) at the medium severity.\nCMC and CS are signed "
             "loss changes of the same frozen model; noise = medium severity. 95% CI: 1,000 cluster-bootstrap resamples of test rows, "
             "shared by every value. Behavioral validation, not causal proof.", color=MUTED, fontsize=7.5, linespacing=1.5)
    fig.subplots_adjust(left=0.1, right=0.985, top=0.86, bottom=0.13, hspace=0.45, wspace=0.12)
    path = fig_dir / "cmc_vs_corruption.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return path.relative_to(PROJECT_ROOT).as_posix()


def figure_ranks(A: dict[str, np.ndarray], B: dict[str, np.ndarray], n: int, fig_dir) -> str:
    """Supporting: pooled ranks of CMC against pooled ranks of CS at the medium severity, one column per intervention
    and one row per modality, so the between-modality structure of the pooled Spearman correlation is visible."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy.stats import rankdata

    fig, axes = plt.subplots(3, len(GATE_SET), figsize=(13.5, 9.6), facecolor=SURFACE, sharex=True, sharey=True)
    rcs = rankdata(scope_values(B["medium"], "pooled")).reshape(n, 3)
    for j, c in enumerate(GATE_SET):
        rc = rankdata(scope_values(A[c], "pooled")).reshape(n, 3)
        for i, m in enumerate(MODALITIES):
            ax = axes[i, j]
            _axes(ax, "both")
            ax.spines["left"].set_visible(True)
            ax.spines["left"].set_color(AXIS)
            for k, mm in enumerate(MODALITIES):   # the other modalities' pairs as context
                if k != i:
                    ax.scatter(rc[:, k], rcs[:, k], s=4, color=GRID, linewidths=0, zorder=1)
            ax.scatter(rc[:, i], rcs[:, i], s=7, color=COLORS[c], alpha=0.65, linewidths=0, zorder=2)
            ax.set_xlim(0, 3 * n + 1)
            ax.set_ylim(0, 3 * n + 1)
            if i == 0:
                ax.set_title(LABEL[c], color=INK, fontsize=10, loc="left")
            if j == 0:
                ax.set_ylabel(f"{NAME[m]}\nrank of CS (medium)", color=INK_2, fontsize=8.5)
            if i == 2:
                ax.set_xlabel(f"rank of CMC ({SHORT_LABEL[c].lower()})", color=INK_2, fontsize=8)
    fig.suptitle(f"Pooled ranks of CMC against corruption sensitivity, medium occlusion ({n} test rows × 3 modalities)",
                 x=0.01, y=0.985, ha="left", color=INK, fontsize=12)
    fig.text(0.01, 0.012, "Each panel ranks all 1,371 (test row, modality) pairs together, as the pooled Spearman correlation does; the "
             "coloured points are the row's modality, grey points the other two modalities. Ties get average ranks.\nPrimary frozen "
             "model; noise = medium severity. Behavioral validation, not causal proof.", color=MUTED, fontsize=7.5, linespacing=1.5)
    fig.subplots_adjust(left=0.08, right=0.985, top=0.92, bottom=0.085, hspace=0.15, wspace=0.08)
    path = fig_dir / "rank_scatter.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return path.relative_to(PROJECT_ROOT).as_posix()


def _fmt(v: dict[str, Any], d: int = 3) -> str:
    return f"{v['estimate']:+.{d}f} [{v['ci'][0]:+.{d}f}, {v['ci'][1]:+.{d}f}]"


def _diff(v: dict[str, Any], d: int = 3) -> str:
    return f"{v['difference']:+.{d}f} [{v['ci'][0]:+.{d}f}, {v['ci'][1]:+.{d}f}] {v['result']}"


def _seeds(v: dict[str, Any]) -> str:
    return f"{v['mean']:+.3f} ± {v['std']:.3f}"


def write_report(path, res: dict[str, Any]) -> None:
    q, d, s5, g = res["correlations"], res["proposed_minus"], res["seeds_summary"], res["g5"]
    L = [f"# {PROMPT} — {TITLE}: report", "",
         f"Gate G5 criterion pre-registered in P24 (`analysis/GATE_CRITERIA.md`, section \"G5 (P25)\"). {res['test_rows']} test rows, "
         f"{res['pooled_pairs']} pooled (row, modality) pairs. CMC from `{res['inputs']['p19_predictions']['path']}` (sha256 "
         f"`{res['inputs']['p19_predictions']['sha256'][:12]}…`), CS from `{res['inputs']['p24_predictions']['path']}` (sha256 "
         f"`{res['inputs']['p24_predictions']['sha256'][:12]}…`), both checked against their records. Frozen models {res['seeds']} "
         f"(primary {res['primary_seed']}). {res['bootstrap_resamples']} cluster-bootstrap resamples ({res['bootstrap_seed']}). "
         f"Run `{res['run_dir']}`, commit `{(res['git_commit'] or '')[:12]}`.", ""]
    L += [f"- **{DEF_LABEL[k]}:** {v}." for k, v in res["definition"].items()]
    L += ["", "## Table 9 — CMC–sensitivity Spearman (pooled; estimate [95% CI]; 5-seed mean ± std)", "",
          "| Attribution method | Severity | CMC–Sensitivity Spearman ↑ | Kendall τ_b | 5 seeds (Spearman) |", "|---|---|---|---|---|"]
    for c in SHOWN:
        for s in SEVERITIES:
            name = LABEL[c] if c != "random" else "*Random training (reference)*"
            L.append(f"| {name} | {SEV_NAME[s]} | {_fmt(q[c][s]['spearman']['pooled'])} | {_fmt(q[c][s]['kendall']['pooled'])} | "
                     f"{_seeds(s5[c][s]['spearman']['pooled'])} |")
    L += ["", "## Gate G5", "", "| Severity | (a) proposed ρ CI above 0 | (b) proposed − zero | proposed − mean | proposed − noise (medium) |",
          "|---|---|---|---|---|"]
    for s in SEVERITIES:
        L.append(f"| {SEV_NAME[s]} | {_fmt(g['proposed'][s])} {'yes' if g['conditions']['a'][s] else 'no'} | " +
                 " | ".join(_diff(d["spearman"][s][v]["pooled"]) for v in GATE_VERSUS) + " |")
    L += ["", "Guard (c), within-modality differences at the medium severity (proposed − I, Spearman ρ_m):", "",
          "| Modality | − zero | − mean | − noise (medium) |", "|---|---|---|---|"]
    for m in MODALITIES:
        L.append(f"| {NAME[m]} | " + " | ".join(_diff(d["spearman"]["medium"][v][m]) for v in GATE_VERSUS) + " |")
    L += ["", f"**G5 outcome: {g['outcome']}.**", "",
          f"Descriptive, not changing G5: the same rule with Kendall τ_b gives {g['descriptive']['kendall_same_rule']}. Rules (a) and (b) "
          "recomputed within each modality: " + "; ".join(f"{STAT_LABEL[st]} " + ", ".join(f"{NAME[m]} {v}" for m, v in w.items())
                                                       for st, w in g["descriptive"]["within_modality_a_b"].items()) + ".", "",
          "## Proposed − other interventions, pooled (paired; Spearman / Kendall)", "",
          "| Severity | Proposed − | Spearman | Kendall τ_b |", "|---|---|---|---|"]
    for s in SEVERITIES:
        for v in VERSUS:
            L.append(f"| {SEV_NAME[s]} | {LABEL[v]}{'' if v in GATE_VERSUS else ' (descriptive)'} | {_diff(d['spearman'][s][v]['pooled'])} | "
                     f"{_diff(d['kendall'][s][v]['pooled'])} |")
    for st in STATS:
        L += ["", f"## Within-modality {STAT_LABEL[st]}, per modality (estimate [95% CI])", "",
              "| Intervention | Severity | Text | Audio | Visual |", "|---|---|---|---|---|"]
        for c in CONDITIONS:
            for s in SEVERITIES:
                L.append(f"| {LABEL[c]} | {SEV_NAME[s]} | " + " | ".join(_fmt(q[c][s][st][m]) for m in MODALITIES) + " |")
    L += ["", "## Within-modality differences, proposed − I (Spearman)", "",
          "| Severity | Proposed − | Text | Audio | Visual |", "|---|---|---|---|---|"]
    for s in SEVERITIES:
        for v in VERSUS:
            L.append(f"| {SEV_NAME[s]} | {LABEL[v]} | " + " | ".join(_diff(d["spearman"][s][v][m]) for m in MODALITIES) + " |")
    L += ["", "## All interventions, pooled Spearman (including noise mild and severe)", "",
          "| Intervention | Mild | Medium | Severe |", "|---|---|---|---|"]
    for c in CONDITIONS:
        L.append(f"| {LABEL[c]} | " + " | ".join(_fmt(q[c][s]["spearman"]["pooled"]) for s in SEVERITIES) + " |")
    L += ["", "## 5 frozen models (each with its own CMC and CS; mean ± std, ddof = 1)", "",
          "| Intervention | Severity | Pooled ρ | Text ρ | Audio ρ | Visual ρ | Pooled τ_b |", "|---|---|---|---|---|---|---|"]
    for c in SHOWN:
        for s in SEVERITIES:
            e = s5[c][s]
            L.append(f"| {LABEL[c]} | {SEV_NAME[s]} | {_seeds(e['spearman']['pooled'])} | " +
                     " | ".join(_seeds(e["spearman"][m]) for m in MODALITIES) + f" | {_seeds(e['kendall']['pooled'])} |")
    L += ["", "Models whose own pooled ρ is highest for the proposed intervention (vs zero, mean, noise-medium), per severity: " +
          "; ".join(f"{SEV_NAME[s]} {sum(r[s] for r in res['seeds_proposed_highest_pooled_rho'].values())} / {len(res['seeds'])}"
                    for s in SEVERITIES) + " (descriptive).", "",
          "## Checks", "",
          f"- Recomputed primary-model mean CMC vs P19 `cmc.json`: max |difference| {res['checks']['mean_cmc_vs_p19_max_abs']:.1e}; mean CS vs "
          f"P24 `degradation.json`: {res['checks']['mean_cs_vs_p24_max_abs']:.1e} (asserted ≤ {res['checks']['tolerance']:.0e}).",
          "- Both predictions files' SHA-256 equal their records; frozen checksums asserted (`load_record`).",
          f"- Bootstrap resamples with an undefined correlation, summed over every statistic: {res['undefined_resamples_total']}.", "",
          "CIs reflect resampling test rows with the frozen models held fixed. The relationship is behavioral validation (an "
          "agreement diagnostic), not causal proof (SR4).", "", "Figures: " + ", ".join(f"`{f}`" for f in res["figures"])]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
