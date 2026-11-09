"""P28 step 7: the core evaluation on CMU-MOSEI and Gate G6 (analysis/EXTERNAL_MOSEI_SPEC.md, GATE_CRITERIA G6).

Every number is recomputed from stored predictions (results/p28_external_mosei/predictions_*.csv.gz, ids and
predictions only) and the released labels, with the study's analysis modules unchanged:
- baseline performance of the three MOSEI model families (models/<family>/record.json)
- CMC and normalized C (analysis.cmc), concatenation baseline, 5 seeds
- attribution stability and rule R2 = the G4 rule (analysis.stability)
- WCG of the gating and attention models against their own C (analysis.wcg)
- corruption sensitivity (analysis.sensitivity) and the G5 rule (analysis.behavioral), reported
- rule R1 = the G1 rule from shift.json (experiments/p28_shift.py), and G6 = R1 and R2 (analysis.external.g6)
One bootstrap matrix of 1,000 resamples of the 4,659 test rows, derive_seed(0, "bootstrap", "P28"), serves every
quantity, so every difference is paired.

    .venv/Scripts/python -m experiments.p28_external_mosei
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

import numpy as np
import pandas as pd

from analysis import behavioral as B
from analysis import cmc as CM
from analysis import sensitivity as SE
from analysis import stability as ST
from analysis import wcg as WG
from analysis.external import g6
from analysis.semantic import ci
from common import mosei_features as MF
from common.ch_sims import sha256_file
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed, numpy_rng

PROMPT, SLUG, TITLE = "P28", "external_mosei", "External validation on CMU-MOSEI"
RESULTS = PROJECT_ROOT / "results"
MODALITIES = CM.MODALITIES
TABLE = ("zero", "mean", "noise_medium", "proposed")
REF = ("random",)
GATE_VERSUS = ("zero", "mean", "noise_medium")
SEVERITIES = SE.SEVERITIES
LABEL = {"zero": "Zero", "mean": "Mean", "noise_mild": "Noise (mild)", "noise_medium": "Noise (medium)",
         "noise_severe": "Noise (severe)", "proposed": "Proposed", "random": "Random training (reference)"}


def strip(q: Any) -> Any:
    if isinstance(q, dict):
        return {k: strip(v) for k, v in q.items() if k not in ("draws", "per_row", "per_pair") and not k.endswith("_draws")}
    if isinstance(q, np.ndarray):
        return q.tolist()
    if isinstance(q, (np.floating, np.integer)):
        return q.item()
    return q


def mean_std(vals: list[float]) -> dict[str, float]:
    return {"mean": float(np.mean(vals)), "std": float(np.std(vals, ddof=1)), "per_seed": [float(v) for v in vals]}


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: {TITLE}"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "evaluate", config) as run:
        log = run.logger
        out_dir = output_dir("results", PROMPT, SLUG)
        man = MF.load_manifest()
        y = MF.load_labels(man)
        test_ids = man.loc[MF.usable(man, "test"), "id"].to_numpy()
        valid_ids = man.loc[MF.usable(man, "valid"), "id"].to_numpy()
        n = len(test_ids)
        resamples = int(config["statistics"]["bootstrap_resamples"])
        boot = numpy_rng(derive_seed(0, "bootstrap", PROMPT)).integers(0, n, size=(resamples, n))
        vboot = numpy_rng(derive_seed(0, "bootstrap", PROMPT, "valid")).integers(0, len(valid_ids), size=(resamples, len(valid_ids)))

        records = {f: json.loads((out_dir / "models" / f / "record.json").read_text(encoding="utf-8")) for f in ("concat", "gating", "attention")}
        seeds, primary = records["concat"]["seeds"], records["concat"]["primary_seed"]
        pi = json.loads((out_dir / "predict_interventions.json").read_text(encoding="utf-8"))
        pc = json.loads((out_dir / "predict_corruption.json").read_text(encoding="utf-8"))
        assert sha256_file(PROJECT_ROOT / pi["file"]["path"]) == pi["file"]["sha256"]
        assert sha256_file(PROJECT_ROOT / pc["file"]["path"]) == pc["file"]["sha256"]
        shift = json.loads((out_dir / "shift.json").read_text(encoding="utf-8"))
        cand = json.loads((out_dir / "candidates.json").read_text(encoding="utf-8"))
        pred_iv = pd.read_csv(PROJECT_ROOT / pi["file"]["path"], dtype={"id": str})
        pred_cs = pd.read_csv(PROJECT_ROOT / pc["file"]["path"], dtype={"id": str})

        # 1. baseline performance (Table 2 shape)
        perf = {f: {"selected": r["selected"], "metrics": r["metrics"], "mae_native_scale": {sp: {"mean": 3 * r["metrics"][sp]["mae"]["mean"],
                    "std": 3 * r["metrics"][sp]["mae"]["std"]} for sp in ("valid", "test")}} for f, r in records.items()}

        # 2. CMC of the concatenation baseline (CMC_SPEC)
        per = {f: {s: CM.per_sample(pred_iv[pred_iv["family"] == f], y, s) for s in seeds} for f in ("concat", "gating", "attention")}
        for f in per:
            for s in seeds:
                assert (per[f][s][0] == test_ids).all(), "prediction row order differs from the manifest test order"
        cc = per["concat"]
        cmc_q: dict[str, Any] = {}
        for c in CM.CONDITIONS:
            cmc_q[c] = {}
            for m in MODALITIES:
                raw_e = CM.estimate(cc[primary][1][c][m], boot)
                nor_e = CM.estimate(cc[primary][2][c][m], boot)
                cmc_q[c][m] = {"cmc": raw_e, "normalized": nor_e, "sign_shares": CM.sign_shares(cc[primary][1][c][m]),
                               "cmc_seeds": mean_std([float(np.mean(cc[s][1][c][m])) for s in seeds]),
                               "normalized_seeds": mean_std([float(np.nanmean(cc[s][2][c][m])) for s in seeds])}
        # prediction shift |yhat' - yhat| (CONVENTIONAL_SPEC outcome; P24 for the corruption), primary model
        pc0 = pred_iv[(pred_iv["family"] == "concat") & (pred_iv["model_seed"] == primary)]
        orig0 = pc0[pc0["condition"] == "original"].set_index("id")["pred"].loc[test_ids].to_numpy()
        for c in CM.CONDITIONS:
            for m in MODALITIES:
                cf = pc0[(pc0["condition"] == c) & (pc0["modality"] == m)].set_index("id")["pred"].loc[test_ids].to_numpy()
                cmc_q[c][m]["prediction_shift"] = CM.estimate(np.abs(cf - orig0), boot)
        cs0 = pred_cs[(pred_cs["model_seed"] == primary) & (pred_cs["split"] == "test")]
        cs_orig = cs0[cs0["severity"] == "none"].set_index("id")["pred"].loc[test_ids].to_numpy()
        cs_shift = {m: {sev: CM.estimate(np.abs(cs0[(cs0["modality"] == m) & (cs0["severity"] == sev)].set_index("id")["pred"]
                                                .loc[test_ids].to_numpy() - cs_orig), boot) for sev in SEVERITIES} for m in MODALITIES}
        cmc_diff = {m: {v: CM.paired(cc[primary][1]["proposed"][m], cc[primary][1][v][m], boot) for v in ("zero", "mean", "noise_medium", "random")}
                    for m in MODALITIES}

        # 3. attribution stability: rule R2 = the G4 rule (STABILITY_SPEC section 4)
        vecs = {c: [ST.vectors(cc[s][1][c]) for s in seeds] for c in CM.CONDITIONS}
        w_boot = ST.weights(boot, n)
        stab: dict[str, Any] = {}
        for c in CM.CONDITIONS:
            st = ST.seed_stability(vecs[c])
            q: dict[str, Any] = {"excluded_rows": int(np.isnan(st["per_row"]["agreement"]).sum())}
            for s_ in ST.STATS:
                q[s_] = CM.estimate(st["per_row"][s_], boot)
            ref = ST.population_reference(vecs[c], w_boot)
            q["population_reference"] = {"estimate": ST.population_reference(vecs[c]), "ci": ci(ref), "draws": ref}
            q["set_ranking"] = ST.set_ranking(cc[primary][2][c])
            stab[c] = q
        stab_diff = {s_: {v: ST.difference(stab["proposed"][s_], stab[v][s_]) for v in ("zero", "mean", "noise_medium", "random")}
                     for s_ in ST.STATS}
        r2 = ST.g4({v: stab_diff["agreement"][v] for v in GATE_VERSUS}, stab["proposed"]["agreement"]["ci"])
        r2_desc = {s_: ST.g4({v: stab_diff[s_][v] for v in GATE_VERSUS}, stab["proposed"][s_]["ci"], ST.CHANCE[s_]) for s_ in ("spearman", "kendall")}
        log.info("R2 (G4 rule on MOSEI): %s | PA proposed %.3f %s | deltas %s", r2, stab["proposed"]["agreement"]["estimate"],
                 stab["proposed"]["agreement"]["ci"], {v: (round(d["difference"], 3), d["result"]) for v, d in stab_diff["agreement"].items()})

        # 4. WCG of the gating and attention models against their own C (WCG_SPEC, primary comparison)
        wcg_q: dict[str, Any] = {}
        for f in ("gating", "attention"):
            wp = pd.read_csv(out_dir / "models" / f / "predictions.csv", dtype={"id": str})
            assert sha256_file(out_dir / "models" / f / "predictions.csv") == records[f]["predictions_csv"]["sha256"]
            wcg_q[f] = {}
            per_seed_means: dict[str, dict[str, list[float]]] = {}
            for s in seeds:
                w = wp[(wp["split"] == "test") & (wp["seed"] == s)].set_index("id").loc[test_ids, [f"w_{m}" for m in MODALITIES]].to_numpy()
                assert np.all((w >= 0) & (w <= 1)) and np.abs(w.sum(axis=1) - 1).max() <= 1e-5
                for c in ("zero", "mean", "noise_mild", "noise_medium", "noise_severe", "proposed", "random"):
                    cn = WG.columns(per[f][s][2][c])
                    a = ST.vectors(per[f][s][1][c])
                    rows = WG.per_row(w, cn, a)
                    rows["uniform_wcg"] = WG.uniform(cn)
                    for k, v in rows.items():
                        per_seed_means.setdefault(c, {}).setdefault(k, []).append(float(np.nanmean(v)))
                    if s == primary:
                        e = {k: CM.estimate(v, boot) for k, v in rows.items()}
                        e["wcg_minus_uniform"] = ST.difference(e["wcg"], e["uniform_wcg"])  # same rows defined in both
                        wcg_q[f][c] = e
            for c, d in per_seed_means.items():
                wcg_q[f][c]["seeds"] = {k: mean_std(v) for k, v in d.items()}
            wcg_q[f]["proposed_minus"] = {v: {k: ST.difference(wcg_q[f]["proposed"][k], wcg_q[f][v][k]) for k in WG.ALL_STATS}
                                          for v in ("zero", "mean", "noise_medium", "random")}
            log.info("%s WCG (primary): %s", f, {c: round(wcg_q[f][c]["wcg"]["estimate"], 3) for c in TABLE + REF})

        # 5. corruption sensitivity (CORRUPTION_SPEC section 6, descriptive)
        cs_test = {s: SE.per_sample(pred_cs, y, s, "test") for s in seeds}
        cs_valid = SE.per_sample(pred_cs, y, primary, "valid")
        assert all((cs_test[s][0] == test_ids).all() for s in seeds) and (cs_valid[0] == valid_ids).all()
        cs_q = {sp: {m: {sev: CM.estimate(src[1][sev][m], bt) for sev in SEVERITIES} for m in MODALITIES}
                for sp, src, bt in (("test", cs_test[primary], boot), ("valid", cs_valid, vboot))}
        for m in MODALITIES:
            for sev in SEVERITIES:
                cs_q["test"][m][sev]["seeds"] = mean_std([float(np.mean(cs_test[s][1][sev][m])) for s in seeds])
                cs_q["test"][m][sev]["share_positive"] = float((cs_test[primary][1][sev][m] > 0).mean())
                cs_q["test"][m][sev]["prediction_shift"] = cs_shift[m][sev]

        # 6. CMC against corruption sensitivity: the G5 rule, reported (not part of G6)
        A = {c: B.matrix(cc[primary][1][c]) for c in CM.CONDITIONS}
        Bm = {sev: B.matrix(cs_test[primary][1][sev]) for sev in SEVERITIES}
        corr = {c: {sev: {st_: {sc: B.correlation(A[c], Bm[sev], boot, st_, sc) for sc in B.SCOPES} for st_ in B.STATS}
                    for sev in SEVERITIES} for c in TABLE + REF + ("noise_mild", "noise_severe")}
        cdiff = {st_: {sev: {v: {sc: B.difference(corr["proposed"][sev][st_][sc], corr[v][sev][st_][sc]) for sc in B.SCOPES}
                             for v in GATE_VERSUS + REF} for sev in SEVERITIES} for st_ in B.STATS}
        g5_mosei = B.g5({sev: corr["proposed"][sev]["spearman"]["pooled"] for sev in SEVERITIES},
                        {sev: {v: cdiff["spearman"][sev][v]["pooled"] for v in GATE_VERSUS} for sev in SEVERITIES},
                        {m: {v: cdiff["spearman"]["medium"][v][m] for v in GATE_VERSUS} for m in MODALITIES})
        corr_seeds = {c: {sev: mean_std([float(B.spearman(B.scope_values(B.matrix(cc[s][1][c]), "pooled")[None],
                                                        B.scope_values(B.matrix(cs_test[s][1][sev]), "pooled")[None])[0]) for s in seeds])
                          for sev in SEVERITIES} for c in TABLE + REF}
        log.info("G5 rule on MOSEI (reported): %s | pooled rho medium %s", g5_mosei,
                 {c: round(corr[c]["medium"]["spearman"]["pooled"]["estimate"], 3) for c in TABLE + REF})

        # 7. Gate G6
        r1 = shift["r1_g1_rule"]["outcome"]
        outcome = g6(r1, r2)
        log.info("Gate G6: %s (R1 = %s, R2 = %s)", outcome, r1, r2)

        # 8. CH-SIMS cells of Table 10 (copied from P23 and P25)
        p23 = json.loads((RESULTS / "p23_weight_contribution_gap/wcg.json").read_text(encoding="utf-8"))
        p25 = json.loads((RESULTS / "p25_cmc_vs_corruption/behavioral.json").read_text(encoding="utf-8"))
        table10 = {}
        for c in TABLE + REF:
            table10[c] = {"ch_sims": {"wcg": {f: {k: p23["own_cmc"][f][c]["wcg"][k] for k in ("estimate", "ci")} for f in ("gating", "attention")},
                                      "rho": {k: p25["correlations"][c]["medium"]["spearman"]["pooled"][k] for k in ("estimate", "ci")}},
                          "mosei": {"wcg": {f: {k: wcg_q[f][c]["wcg"][k] for k in ("estimate", "ci")} for f in ("gating", "attention")},
                                    "rho": {k: corr[c]["medium"]["spearman"]["pooled"][k] for k in ("estimate", "ci")}}}

        res = {"prompt": PROMPT, "title": TITLE, "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
               "git_commit": run.meta["environment"]["git"]["commit"], "spec": "analysis/EXTERNAL_MOSEI_SPEC.md",
               "gate_criteria": "analysis/GATE_CRITERIA.md#g6-p28-does-the-phenomenon-reproduce-on-mosei-pre-registered-in-p28",
               "test_rows": n, "valid_rows": int(len(valid_ids)), "seeds": seeds, "primary_seed": primary,
               "bootstrap_resamples": resamples, "bootstrap_seed": f"derive_seed(0, 'bootstrap', '{PROMPT}')",
               "inputs": {"predictions_interventions": pi["file"], "predictions_corruption": pc["file"],
                          "candidates_csv": cand["artifacts"]["candidates.csv"], "shift_json_sha256": sha256_file(out_dir / "shift.json")},
               "baseline": perf, "candidates": cand["summary"], "probes": cand["probes"],
               "shift": {"comparisons": shift["comparisons"], "conditions": shift["conditions"], "reference": shift["reference_valid_vs_test"]},
               "cmc": strip(cmc_q), "cmc_proposed_minus": strip(cmc_diff),
               "stability": strip(stab), "stability_proposed_minus": strip(stab_diff),
               "wcg": strip(wcg_q), "corruption_sensitivity": strip(cs_q), "corruption_checks": pc["checks"],
               "behavioral": {"correlations": strip(corr), "proposed_minus": strip(cdiff), "seeds": corr_seeds},
               "gates": {"R1_g1_rule": shift["r1_g1_rule"], "R2_g4_rule": r2, "R2_descriptive": r2_desc,
                         "g5_rule_reported": g5_mosei, "G6": outcome},
               "table10": table10}
        res["figures"] = [figure(res, output_dir("figures", PROMPT, SLUG))]
        write_json(out_dir / "external_mosei.json", res)
        # long-format table of the headline numbers
        rows = []
        for c in CM.CONDITIONS:
            for m in MODALITIES:
                rows.append({"block": "shift_mmd2", "condition": c, "modality": m, "estimate": shift["conditions"][m][c]["mmd2"],
                             "ci_low": shift["conditions"][m][c]["mmd2_ci"][0], "ci_high": shift["conditions"][m][c]["mmd2_ci"][1]})
                rows.append({"block": "cmc", "condition": c, "modality": m, "estimate": cmc_q[c][m]["cmc"]["estimate"],
                             "ci_low": cmc_q[c][m]["cmc"]["ci"][0], "ci_high": cmc_q[c][m]["cmc"]["ci"][1]})
            rows.append({"block": "seed_stability_pa", "condition": c, "modality": "all", "estimate": stab[c]["agreement"]["estimate"],
                         "ci_low": stab[c]["agreement"]["ci"][0], "ci_high": stab[c]["agreement"]["ci"][1]})
        for c in corr:
            for sev in SEVERITIES:
                e = corr[c][sev]["spearman"]["pooled"]
                rows.append({"block": f"cmc_cs_spearman_{sev}", "condition": c, "modality": "pooled", "estimate": e["estimate"],
                             "ci_low": e["ci"][0], "ci_high": e["ci"][1]})
        for f in ("gating", "attention"):
            for c in TABLE + REF:
                e = wcg_q[f][c]["wcg"]
                rows.append({"block": f"wcg_{f}", "condition": c, "modality": "all", "estimate": e["estimate"], "ci_low": e["ci"][0], "ci_high": e["ci"][1]})
        pd.DataFrame(rows).to_csv(out_dir / "external_mosei_table.csv", index=False, lineterminator="\n", float_format="%.6f")
        write_report(out_dir / "report.md", res)
    return 0


def _ci(e: dict[str, Any], d: int = 3, sign: bool = False) -> str:
    f = f"{{:{'+' if sign else ''}.{d}f}}"
    return f"{f.format(e['estimate'])} [{f.format(e['ci'][0])}, {f.format(e['ci'][1])}]"


def _diff(e: dict[str, Any], d: int = 3) -> str:
    res = {"lower": "lower", "higher": "higher"}.get(e.get("result", ""), "n.s.")
    return f"{e['difference']:+.{d}f} [{e['ci'][0]:+.{d}f}, {e['ci'][1]:+.{d}f}] {res}"


def write_report(path, res: dict[str, Any]) -> None:
    g = res["gates"]
    L = [f"# {PROMPT} — {TITLE}: report", "",
         f"The CH-SIMS core evaluation repeated on CMU-MOSEI with the frozen method (`{res['spec']}`). "
         f"{res['test_rows']:,} test rows, {res['valid_rows']:,} validation rows, primary model seed {res['primary_seed']}, "
         f"{res['bootstrap_resamples']} paired bootstrap resamples ({res['bootstrap_seed']}). Run `{res['run_dir']}`, commit "
         f"`{(res['git_commit'] or '')[:12]}`.", "",
         "MOSEI-specific handling, all fixed before any MOSEI result (EXTERNAL_MOSEI_SPEC §0): labels divided by 3; the multimodal "
         "label M in place of the missing unimodal labels in the candidate rule; models trained on MOSEI with the frozen grid "
         "protocol; visual pooled over the released `vision_lengths` (which stop at the first failed-tracking frame in ~19% of rows).", "",
         "## Gate G6", "",
         f"- **R1, the G1 rule on MOSEI:** {g['R1_g1_rule']['outcome']} ({g['R1_g1_rule']['primary_lower_count']} of 9 primary MMD² "
         f"differences significantly lower, {g['R1_g1_rule']['primary_higher_count']} significantly higher; secondary k-NN condition "
         f"{'met' if g['R1_g1_rule']['secondary_not_significantly_higher'] else 'not met'}).",
         f"- **R2, the G4 rule on MOSEI:** {g['R2_g4_rule']} (Spearman version {g['R2_descriptive']['spearman']}, Kendall version "
         f"{g['R2_descriptive']['kendall']}, descriptive).",
         f"- **G6: {g['G6']}.**", f"- Reported, not part of G6: the G5 rule on MOSEI gives **{g['g5_rule_reported']}**.", "",
         "## Table 10 — External validation", "",
         "| Method | CH-SIMS WCG (gating · attention) | CH-SIMS CMC–Corruption ρ | MOSEI WCG (gating · attention) | MOSEI CMC–Corruption ρ |",
         "|---|---|---|---|---|"]
    for c in TABLE + REF:
        t = res["table10"][c]
        L.append(f"| {LABEL[c]} | {_ci(t['ch_sims']['wcg']['gating'])} · {_ci(t['ch_sims']['wcg']['attention'])} | "
                 f"{_ci(t['ch_sims']['rho'], sign=True)} | {_ci(t['mosei']['wcg']['gating'])} · {_ci(t['mosei']['wcg']['attention'])} | "
                 f"{_ci(t['mosei']['rho'], sign=True)} |")
    L += ["", "WCG: mean over test rows of (1/3) Σ_m |w_m − C_m|, primary model, each model against its own normalized CMC. "
          "ρ: pooled Spearman between CMC and corruption sensitivity over the (row, modality) pairs at the medium severity.", "",
          "## Baseline performance on MOSEI (5 seeds; test evaluated once, after selection on validation)", "",
          "| Model | Selected (validation) | Test MAE (labels / 3) | Test MAE (native scale) | Pearson r | Acc-2 | F1 |", "|---|---|---|---|---|---|---|"]
    for f, b in res["baseline"].items():
        t, s = b["metrics"]["test"], b["selected"]
        L.append(f"| {f} | H {s['hidden']}, p {s['dropout']}, lr {s['lr']} | {t['mae']['mean']:.4f} ± {t['mae']['std']:.4f} | "
                 f"{b['mae_native_scale']['test']['mean']:.4f} ± {b['mae_native_scale']['test']['std']:.4f} | "
                 f"{t['pearson']['mean']:.4f} ± {t['pearson']['std']:.4f} | {t['acc2']['mean']:.4f} ± {t['acc2']['std']:.4f} | "
                 f"{t['f1']['mean']:.4f} ± {t['f1']['std']:.4f} |")
    L += ["", "Acc-2 uses the study's CH-SIMS convention ([−1, 0] vs (0, 1]), not the MOSEI-literature convention.", "",
          "## Proposed candidates (frozen P14 rule with M as every modality's attribute)", "",
          "| Modality | Split | Stage mix | Weak match | Median distance (random) | Distinct candidates (max reuse) | Probe α, validation r |",
          "|---|---|---|---|---|---|---|"]
    for m, by in res["candidates"].items():
        for sp, s in by.items():
            mix = ", ".join(f"{k.split('_')[0]} {v:.2f}" for k, v in sorted(s["stage_share"].items()))
            L.append(f"| {m} | {sp} | {mix} | {s['weak_match_share']:.2f} | {s['distance_median']:.2f} ({s['random_distance_median']:.2f}) | "
                     f"{s['distinct_candidates']} ({s['max_reuse']}) | {res['probes'][m]['alpha']}, {res['probes'][m]['valid_pearson']:.3f} |")
    L += ["", "## Distribution shift (Table 4 structure; R1)", "",
          "| Modality | Condition | MMD² [95% CI] | k-NN shift [95% CI] |", "|---|---|---|---|"]
    for m in MODALITIES:
        for c in CM.CONDITIONS:
            q = res["shift"]["conditions"][m][c]
            L.append(f"| {m} | {LABEL[c]} | {q['mmd2']:.4f} [{q['mmd2_ci'][0]:.4f}, {q['mmd2_ci'][1]:.4f}] | "
                     f"{q['knn_shift']:+.3f} [{q['knn_ci'][0]:+.3f}, {q['knn_ci'][1]:+.3f}] |")
        r = res["shift"]["reference"][m]
        L.append(f"| {m} | *validation vs test (natural)* | {r['mmd2']:.4f} [{r['mmd2_ci'][0]:.4f}, {r['mmd2_ci'][1]:.4f}] | "
                 f"{r['knn_shift']:+.3f} [{r['knn_ci'][0]:+.3f}, {r['knn_ci'][1]:+.3f}] |")
    L += ["", "| Modality | Proposed − | ΔMMD² [95% CI] | Δk-NN [95% CI] (in G1 secondary?) |", "|---|---|---|---|"]
    for m in MODALITIES:
        for r in res["shift"]["comparisons"][m]:
            L.append(f"| {m} | {LABEL[r['versus']]} | {r['delta_mmd2']:+.4f} [{r['delta_mmd2_ci'][0]:+.4f}, {r['delta_mmd2_ci'][1]:+.4f}] "
                     f"{r['mmd2_result']} | {r['delta_knn']:+.3f} [{r['delta_knn_ci'][0]:+.3f}, {r['delta_knn_ci'][1]:+.3f}] {r['knn_result']} "
                     f"({'yes' if r['secondary_in_gate'] else 'no'}) |")
    L += ["", "## Counterfactual contribution estimates (Table 7 structure)", "",
          "| Condition | CMC text | CMC audio | CMC visual | C text | C audio | C visual |", "|---|---|---|---|---|---|---|"]
    for c in CM.CONDITIONS:
        q = res["cmc"][c]
        L.append(f"| {LABEL[c]} | " + " | ".join(_ci(q[m]["cmc"], sign=True) for m in MODALITIES) + " | "
                 + " | ".join(_ci(q[m]["normalized"]) for m in MODALITIES) + " |")
    L += ["", "Primary model, mean over test rows [95% CI]. 5-seed mean ± std in `external_mosei.json` (`cmc.*.cmc_seeds`).", "",
          "| Condition | Prediction shift text | audio | visual |", "|---|---|---|---|"]
    for c in CM.CONDITIONS:
        L.append(f"| {LABEL[c]} | " + " | ".join(_ci(res["cmc"][c][m]["prediction_shift"], 4) for m in MODALITIES) + " |")
    L += ["",
          "## Attribution stability (Table 8 structure; R2)", "",
          "| Condition | Pairwise agreement | Spearman | Kendall | Set ranking (mean C) |", "|---|---|---|---|---|"]
    for c in CM.CONDITIONS:
        q = res["stability"][c]
        L.append(f"| {LABEL[c]} | {_ci(q['agreement'])} | {_ci(q['spearman'], sign=True)} | {_ci(q['kendall'], sign=True)} | {q['set_ranking']} |")
    L += ["", "| Proposed − | Pairwise agreement | Spearman | Kendall |", "|---|---|---|---|"]
    for v in ("zero", "mean", "noise_medium", "random"):
        L.append(f"| {LABEL[v]} | " + " | ".join(_diff(res["stability_proposed_minus"][s_][v]) for s_ in ("agreement", "spearman", "kendall")) + " |")
    L += ["", "## Weight–Contribution Gap (Supplementary S3 structure)", "",
          "| Model | Condition | WCG ↓ | Equal-weight WCG | Spearman | Kendall | Pairwise agreement |", "|---|---|---|---|---|---|---|"]
    for f in ("gating", "attention"):
        for c in TABLE + REF:
            q = res["wcg"][f][c]
            L.append(f"| {f} | {LABEL[c]} | {_ci(q['wcg'])} | {_ci(q['uniform_wcg'])} | {_ci(q['spearman'], sign=True)} | "
                     f"{_ci(q['kendall'], sign=True)} | {_ci(q['agreement'])} |")
    L += ["", "## Controlled corruption (temporal occlusion; primary model)", "",
          "| Split | Modality | CS mild | CS medium | CS severe |", "|---|---|---|---|---|"]
    for sp in ("test", "valid"):
        for m in MODALITIES:
            q = res["corruption_sensitivity"][sp][m]
            L.append(f"| {sp} | {m} | " + " | ".join(_ci(q[s], 4, sign=True) for s in SEVERITIES) + " |")
    L += ["", "| Modality (test) | Prediction shift mild | medium | severe |", "|---|---|---|---|"]
    for m in MODALITIES:
        L.append(f"| {m} | " + " | ".join(_ci(res["corruption_sensitivity"]["test"][m][s]["prediction_shift"], 4) for s in SEVERITIES) + " |")
    ck = res["corruption_checks"]
    L += ["", f"Checks: C1 re-encoded text max |difference| {ck['C1_max_abs_diff']:.2e} (tolerance {ck['C1_tol']}); C2 re-pooled "
          f"audio/visual exact: {ck['C2_exact']}; C4 nested blocks: {ck['C4_nested']}.", "",
          "## CMC against corruption sensitivity (Table 9 structure; the G5 rule, reported)", "",
          "| Condition | ρ mild | ρ medium | ρ severe |", "|---|---|---|---|"]
    for c in TABLE + REF + ("noise_mild", "noise_severe"):
        L.append(f"| {LABEL[c]} | " + " | ".join(_ci(res["behavioral"]["correlations"][c][s]["spearman"]["pooled"], sign=True) for s in SEVERITIES) + " |")
    L += ["", "| Severity | Proposed − Zero | Proposed − Mean | Proposed − Noise (medium) | Proposed − Random |", "|---|---|---|---|---|"]
    for s in SEVERITIES:
        L.append(f"| {s} | " + " | ".join(_diff(res["behavioral"]["proposed_minus"]["spearman"][s][v]["pooled"]) for v in GATE_VERSUS + REF) + " |")
    L += ["", "## Files", "",
          "- `external_mosei.json` (every estimate and CI), `external_mosei_table.csv` (long format), `shift.json`, `candidates.csv` / "
          "`candidates.json`, `selection_probes.json`, `predictions_interventions.csv.gz`, `predictions_corruption.csv.gz`, "
          "`corruption_blocks.csv`, `models/<family>/` (records, checkpoints, ids-and-predictions files), `audit.json`, "
          "`clip_manifest.csv`, `clip_durations.json`, `features.json`",
          "- Figure: `figures/p28_external_mosei/chsims_vs_mosei.png`", "",
          "Wording (SR4): counterfactual contribution estimates and agreement diagnostics, not causal effects."]
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(L) + "\n")


COLORS = {"zero": "#2a78d6", "mean": "#eb6834", "noise_medium": "#1baf7a", "proposed": "#eda100", "random": "#e87ba4"}  # P16 slots
INK, INK_2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
SHORT = {"zero": "Zero", "mean": "Mean", "noise_medium": "Noise (medium)", "proposed": "Proposed", "random": "Random (ref.)"}


def _axes(ax) -> None:
    ax.set_facecolor(SURFACE)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(colors=MUTED, labelsize=8, length=0)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def figure(res: dict[str, Any], fig_dir) -> str:
    """CH-SIMS against MOSEI on the three measures the paper reports per dataset: distribution shift (MMD^2, the G1
    statistic), seed stability (pairwise ranking agreement, the G4 statistic) and the CMC-corruption correlation (pooled
    Spearman at the medium severity, the G5 statistic). Hollow = CH-SIMS, filled = MOSEI; 95% CIs."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    p16 = json.loads((RESULTS / "p16_compare_distribution_shift/shift.json").read_text(encoding="utf-8"))
    p20 = json.loads((RESULTS / "p20_attribution_stability/stability.json").read_text(encoding="utf-8"))
    p25 = json.loads((RESULTS / "p25_cmc_vs_corruption/behavioral.json").read_text(encoding="utf-8"))
    sims_shift = {(r["modality"], r["condition"]): r for r in p16["rows"]}
    conds = TABLE + REF
    fig, axes = plt.subplots(1, 3, figsize=(15, 7.2), facecolor=SURFACE, gridspec_kw={"width_ratios": [1.5, 1, 1]})

    def pair(ax, yy, c, sims, mosei):
        for (e, lo, hi), filled, dy in ((sims, False, 0.17), (mosei, True, -0.17)):
            ax.hlines(yy + dy, lo, hi, color=COLORS[c], linewidth=2.0, zorder=3)
            ax.plot(e, yy + dy, marker="o", markersize=8, markerfacecolor=COLORS[c] if filled else SURFACE,
                    markeredgecolor=COLORS[c], markeredgewidth=2.0, linestyle="none", zorder=4)

    ax = axes[0]
    _axes(ax)
    ticks, labels, yy = [], [], 0
    for m in MODALITIES:
        for c in conds:
            r = sims_shift[(m, c)]
            q = res["shift"]["conditions"][m][c]
            pair(ax, -yy, c, (r["mmd2"], *r["mmd2_ci"]), (q["mmd2"], *q["mmd2_ci"]))
            ticks.append(-yy)
            labels.append(f"{m.capitalize()} · {SHORT[c]}")
            yy += 1
        yy += 0.6
    ax.set_yticks(ticks, labels, fontsize=8, color=INK_2)
    ax.set_xlabel("MMD² between original and intervened test representations (lower = closer)", color=INK_2, fontsize=9)
    ax.set_title("Distribution shift (G1 statistic)", color=INK, fontsize=10, loc="left")

    for ax, title, xlabel, ref_x, get in (
            (axes[1], "Seed stability of modality rankings (G4 statistic)", "Pairwise ranking agreement over 5 seed models", 0.5,
             lambda c: ((p20["seed_stability"][c]["agreement"]["estimate"], *p20["seed_stability"][c]["agreement"]["ci"]),
                        (res["stability"][c]["agreement"]["estimate"], *res["stability"][c]["agreement"]["ci"]))),
            (axes[2], "CMC vs corruption sensitivity (G5 statistic)", "Pooled Spearman ρ, medium severity", 0.0,
             lambda c: ((p25["correlations"][c]["medium"]["spearman"]["pooled"]["estimate"], *p25["correlations"][c]["medium"]["spearman"]["pooled"]["ci"]),
                        (res["behavioral"]["correlations"][c]["medium"]["spearman"]["pooled"]["estimate"],
                         *res["behavioral"]["correlations"][c]["medium"]["spearman"]["pooled"]["ci"])))):
        _axes(ax)
        for k, c in enumerate(conds):
            sims, mosei = get(c)
            pair(ax, -k, c, sims, mosei)
        ax.axvline(ref_x, color=MUTED, linewidth=1.0, linestyle=(0, (3, 3)), zorder=1)
        ax.set_yticks([-k for k in range(len(conds))], [SHORT[c] for c in conds], fontsize=8, color=INK_2)
        ax.set_xlabel(xlabel + (" (dashed = chance 0.5)" if ref_x else " (dashed = 0)"), color=INK_2, fontsize=9)
        ax.set_title(title, color=INK, fontsize=10, loc="left")
    handles = [Line2D([], [], marker="o", linestyle="none", markersize=8, markerfacecolor=SURFACE, markeredgecolor=INK_2,
                      markeredgewidth=2, label="CH-SIMS (457 test rows)"),
               Line2D([], [], marker="o", linestyle="none", markersize=8, markerfacecolor=INK_2, markeredgecolor=INK_2,
                      label=f"CMU-MOSEI ({res['test_rows']:,} test rows)"),
               Line2D([], [], color=INK_2, linewidth=2, label="95% bootstrap CI")]
    fig.legend(handles=handles, loc="upper right", frameon=False, fontsize=9, labelcolor=INK_2, ncol=3, bbox_to_anchor=(0.99, 0.965))
    fig.suptitle("External validation: the CH-SIMS evaluation repeated on CMU-MOSEI with the frozen method", x=0.01, y=0.985,
                 ha="left", color=INK, fontsize=12)
    fig.text(0.01, 0.012, "Each intervention replaces one modality's pooled representation of a test sample. Hollow markers: CH-SIMS "
             "(P16, P20, P25); filled: MOSEI (P28). MOSEI uses its own trained models and the multimodal label in place of the "
             "missing unimodal labels.\nNoise = medium severity. Random = a random training sample (reference). CIs: 1,000 "
             "bootstrap resamples of test rows (cluster bootstrap by row for ρ).", color=MUTED, fontsize=7.5, ha="left")
    fig.tight_layout(rect=(0, 0.05, 1, 0.93))
    path = fig_dir / "chsims_vs_mosei.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return path.relative_to(PROJECT_ROOT).as_posix()


if __name__ == "__main__":
    sys.exit(main())
