"""P18: cross-modal leakage of the proposed distribution-preserving counterfactual replacement, judged by Gate G3 and
reported as pre-registered in analysis/GATE_CRITERIA.md (G3, written in P14; "P18 reporting"; candidate reuse).

- Nine frozen ridge probes p_{m->k} (z_m -> l_k), fitted on training rows only, alpha by validation MSE. The own-modality
  probes must reproduce P14's selection probes. The test set never enters a fit or a choice.
- For target m and each test original x: leakage |p_{m->k}(z_m(y)) - p_{m->k}(z_m(x))| for k != m, and the descriptive
  probe target change with p_{m->m}, where y is the P14 candidate, the random training replacement (CANDIDATE_SPEC
  section 7, G3's reference) or a conventional intervention (zero, mean, noise; descriptive, regenerated as in P16).
- Uncertainty: 1,000 paired resamples of the 457 test rows, shared by every quantity, condition and target modality,
  RNG derive_seed(0, "bootstrap", "P18"). No multimodal model is run.

    .venv/Scripts/python -m experiments.p18_cross_modal_leakage
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

import numpy as np
import pandas as pd

from analysis.leakage import LABEL_KEY, fit_probes, g3_conditions, g3_outcome, paired, per_row, probe_record, quantities
from analysis.reuse import cutoff, highly_reused, reuse_stats
from common import ch_sims
from common import features as F
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed, numpy_rng
from experiments.p14_spec_evidence import ALPHAS
from interventions.conventional import NOISE_SEVERITY, gaussian_noise, mean_replace, zero_mask

PROMPT, SLUG, TITLE = "P18", "cross_modal_leakage", "Test cross-modal leakage"
P14_DIR, P16_DIR = PROJECT_ROOT / "results/p14_candidate_replacements", PROJECT_ROOT / "results/p16_compare_distribution_shift"
CONDITIONS = ("proposed", "random", "zero", "mean", "noise_mild", "noise_medium", "noise_severe")
TABLE = ("proposed", "random", "zero", "mean", "noise_medium")
CONVENTIONAL = ("zero", "mean", "noise_medium")       # descriptive proposed - conventional differences
REPLACEMENTS = ("proposed", "random")
LABEL = {"proposed": "Proposed", "random": "Random training (reference)", "zero": "Zero", "mean": "Mean",
         "noise_mild": "Noise (mild)", "noise_medium": "Noise (medium)", "noise_severe": "Noise (severe)"}
NAME = {"text": "Text", "audio": "Audio", "visual": "Visual"}
COLORS = {"zero": "#2a78d6", "mean": "#eb6834", "noise_medium": "#1baf7a", "proposed": "#eda100", "random": "#e87ba4"}  # P16 slots
INK, INK_2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"


def strip(q: dict[str, Any]) -> dict[str, Any]:
    """Drop bootstrap draws for JSON output."""
    return {k: strip(v) if isinstance(v, dict) else v for k, v in q.items() if k != "draws"}


def sub(rows: dict[str, Any], keep: np.ndarray) -> dict[str, Any]:
    return {"target_change": rows["target_change"][keep], "leakage": {k: v[keep] for k, v in rows["leakage"].items()}}


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: {TITLE}"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "leakage", config) as run:
        log = run.logger
        results_dir = output_dir("results", PROMPT, SLUG)
        manifest = F.load_manifest()
        masks = {s: F.usable(manifest, s) for s in ("train", "valid", "test")}
        ids = manifest["id"].to_numpy()
        row_of = pd.Series(np.arange(len(manifest)), index=manifest["id"])
        labels = F.load_labels(manifest)
        lab = {k: labels[k].to_numpy(dtype=np.float64) for k in LABEL_KEY.values()}
        z_stored, raw, stats = F.load_pooled("z"), F.load_pooled("raw"), F.load_normalization()
        means = json.loads((PROJECT_ROOT / "results/p11_mean_replacement/train_means.json").read_text(encoding="utf-8"))

        # frozen inputs: P14 candidates (checksum) and the pre-registered reuse cut-off (recomputed from train/valid)
        p14 = json.loads((P14_DIR / "candidates.json").read_text(encoding="utf-8"))
        cand_sha = ch_sims.sha256_file(P14_DIR / "candidates.csv")
        assert cand_sha == p14["artifacts"]["candidates.csv"]["sha256"], "candidates.csv differs from P14"
        cand = pd.read_csv(P14_DIR / "candidates.csv", dtype={"id": str, "candidate_id": str, "random_candidate_id": str})
        prereg = json.loads((P16_DIR / "reuse_cutoff.json").read_text(encoding="utf-8"))
        tau = cutoff(cand[cand["split"].isin(["train", "valid"])])
        assert tau == prereg["tau"], "reuse cut-off differs from the pre-registered value"
        high = highly_reused(cand, tau)

        # frozen probes: training rows only, alpha by validation MSE; own-modality probes = P14 selection probes
        train, valid = np.flatnonzero(masks["train"]), np.flatnonzero(masks["valid"])
        probes, info = fit_probes(z_stored, lab, train, valid, ALPHAS)
        selection = json.loads((P14_DIR / "selection_probes.json").read_text(encoding="utf-8"))
        for m in F.MODALITIES:
            s, p = selection[m], probes[m, m]
            assert info[m, m]["alpha"] == s["alpha"], (m, "alpha differs from the P14 selection probe")
            assert np.allclose(p.coef_, s["coef"], rtol=1e-6, atol=1e-9) and abs(p.intercept_ - s["intercept"]) < 1e-9, \
                (m, "own-modality probe differs from the P14 selection probe")
        with open(results_dir / "leakage_probes.json", "w", encoding="utf-8", newline="\n") as f:
            json.dump({f"{m}->{k}": probe_record(probes[m, k], info[m, k], m, k) for m in F.MODALITIES for k in F.MODALITIES}, f)
            f.write("\n")
        probes_sha = ch_sims.sha256_file(results_dir / "leakage_probes.json")
        probe_quality = {f"{m}->{k}": {"alpha": info[m, k]["alpha"], "valid_mse": info[m, k]["valid_mse"][info[m, k]["alpha"]],
                                       "valid_pearson": info[m, k]["valid_pearson"], "own_modality": m == k}
                         for m in F.MODALITIES for k in F.MODALITIES}
        for key, q in probe_quality.items():
            log.info("probe %-14s alpha %-7g valid MSE %.4f valid r %+.3f", key, q["alpha"], q["valid_mse"], q["valid_pearson"])

        test_rows = np.flatnonzero(masks["test"])
        n = len(test_rows)
        resamples = int(config["statistics"]["bootstrap_resamples"])
        boot = numpy_rng(derive_seed(0, "bootstrap", PROMPT)).integers(0, n, size=(resamples, n))
        r_test = {m: raw[m][test_rows] for m in F.MODALITIES}
        test_cand = cand[cand["split"] == "test"]

        main_q, sens_q, valid_q, conds, sens_conds, conv_diffs, keep_info = {}, {}, {}, [], [], [], {}
        for m in F.MODALITIES:
            x = F.normalize(m, r_test[m], stats)
            cm = test_cand[test_cand["modality"] == m].set_index("id").loc[ids[test_rows]]
            assert len(cm) == n and cm["candidate_id"].notna().all() and cm["random_candidate_id"].notna().all()
            c_rows = row_of.loc[cm["candidate_id"]].to_numpy()
            rand_rows = row_of.loc[cm["random_candidate_id"]].to_numpy()
            assert masks["train"][c_rows].all() and masks["train"][rand_rows].all(), "candidates must be usable training rows"

            ys = {"proposed": F.normalize(m, raw[m][c_rows], stats), "random": F.normalize(m, raw[m][rand_rows], stats),
                  "zero": F.normalize(m, zero_mask(r_test, m)[m], stats),
                  "mean": F.normalize(m, mean_replace(r_test, m, np.asarray(means[m]))[m], stats)}
            for sev in NOISE_SEVERITY:
                ys[f"noise_{sev}"] = F.normalize(m, gaussian_noise(r_test, m, stats[m][1], sev)[m], stats)
            rows = {c: per_row(probes, m, x, ys[c]) for c in CONDITIONS}
            main_q[m] = {c: quantities(rows[c], boot) for c in CONDITIONS}
            c3 = g3_conditions(rows["proposed"], rows["random"], m, boot)
            conds += c3
            for conv in CONVENTIONAL:
                for k in rows["proposed"]["leakage"]:
                    conv_diffs.append({"target": m, "k": k, "versus": conv,
                                       **paired(rows["proposed"]["leakage"][k], rows[conv]["leakage"][k], boot)})

            # reuse sensitivity: drop test originals whose candidate is highly reused; never re-select
            tm = test_cand[test_cand["modality"] == m]
            keep = ~high.loc[tm.index].set_axis(tm["id"]).loc[ids[test_rows]].to_numpy()
            kr = np.flatnonzero(keep)
            keep_info[m] = {"kept": int(keep.sum()), "excluded": int((~keep).sum()), "excluded_share": float((~keep).mean())}
            sboot = numpy_rng(derive_seed(0, "bootstrap", PROMPT, "reuse-sensitivity", m)).integers(0, len(kr), size=(resamples, len(kr)))
            krows = {c: sub(rows[c], kr) for c in REPLACEMENTS}
            sens_q[m] = {c: quantities(krows[c], sboot) for c in REPLACEMENTS}
            sens_conds += g3_conditions(krows["proposed"], krows["random"], m, sboot)

            # validation reference: point estimates for the two replacements (validation chose epsilon and alpha)
            vm = cand[(cand["split"] == "valid") & (cand["modality"] == m)].set_index("id").loc[ids[masks["valid"]]]
            vm = vm[vm["candidate_id"].notna()]
            xv = F.normalize(m, raw[m][row_of.loc[vm.index].to_numpy()], stats)
            valid_q[m] = {}
            for c, col in (("proposed", "candidate_id"), ("random", "random_candidate_id")):
                vr = per_row(probes, m, xv, F.normalize(m, raw[m][row_of.loc[vm[col]].to_numpy()], stats))
                valid_q[m][c] = {"target_change": float(vr["target_change"].mean()),
                                 "leakage": {k: float(v.mean()) for k, v in vr["leakage"].items()}, "rows": int(len(vm))}

            for c in CONDITIONS:
                q = main_q[m][c]
                log.info("%-6s %-13s probe target change %.4f [%.4f, %.4f] | %s", m, c, q["target_change"]["estimate"],
                         *q["target_change"]["ci"], " | ".join(f"leak {k} {v['estimate']:.4f} [{v['ci'][0]:.4f}, {v['ci'][1]:.4f}]"
                                                               for k, v in q["leakage"].items()))
                run.log_metrics(modality=m, condition=c, probe_target_change=q["target_change"]["estimate"],
                                **{f"leakage_{k}": v["estimate"] for k, v in q["leakage"].items()})
            for r in c3:
                log.info("%-6s G3 leak->%-6s proposed - random %+.4f [%+.4f, %+.4f] %s (required %s)", m, r["k"],
                         r["difference"], *r["ci"], r["result"], r["required"])
            log.info("%-6s reuse sensitivity: %d kept, %d excluded", m, keep_info[m]["kept"], keep_info[m]["excluded"])

        gate = g3_outcome(conds)
        sens_gate = g3_outcome(sens_conds)
        log.info("Gate G3: %s (%d of %d conditions hold, %d significant in the opposite direction)", gate["outcome"],
                 gate["holding"], gate["conditions"], gate["opposite"])

        reuse = {m: {s: {**reuse_stats(cand[(cand["modality"] == m) & (cand["split"] == s)]),
                         "excluded_share": float(high[(cand["modality"] == m) & (cand["split"] == s)].mean())}
                     for s in ("train", "valid", "test")} for m in F.MODALITIES}
        fig_dir = output_dir("figures", PROMPT, SLUG)
        figs = [figure(main_q, probe_quality, fig_dir)]
        res = {"prompt": PROMPT, "title": TITLE, "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
               "git_commit": run.meta["environment"]["git"]["commit"],
               "gate_criteria": "analysis/GATE_CRITERIA.md (G3; P18 reporting; candidate-reuse sensitivity)",
               "labels": "CH-SIMS regression_labels_T/A/V in [-1, 1], semantic supervision (SR5), not causal ground truth; "
                         "training labels fit the probes, nothing else reads a label",
               "space": "z-scored pooled representation (frozen training normalisation)",
               "test_rows": n, "bootstrap_resamples": resamples, "bootstrap_seed": f"derive_seed(0, 'bootstrap', '{PROMPT}')",
               "candidates_sha256": cand_sha,
               "probes": {"definition": "ridge z_m -> l_k, fitted on the 1,367 usable training rows, alpha by validation MSE "
                                        f"over {ALPHAS}; own-modality probes identical to P14's selection probes",
                          "artifact": {"path": f"results/{PROMPT.lower()}_{SLUG}/leakage_probes.json", "sha256": probes_sha},
                          "quality": probe_quality},
               "main": {m: {c: strip(main_q[m][c]) for c in CONDITIONS} for m in F.MODALITIES},
               "conditions": conds, "gate_g3": gate,
               "proposed_minus_conventional": conv_diffs,
               "validation_reference": valid_q,
               "reuse": {"tau": tau, "statistics": reuse},
               "reuse_sensitivity": {"note": "excludes test originals whose candidate is highly reused; never re-selects; "
                                             "does not change G3 (judged on the main analysis only)",
                                     "rows_per_modality": keep_info,
                                     "quantities": {m: {c: strip(sens_q[m][c]) for c in REPLACEMENTS} for m in F.MODALITIES},
                                     "conditions": sens_conds, "descriptive_g3_pattern": sens_gate},
               "figures": figs}
        write_json(results_dir / "leakage.json", res)
        table = []
        for a, qs, conditions in (("main", main_q, CONDITIONS), ("reuse_sensitivity", sens_q, REPLACEMENTS)):
            for m in F.MODALITIES:
                for c in conditions:
                    q = qs[m][c]
                    items = [("probe_target_change", q["target_change"])] + [(f"leakage_{k}", v) for k, v in q["leakage"].items()]
                    table += [{"analysis": a, "target": m, "condition": c, "quantity": name, "estimate": v["estimate"],
                               "ci_low": v["ci"][0], "ci_high": v["ci"][1], "rows": q["rows"]} for name, v in items]
        pd.DataFrame(table).to_csv(results_dir / "leakage_table.csv", index=False, lineterminator="\n")
        diffs = [{"analysis": "main", "versus": "random", "in_g3": True, **r} for r in conds] + \
                [{"analysis": "reuse_sensitivity", "versus": "random", "in_g3": False, **r} for r in sens_conds] + \
                [{"analysis": "main", "in_g3": False, **r} for r in conv_diffs]
        pd.DataFrame([{k: v for k, v in r.items() if k != "ci"} | {"ci_low": r["ci"][0], "ci_high": r["ci"][1]} for r in diffs]
                     ).to_csv(results_dir / "paired_differences.csv", index=False, lineterminator="\n")
        write_report(results_dir / "report.md", res)
    return 0


def figure(q: dict[str, Any], quality: dict[str, Any], fig_dir) -> str:
    """Per target modality: probe target change and leakage into the two other modalities for the proposed, random,
    zero, mean and noise-medium conditions, with 95% paired bootstrap CIs (log axis: conditions differ by orders of
    magnitude)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), facecolor=SURFACE, sharex=True)
    offsets = dict(zip(TABLE, np.linspace(-0.3, 0.3, len(TABLE))))
    marker = {c: dict(marker="o", markersize=6.5, markerfacecolor=COLORS[c], markeredgecolor=SURFACE, markeredgewidth=1.2) for c in TABLE}
    marker["random"] = dict(marker="D", markersize=6, markerfacecolor=SURFACE, markeredgecolor=COLORS["random"], markeredgewidth=1.8)
    vals = [v for m in q for c in TABLE for v in [q[m][c]["target_change"]] + list(q[m][c]["leakage"].values())]
    lo = min(max(v["ci"][0], 1e-4) for v in vals if v["estimate"] > 0)
    hi = max(v["ci"][1] for v in vals)
    for ax, m in zip(axes, F.MODALITIES):
        ax.set_facecolor(SURFACE)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(AXIS)
        ax.tick_params(colors=MUTED, labelsize=8, length=0)
        ax.set_xscale("log")
        ax.xaxis.grid(True, which="major", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        others = [k for k in F.MODALITIES if k != m]
        ylabels = [f"Target change: {NAME[m].lower()}\n(own probe, r = {quality[f'{m}->{m}']['valid_pearson']:.2f})"] + \
                  [f"Leakage → {NAME[k].lower()} ↓\n(probe r = {quality[f'{m}->{k}']['valid_pearson']:.2f})" for k in others]
        ax.axhspan(-0.5, 0.5, color=GRID, alpha=0.35, linewidth=0)
        for c in TABLE:
            items = [q[m][c]["target_change"]] + [q[m][c]["leakage"][k] for k in others]
            for y, v in enumerate(items):
                yy = y + offsets[c]
                ax.hlines(yy, max(v["ci"][0], lo * 0.5), v["ci"][1], color=COLORS[c], linewidth=1.8)
                ax.plot(max(v["estimate"], lo * 0.5), yy, linestyle="", zorder=3, **marker[c])
        ax.set_yticks(range(3), ylabels)
        ax.tick_params(axis="y", colors=INK_2, labelsize=8)
        ax.set_ylim(2.6, -0.6)
        ax.set_xlim(lo * 0.4, hi * 2.5)
        ax.set_title(f"{NAME[m]} intervened", color=INK, fontsize=10, loc="left")
        ax.set_xlabel("Mean |Δ probe prediction| (label units, log scale)", color=INK_2, fontsize=8)
    handles = [Line2D([], [], color=COLORS[c], linewidth=1.8, label=LABEL[c], **marker[c]) for c in TABLE]
    fig.suptitle("Cross-modal leakage: change in other-modality information carried by the intervened representation "
                 "(457 test rows)", x=0.01, y=0.985, ha="left", color=INK, fontsize=12)
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.005, 0.935), ncol=len(TABLE), frameon=False, fontsize=8.5,
               labelcolor=INK_2)
    fig.text(0.01, 0.012, "Leakage → k: mean |p_m→k(z_m(intervened)) − p_m→k(z_m(original))|, frozen ridge probes fitted on "
             "training rows (validation r shown). Whiskers: 95% paired bootstrap CI (1,000 resamples).\nShaded row: probe "
             "target change (descriptive; partly circular for the proposed intervention, whose selection used the own-modality "
             "probe).", color=MUTED, fontsize=7.5, linespacing=1.5)
    fig.tight_layout(rect=(0, 0.07, 1, 0.93))
    path = fig_dir / "leakage_by_condition.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return path.relative_to(PROJECT_ROOT).as_posix()


