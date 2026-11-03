"""P17: semantic minimality of the proposed distribution-preserving counterfactual replacement, judged by Gate G2 and
reported as pre-registered in analysis/GATE_CRITERIA.md (G2, written in P14; "P17 reporting"; candidate reuse).

- CH-SIMS unimodal labels l_T, l_A, l_V are semantic supervision, not causal ground truth (SR5). For target m and
  each test original x with its P14 candidate c: target change |l_m(c) - l_m(x)| and non-target drift
  |l_k(c) - l_k(x)| (k != m), reported separately. The random training replacement (CANDIDATE_SPEC section 7) is the
  reference. Test labels are only evaluated; nothing is selected or tuned on them.
- Uncertainty: 1,000 paired resamples of the 457 test rows, shared by every quantity and target modality, RNG
  derive_seed(0, "bootstrap", "P17"). No model is run.
- Conventional interventions substitute no natural sample, so they have no annotation and are not evaluated here.

    .venv/Scripts/python -m experiments.p17_semantic_minimality
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

import numpy as np
import pandas as pd

from analysis.reuse import cutoff, highly_reused, reuse_stats
from analysis.semantic import LABEL_KEY, estimate, g2_conditions, g2_outcome, per_row, rate_where
from common import ch_sims
from common import features as F
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed, numpy_rng

PROMPT, SLUG, TITLE = "P17", "semantic_minimality", "Test semantic minimality"
P14_DIR, P16_DIR = PROJECT_ROOT / "results/p14_candidate_replacements", PROJECT_ROOT / "results/p16_compare_distribution_shift"
KINDS = ("proposed", "random")
LABEL = {"proposed": "Proposed", "random": "Random training (reference)"}
NAME = {"text": "Text", "audio": "Audio", "visual": "Visual"}
COLORS = {"proposed": "#eda100", "random": "#e87ba4"}  # the P16 slots for these two entities
INK, INK_2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"


def labels_of(lab: pd.DataFrame, ids) -> dict[str, np.ndarray]:
    return {t: lab.loc[list(ids), t].to_numpy(dtype=np.float64) for t in LABEL_KEY.values()}


def quantities(rows: dict[str, Any], boot: np.ndarray) -> dict[str, Any]:
    """TargetChange, Drift per k, and the descriptive sign-flip rates, each with a bootstrap CI."""
    n = len(rows["target_change"])
    nonzero = ~rows["original_zero"]
    return {"target_change": estimate(rows["target_change"], boot),
            "drift": {k: estimate(v, boot) for k, v in rows["drift"].items()},
            "flip_rate": estimate(rows["flip"], boot),
            "flip_rate_nonzero_original": rate_where(rows["flip"], nonzero, boot),
            "originals_labelled_zero": int(rows["original_zero"].sum()), "rows": n}


def strip(q: dict[str, Any]) -> dict[str, Any]:
    """Drop bootstrap draws for JSON output."""
    return {k: strip(v) if isinstance(v, dict) else v for k, v in q.items() if k != "draws"}


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: {TITLE}"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "semantic", config) as run:
        log = run.logger
        results_dir = output_dir("results", PROMPT, SLUG)
        manifest = F.load_manifest()
        masks = {s: F.usable(manifest, s) for s in ("train", "valid", "test")}
        lab = F.load_labels(manifest).set_index(manifest["id"])
        ids = manifest["id"].to_numpy()

        # frozen inputs: P14 candidates (checksum) and the pre-registered reuse cut-off (recomputed from train/valid)
        p14 = json.loads((P14_DIR / "candidates.json").read_text(encoding="utf-8"))
        cand_sha = ch_sims.sha256_file(P14_DIR / "candidates.csv")
        assert cand_sha == p14["artifacts"]["candidates.csv"]["sha256"], "candidates.csv differs from P14"
        cand = pd.read_csv(P14_DIR / "candidates.csv", dtype={"id": str, "candidate_id": str, "random_candidate_id": str})
        prereg = json.loads((P16_DIR / "reuse_cutoff.json").read_text(encoding="utf-8"))
        tau = cutoff(cand[cand["split"].isin(["train", "valid"])])
        assert tau == prereg["tau"], "reuse cut-off differs from the pre-registered value"
        high = highly_reused(cand, tau)
        train_ids = set(ids[masks["train"]])

        test_ids = ids[masks["test"]]
        n = len(test_ids)
        resamples = int(config["statistics"]["bootstrap_resamples"])
        boot = numpy_rng(derive_seed(0, "bootstrap", PROMPT)).integers(0, n, size=(resamples, n))
        lx = labels_of(lab, test_ids)

        main_q, sens_q, valid_q, conds, sens_conds, keep_info = {}, {}, {}, [], [], {}
        for m in F.MODALITIES:
            cm = cand[(cand["split"] == "test") & (cand["modality"] == m)].set_index("id").loc[test_ids]
            assert len(cm) == n and cm["candidate_id"].notna().all() and cm["random_candidate_id"].notna().all()
            assert set(cm["candidate_id"]) <= train_ids and set(cm["random_candidate_id"]) <= train_ids, \
                "candidates must be usable training rows"
            rows = {"proposed": per_row(lx, labels_of(lab, cm["candidate_id"]), m),
                    "random": per_row(lx, labels_of(lab, cm["random_candidate_id"]), m)}
            main_q[m] = {k: quantities(rows[k], boot) for k in KINDS}
            c = g2_conditions(rows["proposed"], rows["random"], m, boot)
            conds += c

            # reuse sensitivity: drop test originals whose candidate is highly reused; never re-select
            tm = cand[(cand["split"] == "test") & (cand["modality"] == m)]
            keep = ~high.loc[tm.index].set_axis(tm["id"]).loc[test_ids].to_numpy()
            kr = np.flatnonzero(keep)
            keep_info[m] = {"kept": int(keep.sum()), "excluded": int((~keep).sum()), "excluded_share": float((~keep).mean())}
            sboot = numpy_rng(derive_seed(0, "bootstrap", PROMPT, "reuse-sensitivity", m)).integers(0, len(kr), size=(resamples, len(kr)))
            krows = {k: sub(rows[k], kr) for k in KINDS}
            sens_q[m] = {k: quantities(krows[k], sboot) for k in KINDS}
            sens_conds += g2_conditions(krows["proposed"], krows["random"], m, sboot)

            # validation reference (point estimates only; validation chose epsilon in P14, so it is not held out)
            cv = cand[(cand["split"] == "valid") & (cand["modality"] == m)].set_index("id").loc[ids[masks["valid"]]]
            cv = cv[cv["candidate_id"].notna()]
            lv = labels_of(lab, cv.index)
            vrows = {"proposed": per_row(lv, labels_of(lab, cv["candidate_id"]), m),
                     "random": per_row(lv, labels_of(lab, cv["random_candidate_id"]), m)}
            valid_q[m] = {k: {"target_change": float(vrows[k]["target_change"].mean()),
                              "drift": {d: float(v.mean()) for d, v in vrows[k]["drift"].items()},
                              "flip_rate": float(vrows[k]["flip"].mean()), "rows": int(len(cv))} for k in KINDS}

            for k in KINDS:
                q = main_q[m][k]
                log.info("%-6s %-8s target change %.3f [%.3f, %.3f] | %s | flip %.3f", m, k, q["target_change"]["estimate"],
                         *q["target_change"]["ci"], " | ".join(f"drift {d} {v['estimate']:.3f} [{v['ci'][0]:.3f}, {v['ci'][1]:.3f}]"
                                                              for d, v in q["drift"].items()), q["flip_rate"]["estimate"])
                run.log_metrics(modality=m, replacement=k, target_change=q["target_change"]["estimate"],
                                **{f"drift_{d}": v["estimate"] for d, v in q["drift"].items()}, flip_rate=q["flip_rate"]["estimate"])
            for r in c:
                log.info("%-6s (%s)%-8s %+.3f [%+.3f, %+.3f] %s (required %s)", m, r["condition"], "" if r["k"] is None else f" {r['k']}",
                         r["difference"], *r["ci"], r["result"], r["required"])
            log.info("%-6s reuse sensitivity: %d kept, %d excluded", m, keep_info[m]["kept"], keep_info[m]["excluded"])

        gate = g2_outcome(conds)
        sens_gate = g2_outcome(sens_conds)
        log.info("Gate G2: %s (%d of %d conditions hold, %d significant in the opposite direction)", gate["outcome"],
                 gate["holding"], gate["conditions"], gate["opposite"])

        reuse = {m: {s: {**reuse_stats(cand[(cand["modality"] == m) & (cand["split"] == s)]),
                         "excluded_share": float(high[(cand["modality"] == m) & (cand["split"] == s)].mean())}
                     for s in ("train", "valid", "test")} for m in F.MODALITIES}
        fig_dir = output_dir("figures", PROMPT, SLUG)
        figs = [figure_f4(main_q, fig_dir)]
        res = {"prompt": PROMPT, "title": TITLE, "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
               "git_commit": run.meta["environment"]["git"]["commit"],
               "gate_criteria": "analysis/GATE_CRITERIA.md (G2; P17 reporting; candidate-reuse sensitivity)",
               "labels": "CH-SIMS regression_labels_T/A/V in [-1, 1], semantic supervision (SR5), not causal ground truth",
               "test_rows": n, "bootstrap_resamples": resamples, "bootstrap_seed": f"derive_seed(0, 'bootstrap', '{PROMPT}')",
               "candidates_sha256": cand_sha,
               "main": {m: {k: strip(main_q[m][k]) for k in KINDS} for m in F.MODALITIES},
               "conditions": conds, "gate_g2": gate,
               "validation_reference": valid_q,
               "reuse": {"tau": tau, "statistics": reuse},
               "reuse_sensitivity": {"note": "excludes test originals whose candidate is highly reused; never re-selects; "
                                             "does not change G2 (judged on the main analysis only)",
                                     "rows_per_modality": keep_info,
                                     "quantities": {m: {k: strip(sens_q[m][k]) for k in KINDS} for m in F.MODALITIES},
                                     "conditions": sens_conds, "descriptive_g2_pattern": sens_gate},
               "conventional_interventions": "not evaluated: zero, mean and noise substitute no natural sample, so the "
                                             "intervened representation has no CH-SIMS annotation",
               "figures": figs}
        write_json(results_dir / "semantic.json", res)
        table = []
        for a, qs in (("main", main_q), ("reuse_sensitivity", sens_q)):
            for m in F.MODALITIES:
                for k in KINDS:
                    q = qs[m][k]
                    items = [("target_change", q["target_change"])] + [(f"drift_{d}", v) for d, v in q["drift"].items()] + \
                            [("flip_rate", q["flip_rate"]), ("flip_rate_nonzero_original", q["flip_rate_nonzero_original"])]
                    table += [{"analysis": a, "target": m, "replacement": k, "quantity": name, "estimate": v["estimate"],
                               "ci_low": v["ci"][0], "ci_high": v["ci"][1], "rows": q["rows"]} for name, v in items]
        pd.DataFrame(table).to_csv(results_dir / "semantic_table.csv", index=False, lineterminator="\n")
        pd.DataFrame([{"analysis": a, **{k: v for k, v in r.items() if k != "ci"}, "ci_low": r["ci"][0], "ci_high": r["ci"][1]}
                      for a, cc in (("main", conds), ("reuse_sensitivity", sens_conds)) for r in cc]
                     ).to_csv(results_dir / "g2_conditions.csv", index=False, lineterminator="\n")
        write_report(results_dir / "report.md", res)
    return 0


def sub(rows: dict[str, Any], keep: np.ndarray) -> dict[str, Any]:
    return {k: ({d: v[keep] for d, v in val.items()} if isinstance(val, dict) else val[keep]) for k, val in rows.items()}


def figure_f4(q: dict[str, Any], fig_dir) -> str:
    """F4: per target modality, the target semantic change and the two non-target drifts (mean |change| of the CH-SIMS
    unimodal label), proposed vs random training replacement, with 95% paired bootstrap CIs."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.4), facecolor=SURFACE, sharex=True)
    offset = {"proposed": -0.14, "random": 0.14}
    marker = {"proposed": dict(marker="o", markersize=8, markerfacecolor=COLORS["proposed"], markeredgecolor=SURFACE, markeredgewidth=1.5),
              "random": dict(marker="D", markersize=7, markerfacecolor=SURFACE, markeredgecolor=COLORS["random"], markeredgewidth=2)}
    hi = max(v for m in q for k in KINDS for v in [q[m][k]["target_change"]["ci"][1]] +
             [d["ci"][1] for d in q[m][k]["drift"].values()])
    for ax, m in zip(axes, F.MODALITIES):
        ax.set_facecolor(SURFACE)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(AXIS)
        ax.tick_params(colors=MUTED, labelsize=8, length=0)
        ax.xaxis.grid(True, color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        others = [k for k in F.MODALITIES if k != m]
        ylabels = [f"Target change: {NAME[m].lower()} ↑"] + [f"Drift: {NAME[k].lower()} ↓" for k in others]
        ax.axhspan(-0.5, 0.5, color=GRID, alpha=0.35, linewidth=0)
        for kind in KINDS:
            vals = [q[m][kind]["target_change"]] + [q[m][kind]["drift"][k] for k in others]
            for y, v in enumerate(vals):
                yy = y + offset[kind]
                ax.hlines(yy, *v["ci"], color=COLORS[kind], linewidth=2)
                ax.plot(v["estimate"], yy, linestyle="", zorder=3, **marker[kind])
                ax.text(v["ci"][1] + 0.025 * hi, yy, f"{v['estimate']:.2f}", va="center", ha="left", fontsize=7.5, color=INK_2)
        ax.set_yticks(range(3), ylabels)
        ax.tick_params(axis="y", colors=INK_2, labelsize=8.5)
        ax.set_ylim(2.6, -0.6)
        ax.set_xlim(0, hi * 1.18)
        ax.set_title(f"{NAME[m]} CF (target: {NAME[m].lower()})", color=INK, fontsize=10, loc="left")
        ax.set_xlabel("Mean |change| of the CH-SIMS unimodal label (scale −1 … 1)", color=INK_2, fontsize=8)
    handles = [Line2D([], [], color=COLORS[k], linewidth=2, label=LABEL[k], **marker[k]) for k in KINDS]
    fig.suptitle("Target semantic change versus non-target drift (457 test rows)", x=0.01, y=0.98, ha="left", color=INK, fontsize=12)
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.005, 0.925), ncol=2, frameon=False, fontsize=8.5, labelcolor=INK_2)
    fig.text(0.01, 0.015, "Shaded row: target change (higher = the intended attribute changed more). Other rows: drift of the "
             "non-target attributes (lower = better kept). Whiskers: 95% paired bootstrap CI (1,000 resamples). "
             "Labels are semantic supervision, not causal ground truth.", color=MUTED, fontsize=7.5)
    fig.tight_layout(rect=(0, 0.05, 1, 0.86))
    path = fig_dir / "f4_target_change_vs_drift.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return path.relative_to(PROJECT_ROOT).as_posix()


