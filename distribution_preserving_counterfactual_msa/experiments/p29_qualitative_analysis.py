"""P29: qualitative analysis with the predefined selection criteria of analysis/QUALITATIVE_SELECTION_SPEC.md
(pre-registered in commit 7f24c6f before any example was selected).

- Units: the 457 usable CH-SIMS test rows x target modality (C1-C4), or the test rows (C5), under the proposed P14
  replacement (unchanged, SR3). Every per-unit score is recomputed with the owning prompt's function and checksummed
  inputs, and must reproduce that prompt's recorded mean:
    C1 success   P17 sign flip and target change > each non-target drift (CH-SIMS unimodal labels, semantic supervision)
    C2 CMC       P19 frozen primary model, L(y, yhat_CF,m) - L(y, yhat)
    C3 shift     P16 per-sample k-NN distance change d_5(z_m(c)) - d_5(z_m(x)) (own training row left out)
    C4 leakage   P18 frozen probes, mean over k != m of |p_{m->k}(z_m(c)) - p_{m->k}(z_m(x))|
    C5 WCG       P23 learned weights vs own-model normalized CMC, gating and attention primary models
- Selection: top / bottom decile tails (C1: classes) per stratum, 3 units drawn at random per (stratum, pole) with
  derive_seed(0, "P29", category, stratum, pole) (analysis/qualitative.py). No example is dropped, swapped or re-drawn.
- Two versions (supervisor decision 4): main = C2, C3, C5 without RQ2 quantities; all-RQ = C1-C5 (results/.../all_rq/).
- Nothing is estimated, tested or tuned. Labels and transcripts are never committed: a git-ignored companion in
  data/processed/p29_qualitative_analysis/ holds them for a human reader, and the full score pools with their SHA-256.

    .venv/Scripts/python -m experiments.p29_qualitative_analysis
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from analysis import qualitative as Q
from analysis.cmc import MODALITIES, PREDICTIONS, loss, per_sample
from analysis.leakage import fit_probes
from analysis.leakage import per_row as leakage_rows
from analysis.reuse import cutoff, highly_reused
from analysis.semantic import per_row as semantic_rows
from analysis.shift import TrainNeighbours
from analysis.wcg import columns, wcg
from common import ch_sims
from common import features as F
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from experiments.p14_spec_evidence import ALPHAS
from interventions.conventional import gaussian_noise, mean_replace, zero_mask

PROMPT, SLUG, TITLE = "P29", "qualitative_analysis", "Qualitative analysis"
RESULTS = PROJECT_ROOT / "results"
SPEC, PREREG_COMMIT = "analysis/QUALITATIVE_SELECTION_SPEC.md", "7f24c6f666fac21de28eee42113f6b6d4c8b159c"
COMPANION = PROJECT_ROOT / "data/processed/p29_qualitative_analysis"
SHOWN = ("proposed", "zero", "mean", "noise_medium", "random")
FAMILIES = ("gating", "attention")
WSRC = {"gating": "p21_gating_model", "attention": "p22_attention_model"}
WCOLS = [f"w_{m}" for m in MODALITIES]
SHORT = {"text": "T", "audio": "A", "visual": "V", "gating": "GAT", "attention": "ATT"}
NAME = {"text": "Text", "audio": "Audio", "visual": "Visual", "gating": "Gating", "attention": "Attention"}
POLE_LETTER = {"high": "H", "low": "L", "successful": "S", "unsuccessful": "U"}
# key -> code, title, unit kind, strata, poles, score column (per stratum for rows), versions
CATEGORIES: dict[str, dict[str, Any]] = {
    "success": {"code": "SUC", "title": "Successful / unsuccessful intervention", "kind": "unit", "strata": MODALITIES,
                "poles": ("successful", "unsuccessful"), "score": "success", "score_label": "success"},
    "cmc": {"code": "CMC", "title": "High / low CMC", "kind": "unit", "strata": MODALITIES, "poles": ("high", "low"),
            "score": "cmc_proposed", "score_label": "CMC"},
    "shift": {"code": "SHF", "title": "High / low distribution shift", "kind": "unit", "strata": MODALITIES,
              "poles": ("high", "low"), "score": "shift_proposed", "score_label": "Δd₅"},
    "leakage": {"code": "LEK", "title": "High / low cross-modal leakage", "kind": "unit", "strata": MODALITIES,
                "poles": ("high", "low"), "score": "leakage_mean_proposed", "score_label": "leakage"},
    "wcg": {"code": "WCG", "title": "High / low weight–contribution disagreement", "kind": "row", "strata": FAMILIES,
            "poles": ("high", "low"), "score": "wcg_{stratum}", "score_label": "WCG"},
}
VERSIONS = {"main": ("cmc", "shift", "wcg"), "all_rq": ("success", "cmc", "shift", "leakage", "wcg")}
VERSION_TITLE = {"main": "main version (RQ1, RQ3, RQ4)", "all_rq": "all-RQ version (RQ1–RQ4)"}
RQ2_PREFIXES = ("flip", "target_change", "drift_", "success", "leakage_", "probe_target_change", "pct_leakage")
TOL = 1e-9
PROPOSED, MODEL_COLOR = "#eda100", {"gating": "#008300", "attention": "#4a3aa7"}   # P16 proposed slot; P21/P22 slots
INK, INK_2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"


def is_rq2(col: str) -> bool:
    return col.startswith(RQ2_PREFIXES)


def sha_check(path: Path, expected: str, what: str) -> str:
    actual = ch_sims.sha256_file(path)
    assert actual == expected, f"{what}: sha256 {actual} != recorded {expected}"
    return actual


def close(values: np.ndarray, b: float, what: str, checks: list[dict[str, Any]]) -> None:
    """The float64 mean of per-row values (the owners' convention) must reproduce the owner's recorded mean."""
    a = float(np.nanmean(np.asarray(values, dtype=np.float64)))
    d = abs(a - float(b))
    assert d <= TOL, f"{what}: {a} != {b} (|d| = {d})"
    checks.append({"check": what, "recomputed": float(a), "recorded": float(b), "abs_diff": d})


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: {TITLE}"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "qualitative", config) as run:
        log = run.logger
        results_dir = output_dir("results", PROMPT, SLUG)
        checks: list[dict[str, Any]] = []
        inputs: dict[str, Any] = {}

        manifest = F.load_manifest()
        masks = {s: F.usable(manifest, s) for s in ("train", "valid", "test")}
        ids_all = manifest["id"].to_numpy()
        row_of = pd.Series(np.arange(len(manifest)), index=manifest["id"])
        test_rows, train_rows = np.flatnonzero(masks["test"]), np.flatnonzero(masks["train"])
        ids = ids_all[test_rows]
        n = len(ids)
        pos_in_train = pd.Series(np.arange(len(train_rows)), index=train_rows)
        raw, z_stored, stats = F.load_pooled("raw"), F.load_pooled("z"), F.load_normalization()
        labels = F.load_labels(manifest)
        lab = {k: labels[k].to_numpy(dtype=np.float64) for k in ("T", "A", "V")}
        y_by_id = pd.Series(labels["M"].to_numpy(dtype=np.float64), index=manifest["id"])
        r_test = {m: raw[m][test_rows] for m in MODALITIES}

        # frozen inputs (spec section 8)
        p11 = json.loads((RESULTS / "p11_mean_replacement/results.json").read_text(encoding="utf-8"))["metadata"]["train_means"]
        inputs["train_means"] = {"path": p11["path"], "sha256": sha_check(PROJECT_ROOT / p11["path"], p11["sha256"], "train_means.json")}
        means = json.loads((PROJECT_ROOT / p11["path"]).read_text(encoding="utf-8"))
        p14 = json.loads((RESULTS / "p14_candidate_replacements/candidates.json").read_text(encoding="utf-8"))
        cand_path = RESULTS / "p14_candidate_replacements/candidates.csv"
        inputs["candidates"] = {"path": "results/p14_candidate_replacements/candidates.csv",
                                "sha256": sha_check(cand_path, p14["artifacts"]["candidates.csv"]["sha256"], "candidates.csv")}
        cand = pd.read_csv(cand_path, dtype={"id": str, "candidate_id": str, "random_candidate_id": str})
        prereg_tau = json.loads((RESULTS / "p16_compare_distribution_shift/reuse_cutoff.json").read_text(encoding="utf-8"))["tau"]
        tau = cutoff(cand[cand["split"].isin(["train", "valid"])])
        assert tau == prereg_tau, "reuse cut-off differs from P16's pre-registered value"
        high_reuse = highly_reused(cand, tau)
        test_cand = cand[cand["split"] == "test"]

        # C2: CMC of the frozen baseline (P19), every seed, from the stored predictions
        p19 = json.loads((RESULTS / "p19_compute_cmc/cmc.json").read_text(encoding="utf-8"))
        inputs["p19_predictions"] = {"path": p19["predictions"]["path"],
                                     "sha256": sha_check(PREDICTIONS, p19["predictions"]["sha256"], "P19 predictions.csv")}
        primary, seeds = int(p19["primary_seed"]), [int(s) for s in p19["seeds"]]
        pred19 = pd.read_csv(PREDICTIONS, dtype={"id": str})
        cmc_by_seed = {}
        for s in seeds:
            sid, c, _ = per_sample(pred19, y_by_id, s)
            assert (sid == ids).all(), "P19 row order differs from the manifest's test rows"
            cmc_by_seed[s] = c
        cmc0 = cmc_by_seed[primary]
        for c in SHOWN:
            for m in MODALITIES:
                close(cmc0[c][m], p19["primary"][c][m]["cmc"]["estimate"], f"P19 mean CMC {c} {m}", checks)
        p0 = pred19[pred19["model_seed"] == primary]
        pred_orig = p0[p0["condition"] == "original"].set_index("id")["pred"].loc[ids].to_numpy()
        y_test = y_by_id.loc[ids].to_numpy()

        # C3 / C4 / C1 per target modality; C4 probes refitted with P18's function and compared with its frozen record
        probes, info = fit_probes(z_stored, lab, train_rows, np.flatnonzero(masks["valid"]), ALPHAS)
        saved = json.loads((RESULTS / "p18_cross_modal_leakage/leakage_probes.json").read_text(encoding="utf-8"))
        for (m, k), p in probes.items():
            rec = saved[f"{m}->{k}"]
            assert info[m, k]["alpha"] == rec["alpha"] and np.allclose(p.coef_, rec["coef"], rtol=1e-6, atol=1e-9) and \
                abs(p.intercept_ - rec["intercept"]) < 1e-9, f"probe {m}->{k} differs from P18's leakage_probes.json"
        inputs["p18_probes"] = {"path": "results/p18_cross_modal_leakage/leakage_probes.json",
                                "sha256": ch_sims.sha256_file(RESULTS / "p18_cross_modal_leakage/leakage_probes.json"),
                                "refit_equal": True}
        p16 = json.loads((RESULTS / "p16_compare_distribution_shift/shift.json").read_text(encoding="utf-8"))
        p16_rows = {(r["modality"], r["condition"]): r for r in p16["rows"]}
        p17 = json.loads((RESULTS / "p17_semantic_minimality/semantic.json").read_text(encoding="utf-8"))
        p18 = json.loads((RESULTS / "p18_cross_modal_leakage/leakage.json").read_text(encoding="utf-8"))

        unit_frames = []
        for m in MODALITIES:
            cm = test_cand[test_cand["modality"] == m].set_index("id").loc[ids]
            assert len(cm) == n and cm["candidate_id"].notna().all() and cm["random_candidate_id"].notna().all()
            c_rows, rand_rows = row_of.loc[cm["candidate_id"]].to_numpy(), row_of.loc[cm["random_candidate_id"]].to_numpy()
            assert masks["train"][c_rows].all() and masks["train"][rand_rows].all(), "candidates must be usable training rows"
            hr = high_reuse.loc[test_cand[test_cand["modality"] == m].index].set_axis(test_cand[test_cand["modality"] == m]["id"]).loc[ids]

            nbrs = TrainNeighbours(F.normalize(m, raw[m][train_rows], stats))
            x = F.normalize(m, r_test[m], stats)
            ys = {"proposed": (F.normalize(m, raw[m][c_rows], stats), pos_in_train.loc[c_rows].to_numpy()),
                  "random": (F.normalize(m, raw[m][rand_rows], stats), pos_in_train.loc[rand_rows].to_numpy()),
                  "zero": (F.normalize(m, zero_mask(r_test, m)[m], stats), None),
                  "mean": (F.normalize(m, mean_replace(r_test, m, np.asarray(means[m]))[m], stats), None),
                  "noise_medium": (F.normalize(m, gaussian_noise(r_test, m, stats[m][1], "medium")[m], stats), None)}
            dx = nbrs.distance(x)
            d5 = {c: nbrs.distance(y, own) for c, (y, own) in ys.items()}
            lk = {c: leakage_rows(probes, m, x, y) for c, (y, _) in ys.items()}
            lx = {k: lab[k][test_rows] for k in ("T", "A", "V")}
            sem = {c: semantic_rows(lx, {k: lab[k][r] for k in ("T", "A", "V")}, m)
                   for c, r in (("proposed", c_rows), ("random", rand_rows))}
            ok, reason = Q.success(sem["proposed"]["flip"], sem["proposed"]["target_change"], sem["proposed"]["drift"])
            ok_r, _ = Q.success(sem["random"]["flip"], sem["random"]["target_change"], sem["random"]["drift"])

            for c in SHOWN:
                close(d5[c] - dx, p16_rows[(m, c)]["knn_shift"], f"P16 mean k-NN shift {c} {m}", checks)
                for k, v in lk[c]["leakage"].items():
                    close(v, p18["main"][m][c]["leakage"][k]["estimate"], f"P18 mean leakage {c} {m}->{k}", checks)
            for c in ("proposed", "random"):
                ref = p17["main"][m][c]
                close(sem[c]["target_change"], ref["target_change"]["estimate"], f"P17 target change {c} {m}", checks)
                for k, v in sem[c]["drift"].items():
                    close(v, ref["drift"][k]["estimate"], f"P17 drift {c} {m}->{k}", checks)
                close(sem[c]["flip"], ref["flip_rate"]["estimate"], f"P17 flip rate {c} {m}", checks)

            cf = p0[(p0["condition"] == "proposed") & (p0["modality"] == m)].set_index("id")["pred"].loc[ids].to_numpy()
            seed_cmc = np.column_stack([cmc_by_seed[s]["proposed"][m] for s in seeds])
            assert cm["same_video"].dtype == bool and cm["weak_match"].dtype == bool, "flag columns must be read as booleans"
            u = pd.DataFrame({
                "id": ids, "modality": m, "candidate_id": cm["candidate_id"].to_numpy(),
                "random_candidate_id": cm["random_candidate_id"].to_numpy(), "stage": cm["stage"].to_numpy(),
                "same_video": cm["same_video"].astype(bool).to_numpy(), "matching_score": cm["matching_score"].to_numpy(),
                "weak_match": cm["weak_match"].astype(bool).to_numpy(), "n_eligible": cm["n_eligible"].to_numpy(),
                "highly_reused": hr.to_numpy(dtype=bool),
                "pred_original": pred_orig, "pred_cf": cf, "loss_original": loss(pred_orig, y_test), "loss_cf": loss(cf, y_test),
                **{f"cmc_{c}": cmc0[c][m] for c in SHOWN},
                "cmc_proposed_seed_mean": seed_cmc.mean(axis=1), "cmc_proposed_seed_sd": seed_cmc.std(axis=1, ddof=1),
                "d5_original": dx, "d5_candidate": d5["proposed"], **{f"shift_{c}": d5[c] - dx for c in SHOWN},
                "flip": sem["proposed"]["flip"], "target_change": sem["proposed"]["target_change"],
                **{f"drift_into_{k}": sem["proposed"]["drift"].get(k, np.full(n, np.nan)) for k in MODALITIES},
                "success": ok, "success_reason": reason, "success_random": ok_r,
                "target_change_random": sem["random"]["target_change"],
                **{f"leakage_into_{k}": lk["proposed"]["leakage"].get(k, np.full(n, np.nan)) for k in MODALITIES},
                **{f"leakage_mean_{c}": np.mean(list(lk[c]["leakage"].values()), axis=0) for c in SHOWN},
                "probe_target_change": lk["proposed"]["target_change"],
            })
            assert np.allclose(u["cmc_proposed"], u["loss_cf"] - u["loss_original"], atol=1e-12)
            for col in ("cmc_proposed", "shift_proposed", "leakage_mean_proposed"):
                u[f"pct_{col}"] = Q.percentile(u[col].to_numpy())
            unit_frames.append(u)
            log.info("%-6s units built: %d successful of %d (P17 flip rate %.3f)", m, int(ok.sum()), n, np.mean(sem["proposed"]["flip"]))
        units = pd.concat(unit_frames, ignore_index=True)

        # C5: WCG of the gating / attention primary models (P23), own CMC, proposed intervention
        p23 = json.loads((RESULTS / "p23_weight_contribution_gap/wcg.json").read_text(encoding="utf-8"))
        p23_pred = PROJECT_ROOT / p23["predictions"]["path"]
        inputs["p23_predictions"] = {"path": p23["predictions"]["path"],
                                     "sha256": sha_check(p23_pred, p23["predictions"]["sha256"], "P23 predictions.csv")}
        assert int(p23["primary_seed"]) == primary
        stored = pd.read_csv(p23_pred, dtype={"id": str})
        rows = pd.DataFrame({"id": ids})
        for f in FAMILIES:
            entry = json.loads((RESULTS / WSRC[f] / "results.json").read_text(encoding="utf-8"))["weights_csv"]
            inputs[f"{f}_weights"] = {"path": entry["path"],
                                      "sha256": sha_check(PROJECT_ROOT / entry["path"], entry["sha256"], f"{f} weights.csv")}
            wdf = pd.read_csv(PROJECT_ROOT / entry["path"], dtype={"id": str})
            w = wdf[(wdf["split"] == "test") & (wdf["seed"] == primary)].set_index("id").loc[ids, WCOLS].to_numpy(dtype=np.float64)
            fid, own_cmc, own_norm = per_sample(stored[stored["model"] == f].drop(columns="model"), y_by_id, primary)
            assert (fid == ids).all()
            g = wcg(w, columns(own_norm["proposed"]))
            close(g, p23["own_cmc"][f]["proposed"]["wcg"]["estimate"], f"P23 mean WCG proposed {f}", checks)
            rows[f"wcg_{f}"] = g
            for j, m in enumerate(MODALITIES):
                rows[f"w_{f}_{m}"] = w[:, j]
                rows[f"C_{f}_{m}"] = own_norm["proposed"][m]
                rows[f"owncmc_{f}_{m}"] = own_cmc["proposed"][m]
            rows[f"pct_wcg_{f}"] = Q.percentile(g)
        log.info("checks: %d recomputed means reproduce their owners (max |d| %.1e)", len(checks), max(c["abs_diff"] for c in checks))

        # selection (spec sections 3-4): pools, tails / classes, draws
        pools: dict[str, dict[str, Any]] = {}
        examples: list[dict[str, Any]] = []
        for cat, spec in CATEGORIES.items():
            pools[cat] = {}
            for stratum in spec["strata"]:
                if spec["kind"] == "unit":
                    pool = units[units["modality"] == stratum].set_index("id")
                    score_col = spec["score"]
                else:
                    pool = rows.set_index("id")
                    score_col = spec["score"].format(stratum=stratum)
                if cat == "success":
                    members = {"successful": list(pool.index[pool["success"]]), "unsuccessful": list(pool.index[~pool["success"]])}
                    info_s = {"pool_size": len(pool), "rule": "successful = sign flip and target change > each drift",
                              **{p: {"size": len(v), "reasons": pool.loc[v, "success_reason"].value_counts().to_dict()}
                                 for p, v in members.items()}}
                else:
                    t = Q.tails(pool[score_col])
                    members = {p: t[p]["ids"] for p in spec["poles"]}
                    info_s = {k: v for k, v in t.items() if k not in ("high", "low")}
                    info_s.update({p: {k: v for k, v in t[p].items() if k != "ids"} for p in spec["poles"]})
                for pole in spec["poles"]:
                    drawn = Q.draw(members[pole], cat, stratum, pole)
                    info_s[pole].update(seed=Q.draw_seed(cat, stratum, pole), drawn=drawn, shortfall=Q.PER_STRATUM - len(drawn),
                                        members=sorted(members[pole]))
                    for i, uid in enumerate(drawn, start=1):
                        ex = {"code": f"{spec['code']}-{SHORT[stratum]}-{POLE_LETTER[pole]}{i}", "category": cat,
                              "stratum": stratum, "pole": pole, "draw": i, "id": uid,
                              "modality": stratum if spec["kind"] == "unit" else "",
                              "score_name": score_col, "pool_size": info_s["pool_size"], "pole_size": info_s[pole]["size"],
                              "threshold": info_s[pole].get("threshold"), "seed": info_s[pole]["seed"]}
                        if cat == "success":
                            ex.update(score=bool(pool.loc[uid, "success"]), score_pct=np.nan)
                        else:
                            ex.update(score=float(pool.loc[uid, score_col]), score_pct=float(pool.loc[uid, f"pct_{score_col}"]))
                        examples.append(ex)
                pools[cat][stratum] = info_s
                log.info("%-8s %-9s %s", cat, stratum, "; ".join(f"{p}: {info_s[p]['size']} in pool, drawn {info_s[p]['drawn']}" for p in spec["poles"]))

        # profiles, companion and outputs
        uidx = units.set_index(["id", "modality"])
        ridx = rows.set_index("id")
        COMPANION.mkdir(parents=True, exist_ok=True)
        units.to_csv(COMPANION / "unit_scores.csv", index=False, lineterminator="\n", float_format="%.9g")
        rows.to_csv(COMPANION / "row_scores.csv", index=False, lineterminator="\n", float_format="%.9g")
        companion = {"path": COMPANION.relative_to(PROJECT_ROOT).as_posix(), "git_ignored": True,
                     "unit_scores.csv": ch_sims.sha256_file(COMPANION / "unit_scores.csv"),
                     "row_scores.csv": ch_sims.sha256_file(COMPANION / "row_scores.csv")}
        full = [profile(ex, uidx, ridx) for ex in examples]
        companion["example_content.csv"] = write_content(full, units, labels, manifest, row_of)

        fig_dir = output_dir("figures", PROMPT, SLUG)
        version_res = {}
        for version, cats in VERSIONS.items():
            vdir = results_dir if version == "main" else results_dir / "all_rq"
            vdir.mkdir(parents=True, exist_ok=True)
            keep = [ex for ex in full if ex["category"] in cats]
            if version == "main":
                keep = [{k: v for k, v in ex.items() if not is_rq2(k)} for ex in keep]
            rep = representativeness(cats, pools, uidx, ridx, units, rows, version)
            vchecks = checks if version == "all_rq" else [c for c in checks if not c["check"].startswith(("P17", "P18"))]
            ov = overlap(keep)
            figs = [figure_f9(keep, cats, version, fig_dir), figure_pools(cats, pools, units, rows, keep, version, fig_dir)]
            res = {"prompt": PROMPT, "title": TITLE, "version": version, "version_title": VERSION_TITLE[version],
                   "categories": list(cats), "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
                   "git_commit": run.meta["environment"]["git"]["commit"], "spec": SPEC, "preregistration_commit": PREREG_COMMIT,
                   "rule": {"tails": "high = score >= K-th largest, low = score <= K-th smallest, K = ceil(N / 10), ties kept",
                            "success": "successful = sign flip of the target label (sign(0) = 0) and target change > each "
                                       "non-target drift; unsuccessful = every other unit",
                            "per_stratum": Q.PER_STRATUM, "draw": "numpy_rng(derive_seed(0, 'P29', category, stratum, pole))"
                                                                  ".choice(sorted ids, size=min(3, n), replace=False)",
                            "dataset": "CH-SIMS test split, 457 usable rows", "intervention": "proposed (P14 candidate, unchanged)",
                            "cmc_model": f"frozen baseline, primary seed {primary}",
                            "wcg_models": f"gating (P21) and attention (P22), primary seed {primary}, own-model CMC"},
                   "test_rows": n, "inputs": inputs, "reuse_tau": tau,
                   "checks": {"recomputed_means": len(vchecks), "max_abs_diff": max(c["abs_diff"] for c in vchecks),
                              "tolerance": TOL, "items": vchecks},
                   "pools": {c: pools[c] for c in cats}, "examples": keep, "representativeness": rep, "overlap": ov,
                   "companion": companion, "figures": figs,
                   "implementation_note": None if version == "main" else
                   "C1 compares the target change with each drift on the 0.2 label grid (tolerance analysis.qualitative."
                   "LABEL_TOL = 1e-9); the trial runs compared raw floats and counted 11 units with equal label "
                   "differences as successful (spec, implementation note)."}
            write_json(vdir / "selection.json", res)
            pd.DataFrame(keep).to_csv(vdir / "selected_examples.csv", index=False, lineterminator="\n", float_format="%.6g")
            write_report(vdir / "report.md", res)
            version_res[version] = res
            log.info("%s: %d examples, %d overlapping units/rows", version, len(keep), len(ov["repeated"]))
        shared = [ex["code"] for ex in version_res["main"]["examples"]]
        assert shared == [ex["code"] for ex in version_res["all_rq"]["examples"] if ex["category"] in VERSIONS["main"]]
        assert [ex["id"] for ex in version_res["main"]["examples"]] == \
            [ex["id"] for ex in version_res["all_rq"]["examples"] if ex["category"] in VERSIONS["main"]]
        run.log_metrics(examples_main=len(version_res["main"]["examples"]), examples_all_rq=len(version_res["all_rq"]["examples"]),
                        checks=len(checks))
    return 0


def profile(ex: dict[str, Any], uidx: pd.DataFrame, ridx: pd.DataFrame) -> dict[str, Any]:
    """The example's selection record plus its profile across every dimension (spec section 6)."""
    out = dict(ex)
    r = ridx.loc[ex["id"]]
    if ex["modality"]:
        u = uidx.loc[(ex["id"], ex["modality"])]
        out.update({k: (v.item() if hasattr(v, "item") else v) for k, v in u.items()})
    else:
        for m in MODALITIES:
            u = uidx.loc[(ex["id"], m)]
            out.update({f"{k}__{m}": (u[k].item() if hasattr(u[k], "item") else u[k])
                        for k in ("candidate_id", "cmc_proposed", "pct_cmc_proposed", "shift_proposed", "pct_shift_proposed",
                                  "success", "leakage_mean_proposed", "pct_leakage_mean_proposed")})
    out.update({k: (v.item() if hasattr(v, "item") else v) for k, v in r.items()})
    return out


def representativeness(cats, pools, uidx, ridx, units, rows, version: str) -> list[dict[str, Any]]:
    """Median within-pool percentile of every dimension over each tail (or class) and over its drawn units
    (spec section 7; descriptive only)."""
    unit_dims = ["pct_cmc_proposed", "pct_shift_proposed"] + (["pct_leakage_mean_proposed"] if version == "all_rq" else [])
    row_dims = ["pct_wcg_gating", "pct_wcg_attention"]
    out = []
    for cat in cats:
        spec = CATEGORIES[cat]
        for stratum in spec["strata"]:
            for pole in spec["poles"]:
                info = pools[cat][stratum][pole]
                rec = {"category": cat, "stratum": stratum, "pole": pole, "tail_size": info["size"], "drawn": len(info["drawn"])}
                for which, members in (("tail", info["members"]), ("drawn", info["drawn"])):
                    if spec["kind"] == "unit":
                        u = uidx.loc[[(i, stratum) for i in members]]
                        for d in unit_dims:
                            rec[f"{which}_median_{d}"] = float(np.median(u[d]))
                        if version == "all_rq":
                            rec[f"{which}_share_successful"] = float(u["success"].mean())
                        for d in row_dims:
                            rec[f"{which}_median_{d}"] = float(np.median(ridx.loc[members, d]))
                    else:
                        for d in row_dims:
                            rec[f"{which}_median_{d}"] = float(np.median(ridx.loc[members, d]))
                        for m in MODALITIES:
                            u = uidx.loc[[(i, m) for i in members]]
                            for d in unit_dims:
                                rec[f"{which}_median_{d}__{m}"] = float(np.median(u[d]))
                out.append(rec)
    return out


def overlap(examples: list[dict[str, Any]]) -> dict[str, Any]:
    """Test rows drawn more than once across the categories of a version (same unit, or same row in any modality)."""
    by_id: dict[str, list[str]] = {}
    for ex in examples:
        by_id.setdefault(ex["id"], []).append(ex["code"])
    repeated = {k: v for k, v in sorted(by_id.items()) if len(v) > 1}
    units = {}
    for ex in examples:
        if ex["modality"]:
            units.setdefault(f"{ex['id']} / {ex['modality']}", []).append(ex["code"])
    return {"distinct_rows": len(by_id), "examples": len(examples), "repeated": repeated,
            "repeated_units": {k: v for k, v in sorted(units.items()) if len(v) > 1}}


def write_content(full: list[dict[str, Any]], units: pd.DataFrame, labels: pd.DataFrame, manifest: pd.DataFrame,
                  row_of: pd.Series) -> str:
    """Git-ignored companion for a human reader: transcripts, unimodal labels and clip paths of every selected example
    (all-RQ superset). Never committed (licence); only its SHA-256 is recorded."""
    csv = ch_sims.load_label_csv("data/raw/CH-SIMS/label.csv").set_index("id")
    lab = labels.set_index(manifest["id"])

    def side(prefix: str, sid: str) -> dict[str, Any]:
        rec = csv.loc[sid]
        return {f"{prefix}_id": sid, f"{prefix}_text": rec["text"],
                **{f"{prefix}_label_{k}": float(lab.loc[sid, k]) for k in ("M", "T", "A", "V")},
                f"{prefix}_clip": f"data/raw/CH-SIMS/Raw/{rec['video_id']}/{rec['clip_id']}.mp4"}

    out = []
    for ex in full:
        rec = {"code": ex["code"], "category": ex["category"], "modality": ex["modality"], **side("original", ex["id"])}
        if ex["modality"]:
            rec.update(side("candidate", ex["candidate_id"]))
        else:
            for m in MODALITIES:
                rec[f"candidate_id_{m}"] = ex[f"candidate_id__{m}"]
        out.append(rec)
    path = COMPANION / "example_content.csv"
    pd.DataFrame(out).to_csv(path, index=False, lineterminator="\n", encoding="utf-8-sig")
    return ch_sims.sha256_file(path)


# ------------------------------------------------------------------------------------------------------ figures

def _style(ax, grid_axis: str = "x") -> None:
    ax.set_facecolor(SURFACE)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(colors=MUTED, labelsize=7.5, length=0)
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.6, zorder=0)
    ax.set_axisbelow(True)