def _fmt(v: dict[str, Any], d: int = 3) -> str:
    return f"{v['estimate']:.{d}f} [{v['ci'][0]:.{d}f}, {v['ci'][1]:.{d}f}]"


def _diff(r: dict[str, Any], d: int = 3) -> str:
    return f"{r['difference']:+.{d}f} [{r['ci'][0]:+.{d}f}, {r['ci'][1]:+.{d}f}]"


def table6(qs: dict[str, Any], conditions) -> list[str]:
    L = ["| Intervention | Target change (own probe) | Text leakage ↓ | Audio leakage ↓ | Visual leakage ↓ |", "|---|---|---|---|---|"]
    for c in conditions:
        for m in F.MODALITIES:
            q = qs[m][c]
            name = f"{NAME[m]} CF" if c == "proposed" else f"*{NAME[m]}: {LABEL[c].lower() if c != 'random' else 'random training (reference)'}*"
            L.append(f"| {name} | {_fmt(q['target_change'])} | " +
                     " | ".join("—" if k == m else _fmt(q["leakage"][k]) for k in F.MODALITIES) + " |")
    return L


def conditions_table(conds: list[dict[str, Any]]) -> list[str]:
    L = ["| Target m | Leakage into k | Proposed − random [95% CI] | Result | Needed | Holds |", "|---|---|---|---|---|---|"]
    for r in conds:
        L.append(f"| {r['target']} | {r['k']} | {_diff(r)} | {r['result']} | {r['required']} | "
                 f"{'yes' if r['holds'] else '**no (opposite)**' if r['opposite'] else 'no'} |")
    return L