def _fmt(v: dict[str, Any], d: int = 3) -> str:
    return f"{v['estimate']:.{d}f} [{v['ci'][0]:.{d}f}, {v['ci'][1]:.{d}f}]"


def _cond_name(r: dict[str, Any]) -> str:
    m, k = NAME[r["target"]].lower(), r["k"]
    return {"a": f"target change ({m}) − random's",
            "b": f"drift ({k}) − random's",
            "c": f"target change ({m}) − drift ({k})"}[r["condition"]]


def table5(qs: dict[str, Any]) -> list[str]:
    L = ["| Intervention | Target change ↑ | Text drift ↓ | Audio drift ↓ | Visual drift ↓ |", "|---|---|---|---|---|"]
    for kind in KINDS:
        for m in F.MODALITIES:
            q = qs[m][kind]
            name = f"{NAME[m]} CF" if kind == "proposed" else f"*{NAME[m]}: random training (reference)*"
            L.append(f"| {name} | {_fmt(q['target_change'])} | " +
                     " | ".join("—" if k == m else _fmt(q["drift"][k]) for k in F.MODALITIES) + " |")
    return L


def conditions_table(conds: list[dict[str, Any]]) -> list[str]:
    L = ["| Target | Cond. | Paired difference | Estimate [95% CI] | Result | Needed | Holds |", "|---|---|---|---|---|---|---|"]
    for r in conds:
        L.append(f"| {r['target']} | ({r['condition']}) | {_cond_name(r)} | {r['difference']:+.3f} [{r['ci'][0]:+.3f}, {r['ci'][1]:+.3f}] | "
                 f"{r['result']} | {r['required']} | {'yes' if r['holds'] else '**no (opposite)**' if r['opposite'] else 'no'} |")
    return L