def _score_text(ex: dict[str, Any]) -> str:
    cat = ex["category"]
    if cat == "success":
        return "successful" if ex["score"] else ex["success_reason"]
    lab = CATEGORIES[cat]["score_label"]
    return f"{lab} {ex['score']:+.3f} (p{ex['score_pct']:.0f})" if cat in ("cmc", "shift") else \
        f"{lab} {ex['score']:.3f} (p{ex['score_pct']:.0f})"


def figure_f9(examples: list[dict[str, Any]], cats, version: str, fig_dir: Path) -> str:
    """F9: rule-selected examples. Unit categories: per example, the frozen model's per-row error before (hollow) and
    after (filled) the proposed replacement; the arrow's length is the CMC. WCG: learned weight (filled) against own
    normalized contribution (hollow) per modality."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    unit_cats = [c for c in cats if CATEGORIES[c]["kind"] == "unit"]
    panels = unit_cats + ["wcg"]
    ncol = 3
    nrow = -(-len(panels) // ncol)
    fig = plt.figure(figsize=(17, 8.6 * nrow), facecolor=SURFACE)
    gs = fig.add_gridspec(nrow, ncol, wspace=0.62, hspace=0.16, left=0.09, right=0.985, top=1 - 0.105 / nrow, bottom=0.05 / nrow)
    for p, cat in enumerate(panels):
        ax = fig.add_subplot(gs[p // ncol, p % ncol])
        spec = CATEGORIES[cat]
        exs = [e for e in examples if e["category"] == cat]
        ticks, labels_, y = [], [], 0.0
        if spec["kind"] == "unit":
            _style(ax)
            for pole in spec["poles"]:
                ax.text(-0.02, y - 0.15, f"{pole.capitalize()}{' tail' if pole in ('high', 'low') else ''}", transform=ax.get_yaxis_transform(),
                        ha="right", va="bottom", fontsize=8.5, color=INK, fontweight="bold")
                y += 0.55
                for m in MODALITIES:
                    for e in [e for e in exs if e["pole"] == pole and e["stratum"] == m]:
                        x0, x1 = e["loss_original"], e["loss_cf"]
                        ax.annotate("", xy=(x1, y), xytext=(x0, y), zorder=3,
                                    arrowprops=dict(arrowstyle="-|>", color=INK_2, lw=1.2, shrinkA=4, shrinkB=4, mutation_scale=9))
                        ax.plot([x0], [y], marker="o", ms=7, mfc=SURFACE, mec=PROPOSED, mew=1.8, zorder=4, ls="none")
                        ax.plot([x1], [y], marker="o", ms=7, mfc=PROPOSED, mec=INK_2, mew=0.8, zorder=4, ls="none")
                        ax.text(2.08, y, _score_text(e), va="center", ha="left", fontsize=7.2, color=INK_2)
                        ticks.append(y)
                        labels_.append(f"{e['code']}  {e['id'].replace('video_', 'v').replace('$_$', '/')}")
                        y += 1
                y += 0.6
            ax.set_xlim(-0.03, 2.95)
            ax.set_xticks([0, 0.5, 1, 1.5, 2])
            ax.set_xlabel("Per-row error |clip(ŷ) − clip(y)| before → after the proposed replacement", fontsize=8, color=INK_2)
        else:
            _style(ax)
            for f in FAMILIES:
                for pole in spec["poles"]:
                    ax.text(-0.02, y - 0.15, f"{NAME[f]} · {pole} tail", transform=ax.get_yaxis_transform(), ha="right",
                            va="bottom", fontsize=8.5, color=INK, fontweight="bold")
                    y += 0.55
                    for e in [e for e in exs if e["pole"] == pole and e["stratum"] == f]:
                        for j, m in enumerate(MODALITIES):
                            yy = y + j * 0.32
                            w, c = e[f"w_{f}_{m}"], e[f"C_{f}_{m}"]
                            ax.plot([w, c], [yy, yy], color=MODEL_COLOR[f], lw=1.0, alpha=0.6, zorder=2)
                            ax.plot([w], [yy], marker="o", ms=6.5, mfc=MODEL_COLOR[f], mec=SURFACE, mew=1.0, ls="none", zorder=4)
                            ax.plot([c], [yy], marker="o", ms=6.5, mfc=SURFACE, mec=MODEL_COLOR[f], mew=1.6, ls="none", zorder=4)
                            ax.text(1.03, yy, SHORT[m], va="center", ha="left", fontsize=6.8, color=MUTED)
                        ax.text(1.09, y + 0.32, _score_text(e), va="center", ha="left", fontsize=7.2, color=INK_2)
                        ticks.append(y + 0.32)
                        labels_.append(f"{e['code']}  {e['id'].replace('video_', 'v').replace('$_$', '/')}")
                        y += 1.35
                    y += 0.6
            ax.set_xlim(-0.03, 1.62)
            ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
            ax.set_xlabel("Learned weight w_m (filled) vs own normalized contribution C_m (hollow)", fontsize=8, color=INK_2)
        ax.set_ylim(y, -0.2)
        ax.set_yticks(ticks, labels_, fontsize=7.2, color=INK_2, family="monospace")
        ax.set_title(f"{spec['title']}", loc="left", fontsize=10, color=INK, pad=8)
    handles = [Line2D([], [], marker="o", ms=7, mfc=SURFACE, mec=PROPOSED, mew=1.8, ls="none", label="error on the original (ŷ)"),
               Line2D([], [], marker="o", ms=7, mfc=PROPOSED, mec=INK_2, mew=0.8, ls="none", label="error after the proposed replacement (ŷ_CF)"),
               Line2D([], [], marker="o", ms=6.5, mfc=MODEL_COLOR["gating"], mec=SURFACE, ls="none", label="gating weight w_m"),
               Line2D([], [], marker="o", ms=6.5, mfc=MODEL_COLOR["attention"], mec=SURFACE, ls="none", label="attention weight w_m"),
               Line2D([], [], marker="o", ms=6.5, mfc=SURFACE, mec=INK_2, mew=1.6, ls="none", label="own normalized contribution C_m")]
    fig.legend(handles=handles, loc="upper left", ncol=5, fontsize=8, frameon=False, bbox_to_anchor=(0.005, 1 - 0.03 / nrow))
    fig.suptitle(f"F9 · Rule-selected counterfactual examples, {VERSION_TITLE[version]} (CH-SIMS test, 3 random draws per "
                 "stratum and pole)", x=0.01, y=1 - 0.012 / nrow, ha="left", fontsize=11.5, color=INK)
    path = fig_dir / f"f9_examples_{version}.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return path.relative_to(PROJECT_ROOT).as_posix()


def figure_pools(cats, pools, units: pd.DataFrame, rows: pd.DataFrame, examples, version: str, fig_dir: Path) -> str:
    """Selection transparency: each stratum's full pool of scores (grey), the decile thresholds (dashed) and the drawn
    units (proposed colour, labelled). C1: class sizes per modality."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(len(cats), 3, figsize=(15, 2.25 * len(cats) + 0.6), facecolor=SURFACE, squeeze=False)
    rng = np.random.default_rng(0)  # jitter only
    for r, cat in enumerate(cats):
        spec = CATEGORIES[cat]
        for j in range(3):
            ax = axes[r, j]
            _style(ax)
            if j >= len(spec["strata"]):
                ax.axis("off")
                continue
            stratum = spec["strata"][j]
            info = pools[cat][stratum]
            drawn = [e for e in examples if e["category"] == cat and e["stratum"] == stratum]
            if cat == "success":
                sizes = [info["successful"]["size"], info["unsuccessful"]["size"]]
                ax.barh([0, 1], sizes, color=[MUTED, AXIS], height=0.55, zorder=3)
                for k, (pole, s) in enumerate(zip(spec["poles"], sizes)):
                    ax.text(s + 4, k, f"{pole}: {s} of {info['pool_size']} · drawn {', '.join(e['code'][-2:] for e in drawn if e['pole'] == pole)}",
                            va="center", fontsize=7.5, color=INK_2)
                ax.set_yticks([])
                ax.set_xlim(0, info["pool_size"] * 1.25)
                ax.set_ylim(1.6, -0.6)
                ax.set_xlabel("units", fontsize=7.5, color=MUTED)
            else:
                v = (units[units["modality"] == stratum][spec["score"]] if spec["kind"] == "unit"
                     else rows[spec["score"].format(stratum=stratum)]).to_numpy()
                jit = rng.uniform(-0.32, 0.32, size=len(v))
                ax.scatter(v, jit, s=6, color=MUTED, alpha=0.55, linewidths=0, zorder=2)
                for pole in spec["poles"]:
                    ax.axvline(info[pole]["threshold"], color=INK_2, lw=0.9, ls=(0, (3, 2)), zorder=3)
                for e in drawn:
                    yy = {"1": -0.18, "2": 0.0, "3": 0.18}[str(e["draw"])]
                    ax.scatter([e["score"]], [yy], s=42, color=PROPOSED, edgecolors=INK_2, linewidths=0.8, zorder=5)
                    ax.annotate(e["code"][-2:], (e["score"], yy), xytext=(6, 0), textcoords="offset points", ha="left",
                                va="center", fontsize=6.8, color=INK, zorder=6)
                ax.set_yticks([])
                ax.set_ylim(0.55, -0.55)
                ax.set_xlabel(f"{spec['score_label']} (pool of {info['pool_size']}; tails: high {info['high']['size']}, "
                              f"low {info['low']['size']})", fontsize=7.5, color=MUTED)
            ax.set_title(f"{spec['code']} · {NAME[stratum]}", loc="left", fontsize=9, color=INK)
    fig.suptitle(f"Selection pools and draws, {VERSION_TITLE[version]}: every unit (grey), decile thresholds (dashed), "
                 "drawn units (yellow, labelled)", x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    path = fig_dir / f"selection_pools_{version}.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return path.relative_to(PROJECT_ROOT).as_posix()


# ------------------------------------------------------------------------------------------------------- report

def _f(v: Any, d: int = 3, sign: bool = False) -> str:
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return "—"
    return f"{v:+.{d}f}" if sign else f"{v:.{d}f}"


def _cand(e: dict[str, Any]) -> str:
    flags = [x for x, on in (("same video", e["same_video"]), ("weak match", e["weak_match"]), ("highly reused", e["highly_reused"])) if on]
    return f"`{e['candidate_id']}` ({e['stage']}{'; ' + ', '.join(flags) if flags else ''})"


def unit_table(exs: list[dict[str, Any]], version: str) -> list[str]:
    head = ["Code", "Test id", "Selection score (pctl)", "Candidate (stage; flags)", "Error before → after", "CMC (5-seed mean ± SD)",
            "Δd₅ (pctl)", "WCG gating / attention (pctl)"]
    if version == "all_rq":
        head += ["Target change / drifts", "Semantic outcome", "Leakage mean (pctl)"]
    L = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for e in exs:
        score = ("successful" if e["score"] else "unsuccessful") if e["category"] == "success" else \
            f"{_f(e['score'], sign=e['category'] in ('cmc', 'shift'))} (p{e['score_pct']:.0f})"
        cells = [f"`{e['code']}`", f"`{e['id']}`", score, _cand(e), f"{_f(e['loss_original'])} → {_f(e['loss_cf'])}",
                 f"{_f(e['cmc_proposed'], sign=True)} ({_f(e['cmc_proposed_seed_mean'], sign=True)} ± {_f(e['cmc_proposed_seed_sd'])})",
                 f"{_f(e['shift_proposed'], 2, True)} (p{e['pct_shift_proposed']:.0f})",
                 f"{_f(e['wcg_gating'])} (p{e['pct_wcg_gating']:.0f}) / {_f(e['wcg_attention'])} (p{e['pct_wcg_attention']:.0f})"]
        if version == "all_rq":
            drifts = ", ".join(f"{SHORT[k]} {_f(e[f'drift_into_{k}'], 1)}" for k in MODALITIES if k != e["modality"])
            cells += [f"{_f(e['target_change'], 1)} / {drifts}", e["success_reason"],
                      f"{_f(e['leakage_mean_proposed'])} (p{e['pct_leakage_mean_proposed']:.0f})"]
        L.append("| " + " | ".join(cells) + " |")
    return L


def row_table(exs: list[dict[str, Any]], version: str) -> list[str]:
    L = ["| Code | Test id | WCG (pctl) | w T / A / V | own C T / A / V | Other model's WCG (pctl) | Frozen CMC T / A / V |",
         "|---|---|---|---|---|---|---|"]
    for e in exs:
        f = e["stratum"]
        o = [g for g in FAMILIES if g != f][0]
        L.append(f"| `{e['code']}` | `{e['id']}` | {_f(e['score'])} (p{e['score_pct']:.0f}) | "
                 + " / ".join(_f(e[f"w_{f}_{m}"], 2) for m in MODALITIES) + " | "
                 + " / ".join(_f(e[f"C_{f}_{m}"], 2) for m in MODALITIES) + f" | {_f(e[f'wcg_{o}'])} (p{e[f'pct_wcg_{o}']:.0f}) | "
                 + " / ".join(_f(e[f"cmc_proposed__{m}"], sign=True) for m in MODALITIES) + " |")
    return L


def write_report(path: Path, res: dict[str, Any]) -> None:
    v = res["version"]
    other = "all_rq/report.md" if v == "main" else "../report.md"
    L = [f"# P29 — Qualitative analysis: {res['version_title']}", "",
         f"Run `{res['run_id']}` · commit `{(res['git_commit'] or '')[:12]}` · rule `{res['spec']}`, pre-registered in "
         f"`{res['preregistration_commit'][:7]}` before any example was selected · the other version: [{other}]({other}).", "",
         "## What this is", "",
         f"- **{len(res['examples'])} examples** of the proposed distribution-preserving replacement on the CH-SIMS test set "
         f"({res['test_rows']} rows), chosen by a fixed rule, not by whether they support a hypothesis: for each category, "
         f"stratum and pole, {res['rule']['per_stratum']} units drawn at random from the top or bottom decile (or from the "
         "class, for success), each draw with its own seed.",
         "- Categories: " + "; ".join(f"**{CATEGORIES[c]['code']}** {CATEGORIES[c]['title']}" for c in res["categories"]) + ".",
         "- The examples **illustrate**; they test nothing and cannot support or refute H1–H4. CMC is a counterfactual "
         "contribution estimate and WCG an agreement diagnostic" + (", and the CH-SIMS unimodal labels are semantic supervision "
                                                                    "(SR4, SR5)." if v == "all_rq" else " (SR4)."),
         ("- Main version (supervisor decision 4): success and leakage categories and every RQ2 quantity are left out."
          if v == "main" else "- All-RQ version: adds the success and leakage categories and the RQ2 quantities (target "
                              "change, drift, leakage) to every example."),
         "- Labels and transcripts are not in the repository. A git-ignored companion "
         f"(`{res['companion']['path']}/example_content.csv`) has them for a human reader.", "",
         "## Pools, thresholds and draws", "",
         "| Category | Stratum | Pool | Pole | Threshold | In pole | Drawn |", "|---|---|---:|---|---:|---:|---|"]
    for c in res["categories"]:
        for s, info in res["pools"][c].items():
            for p in CATEGORIES[c]["poles"]:
                thr = "—" if c == "success" else _f(info[p]["threshold"], 4, c in ("cmc", "shift"))
                L.append(f"| {CATEGORIES[c]['code']} | {NAME[s]} | {info['pool_size']} | {p} | {thr} | {info[p]['size']} | "
                         + ", ".join(f"`{i}`" for i in info[p]["drawn"]) + " |")
    for c in res["categories"]:
        spec = CATEGORIES[c]
        exs = [e for e in res["examples"] if e["category"] == c]
        L += ["", f"## {spec['code']} — {spec['title']}", ""]
        L += unit_table(exs, v) if spec["kind"] == "unit" else row_table(exs, v)
    L += ["", "Columns: the selection score and its mid-rank percentile within the stratum's pool; the P14 candidate, its "
          "search stage and flags; the frozen primary model's per-row error |clip(ŷ) − clip(y)| on the original and after the "
          "replacement (their difference is the CMC), with the 5-seed mean ± SD of the CMC; the per-sample k-NN distance change "
          "Δd₅ (negative = the replacement sits closer to the training data than the original did); the row's WCG under the "
          "gating and attention models (own CMC)" + ("; target change and drift in label units (CH-SIMS unimodal labels); "
                                                     "the semantic outcome; the mean leakage over the two non-target probes."
                                                     if v == "all_rq" else "."), "",
          "## Representativeness (descriptive; no test)", "",
          "Median within-pool percentile of each dimension over the whole tail (or class) and over its 3 drawn units.", ""]
    dims = ["pct_cmc_proposed", "pct_shift_proposed"] + (["pct_leakage_mean_proposed"] if v == "all_rq" else []) + \
        ["pct_wcg_gating", "pct_wcg_attention"]
    dname = {"pct_cmc_proposed": "CMC", "pct_shift_proposed": "Δd₅", "pct_leakage_mean_proposed": "leakage",
             "pct_wcg_gating": "WCG gat", "pct_wcg_attention": "WCG att"}
    L += ["| Category | Stratum | Pole | Size | " + " | ".join(f"{dname[d]} tail / drawn" for d in dims)
          + (" | successful tail / drawn |" if v == "all_rq" else " |"),
          "|---|---|---|---:|" + "---|" * (len(dims) + (1 if v == "all_rq" else 0))]
    for r in res["representativeness"]:
        if CATEGORIES[r["category"]]["kind"] == "row":
            cells = [f"{r[f'tail_median_{d}']:.0f} / {r[f'drawn_median_{d}']:.0f}" if f"tail_median_{d}" in r else "per modality"
                     for d in dims]
        else:
            cells = [f"{r[f'tail_median_{d}']:.0f} / {r[f'drawn_median_{d}']:.0f}" for d in dims]
        if v == "all_rq":
            cells.append(f"{r['tail_share_successful']:.2f} / {r['drawn_share_successful']:.2f}" if "tail_share_successful" in r else "—")
        L.append(f"| {CATEGORIES[r['category']]['code']} | {NAME[r['stratum']]} | {r['pole']} | {r['tail_size']} | " + " | ".join(cells) + " |")
    ov = res["overlap"]
    L += ["", "## Overlap", "", f"{ov['examples']} examples cover {ov['distinct_rows']} distinct test rows."]
    L += [f"- `{k}`: {', '.join(c)}" for k, c in ov["repeated"].items()] or ["- No test row was drawn twice."]
    ck = res["checks"]
    L += ["", "## Checks", "",
          f"- {ck['recomputed_means']} per-unit scores reproduce their owner's recorded mean over the 457 rows "
          f"(max |difference| {ck['max_abs_diff']:.1e}, tolerance {ck['tolerance']:.0e}): P16 k-NN shift, P19 CMC, P23 WCG"
          + (", P17 target change, drift and flip rate, P18 leakage." if v == "all_rq" else "."),
          "- Input checksums asserted: " + ", ".join(f"`{k}`" for k in res["inputs"]) + "; P16's reuse cut-off recomputed "
          "from train/valid; P18's probes refitted from training rows equal `leakage_probes.json`.",
          "- The main version's draws are identical to the all-RQ version's draws of the same categories (asserted)."]
    if res.get("implementation_note"):
        L += [f"- Implementation note: {res['implementation_note']}"]
    L += ["",
          "## Files", "", "- `selection.json`: rule, pools, thresholds, seeds, checks, inputs and every selected example "
          "with its full profile.", "- `selected_examples.csv`: one line per example.",
          "- Figures: " + ", ".join(f"`{f}`" for f in res["figures"]) + ".", ""]
    path.write_text("\n".join(L), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    sys.exit(main())