def write_report(path, res: dict[str, Any]) -> None:
    g = res["gate_g3"]
    mods = F.MODALITIES
    L = [f"# {PROMPT} — {TITLE}: report", "",
         f"Gate and reporting rules in `{res['gate_criteria']}`. Space: {res['space']}. {res['test_rows']} test rows; "
         f"{res['bootstrap_resamples']} paired bootstrap resamples ({res['bootstrap_seed']}). Run `{res['run_dir']}`, commit "
         f"`{(res['git_commit'] or '')[:12]}`. Labels: {res['labels']}.", "",
         f"**Gate G3: {g['outcome']}.** {g['holding']} of {g['conditions']} pre-registered conditions hold; "
         f"{g['opposite']} are significant in the opposite direction"
         + (f" ({', '.join(g['failing_conditions'])})." if g["failing_conditions"] else ".")
         + " Under supervisor decision 3 (#16) G3 is recorded, not blocking.", "",
         "## Frozen probes (training rows only; alpha by validation MSE)", "",
         f"`{res['probes']['artifact']['path']}` (sha256 `{res['probes']['artifact']['sha256'][:12]}…`). {res['probes']['definition']}.", "",
         "| Probe z_m → l_k | Alpha | Validation MSE | Validation Pearson r | Used for |", "|---|---:|---:|---:|---|"]
    for key, q in res["probes"]["quality"].items():
        L.append(f"| {key} | {q['alpha']:g} | {q['valid_mse']:.4f} | {q['valid_pearson']:+.3f} | "
                 f"{'probe target change (descriptive)' if q['own_modality'] else 'leakage (G3)'} |")
    L += ["", "## Table 6 — probe target change and cross-modal leakage (mean |Δ probe prediction| [95% CI])", ""]
    L += table6(res["main"], TABLE)
    L += ["", "Target change uses the own-modality probe (= the P14 selection probe), so for the proposed intervention it is "
          "partly circular; the label-based target change is Table 5 (P17).", "",
          "## Gate G3 conditions (paired differences, proposed − random)", ""]
    L += conditions_table(res["conditions"])
    L += ["", "## Proposed − conventional leakage (descriptive; not part of G3)", "",
          "| Target m | Leakage into k | − zero | − mean | − noise (medium) |", "|---|---|---|---|---|"]
    by = {(r["target"], r["k"], r["versus"]): r for r in res["proposed_minus_conventional"]}
    for m in mods:
        for k in mods:
            if k != m:
                L.append(f"| {m} | {k} | " + " | ".join(f"{_diff(by[m, k, v])} {by[m, k, v]['result']}" for v in CONVENTIONAL) + " |")
    L += ["", "## All noise severities (descriptive)", ""]
    L += table6(res["main"], ("noise_mild", "noise_medium", "noise_severe"))
    v = res["validation_reference"]
    L += ["", "## Validation reference (point estimates; validation chose ε in P14 and the probes' alpha here, so it is not held out)", "",
          "| Target | Replacement | Rows | Target change (own probe) | Text leakage | Audio leakage | Visual leakage |", "|---|---|---:|---:|---:|---:|---:|"]
    for m in mods:
        for c in REPLACEMENTS:
            q = v[m][c]
            L.append(f"| {m} | {LABEL[c]} | {q['rows']} | {q['target_change']:.3f} | " +
                     " | ".join("—" if k == m else f"{q['leakage'][k]:.3f}" for k in mods) + " |")
    L += ["", "## Candidate reuse (per modality and split)", "",
          "Cut-off τ (pre-registered in P16 from train/valid only): " + ", ".join(f"{m} {t:.5f}" for m, t in res["reuse"]["tau"].items()) + ".", "",
          "| Modality | Split | Originals | Distinct candidates | Max reuse | Reuse p50 / p90 / p99 | Top-1 / 5 / 10 share | Served by reuse 1 / 2–5 / 6–10 / 11–20 / >20 | Excluded by τ |",
          "|---|---|---:|---:|---:|---|---|---|---:|"]
    for m in mods:
        for s, st in res["reuse"]["statistics"][m].items():
            p, t, b = st["reuse_percentiles"], st["top_k_share"], st["reuse_distribution"]
            L.append(f"| {m} | {s} | {st['originals']} | {st['distinct_candidates']} | {st['max_reuse']} | {p['50']:.0f} / {p['90']:.1f} / {p['99']:.1f} | "
                     f"{t['1']:.3f} / {t['5']:.3f} / {t['10']:.3f} | " + " / ".join(f"{b[k]['originals_share']:.2f}" for k in b) +
                     f" | {st['excluded_share']:.3f} |")
    sens = res["reuse_sensitivity"]
    sg = sens["descriptive_g3_pattern"]
    L += ["", "## Reuse sensitivity analysis (descriptive; does not change G3)", "",
          "Test originals whose candidate is highly reused are excluded; candidates are not re-selected. Rows kept: " +
          ", ".join(f"{m} {i['kept']} of {i['kept'] + i['excluded']}" for m, i in sens["rows_per_modality"].items()) + ".", ""]
    L += table6(sens["quantities"], REPLACEMENTS)
    L += [""] + conditions_table(sens["conditions"])
    L += ["", f"Descriptive only: on the kept rows the G3 rule would read {sg['outcome']} ({sg['holding']} of {sg['conditions']} hold, "
          f"{sg['opposite']} opposite). G3 is judged on the main analysis only.", "",
          "Figures: " + ", ".join(f"`{f}`" for f in res["figures"])]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