def write_report(path, res: dict[str, Any]) -> None:
    g = res["gate_g2"]
    mods = F.MODALITIES
    L = [f"# {PROMPT} — {TITLE}: report", "",
         f"Gate and reporting rules in `{res['gate_criteria']}`. Labels: {res['labels']}. {res['test_rows']} test rows; "
         f"{res['bootstrap_resamples']} paired bootstrap resamples ({res['bootstrap_seed']}). Run `{res['run_dir']}`, commit "
         f"`{(res['git_commit'] or '')[:12]}`. Target change and non-target drift are reported separately; no composite.", "",
         f"**Gate G2: {g['outcome']}.** {g['holding']} of {g['conditions']} pre-registered conditions hold; "
         f"{g['opposite']} are significant in the opposite direction"
         + (f" ({', '.join(g['failing_conditions'])})." if g["failing_conditions"] else ".")
         + " Under supervisor decision 3 (#16) G2 is recorded, not blocking.", "",
         "## Table 5 — target change and non-target drift (mean |Δ label| [95% CI])", ""]
    L += table5(res["main"])
    L += ["", "Zero, mean and noise: not applicable. They substitute no natural sample, so the intervened representation has "
          "no CH-SIMS annotation.", "", "## Gate G2 conditions (paired differences)", ""]
    L += conditions_table(res["conditions"])
    L += ["", "## Sign-flip rate of the target label (descriptive)", "",
          "sign(l_m(c)) ≠ sign(l_m(x)), P14's definition; an original labelled 0 counts as flipped whenever l_m(c) ≠ 0.", "",
          "| Target | Replacement | Flip rate [95% CI] | Originals labelled 0 | Flip rate, originals ≠ 0 [95% CI] |", "|---|---|---|---:|---|"]
    for m in mods:
        for k in KINDS:
            q = res["main"][m][k]
            L.append(f"| {m} | {LABEL[k]} | {_fmt(q['flip_rate'])} | {q['originals_labelled_zero']} | "
                     f"{_fmt(q['flip_rate_nonzero_original'])} (n = {q['flip_rate_nonzero_original']['rows']}) |")
    v = res["validation_reference"]
    L += ["", "## Validation reference (point estimates; validation chose ε in P14, so it is not held out)", "",
          "| Target | Replacement | Rows | Target change | Text drift | Audio drift | Visual drift | Flip rate |", "|---|---|---:|---:|---:|---:|---:|---:|"]
    for m in mods:
        for k in KINDS:
            q = v[m][k]
            L.append(f"| {m} | {LABEL[k]} | {q['rows']} | {q['target_change']:.3f} | " +
                     " | ".join("—" if d == m else f"{q['drift'][d]:.3f}" for d in mods) + f" | {q['flip_rate']:.3f} |")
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
    sg = sens["descriptive_g2_pattern"]
    L += ["", "## Reuse sensitivity analysis (descriptive; does not change G2)", "",
          "Test originals whose candidate is highly reused are excluded; candidates are not re-selected. Rows kept: " +
          ", ".join(f"{m} {i['kept']} of {i['kept'] + i['excluded']}" for m, i in sens["rows_per_modality"].items()) + ".", ""]
    L += table5(sens["quantities"])
    L += [""] + conditions_table(sens["conditions"])
    L += ["", f"Descriptive only: on the kept rows the G2 rule would read {sg['outcome']} ({sg['holding']} of {sg['conditions']} hold, "
          f"{sg['opposite']} opposite). G2 is judged on the main analysis only.", "",
          "Figures: " + ", ".join(f"`{f}`" for f in res["figures"])]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
