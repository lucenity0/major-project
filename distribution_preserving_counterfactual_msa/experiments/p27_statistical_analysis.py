"""P27: statistical analysis of the pre-registered comparisons (problem statement section 7), by
analysis/STATISTICAL_ANALYSIS_PLAN.md, which was pre-registered in its own commit before this script existed.

- The confirmatory comparisons are exactly the tests inside the gate rules G1-G5 (one family per gate). For each
  family, the owning prompt's per-row inputs and bootstrap resamples (same checksum-verified inputs, same functions,
  same RNG) are rebuilt, and every point estimate and CI must reproduce the owning prompt's JSON within 1e-12.
- On those very draws: two-sided percentile-bootstrap p-values, Holm adjustment within each family, and the effect
  sizes of plan section 5. Each gate rule is re-applied with the CI (must reproduce the recorded outcome) and, as a
  descriptive multiplicity sensitivity, with Holm-adjusted p-values. No gate outcome is changed.
- Copied and checked, not new: Spearman and Kendall for every ranking relationship (P20, P23, P25), the 5-seed
  mean +/- std of the final models (P05-P08, P21, P22), and an audit of the statistical plan.
- H1-H4 verdicts follow the gate outcomes by the fixed rule of plan section 7.
- Two versions (supervisor decision 4): main (H1, H3, H4) in the results folder, all-RQ (adds H2) in all_rq/.

    .venv/Scripts/python -m experiments.p27_statistical_analysis
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml
from sklearn.linear_model import Ridge

from analysis import cmc as CMC
from analysis.behavioral import correlation, matrix
from analysis.inference import (bootstrap_p, ci_result, dz, dz_draws, fmt_p, holm, interval, p_result,
                                relative_reduction)
from analysis.leakage import fit_probes
from analysis.leakage import per_row as leakage_rows
from analysis.semantic import per_row as semantic_rows
from analysis.sensitivity import SEVERITIES
from analysis.shift import TrainNeighbours, median_bandwidth
from analysis.stability import seed_stability, vectors
from common import ch_sims
from common import features as F
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed, numpy_rng
from experiments.p14_spec_evidence import ALPHAS
from experiments.p16_compare_distribution_shift import shift_block
from experiments.p17_semantic_minimality import labels_of
from experiments.p25_cmc_vs_corruption import inputs as behavioral_inputs
from interventions.conventional import gaussian_noise, mean_replace, zero_mask
from models.frozen import load_record

PROMPT, SLUG, TITLE = "P27", "statistical_analysis", "Statistical analysis"
PLAN = "analysis/STATISTICAL_ANALYSIS_PLAN.md"
PLAN_COMMIT = "7845147"                                      # the pre-registration commit (pushed before this script existed)
RESULTS = PROJECT_ROOT / "results"
P14_DIR = RESULTS / "p14_candidate_replacements"
TOL = 1e-12
REFIT = {"max_abs_coef_difference": 0.0}                     # G3: frozen P18 probes against a refit (recorded only)
MODALITIES = ("text", "audio", "visual")
CONVENTIONAL = ("zero", "mean", "noise_medium")
NAME = {"text": "Text", "audio": "Audio", "visual": "Visual", "pooled": "Pooled"}
LABEL = {"zero": "zero", "mean": "mean", "noise_medium": "noise (medium)", "random": "random"}
SEV = {"mild": "mild (25%)", "medium": "medium (50%)", "severe": "severe (75%)"}
OPPOSITE = {"higher": "lower", "lower": "higher"}
SOURCES = {"G1": ("P16", "p16_compare_distribution_shift/shift.json", "gate_g1"),
           "G2": ("P17", "p17_semantic_minimality/semantic.json", "gate_g2"),
           "G3": ("P18", "p18_cross_modal_leakage/leakage.json", "gate_g3"),
           "G4": ("P20", "p20_attribution_stability/stability.json", "g4"),
           "G5": ("P25", "p25_cmc_vs_corruption/behavioral.json", "g5")}
HYPOTHESIS = {"G1": "H1", "G2": "H2", "G3": "H2", "G4": "H3", "G5": "H4"}
VERSIONS = {"main": ("G1", "G4", "G5"), "all_rq": ("G1", "G2", "G3", "G4", "G5")}
VERSION_TITLE = {"main": "Main version (H1, H3, H4)", "all_rq": "All-RQ version (H1–H4)"}
HYP_TEXT = {
    "H1": "Conventional zero/mean/noise interventions introduce greater distributional deviation than the proposed intervention.",
    "H2": "The proposed intervention changes the target modality sentiment attribute while producing smaller unintended changes in non-target modality semantics.",
    "H3": "Proposed counterfactual contribution is more stable across intervention variants and random seeds.",
    "H4": "Proposed counterfactual contribution has a stronger relationship with controlled modality corruption sensitivity."}
HYP_GATES = {"H1": ("G1",), "H2": ("G2", "G3"), "H3": ("G4",), "H4": ("G5",)}
SCOPE_NOTE = {
    "H1": "tested on all three modalities against zero, mean and noise (medium)",
    "H2": "tested with CH-SIMS unimodal labels (G2) and frozen cross-modal probes (G3), against a random training replacement",
    "H3": "tested across the 5 frozen random-seed models only; 'across intervention variants' was not tested (plan §7)",
    "H4": "tested against temporal-occlusion sensitivity at three severities"}
CAVEAT = {
    "H1": "Lower, not zero: the proposed shift is above a random training replacement's (≈ 0); reuse accounts for part of it (RQ1).",
    "H2": "All-RQ only. Label-based minimality holds (G2), but visual leakage exceeds random (G3), and P15's human inspection found the replacements unsound (decision 1).",
    "H3": "Seed stability only; the lead over mean replacement is small (+0.037 PA) and mostly population-level, and the proposed CMC is not distinguishable from a random training replacement (RQ3).",
    "H4": "Mean replacement relates more strongly at severe occlusion; audio and visual occlusion barely change the error, so the relationship rests mostly on text (decision 7)."}
COLORS = {"zero": "#2a78d6", "mean": "#eb6834", "noise_medium": "#1baf7a", "proposed": "#eda100", "random": "#e87ba4"}  # P16 slots
INK, INK_2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"


# ---------------------------------------------------------------------------------------------------------------- tests

def make_test(family: str, tid: str, label: str, kind: str, statistic: str, estimate: float, draws: np.ndarray,
              versus: str, null: float = 0.0, required: str = "higher", guard: bool = False,
              effect: dict[str, Any] | None = None) -> dict[str, Any]:
    """One confirmatory test. `required` is the direction the hypothesis expects; `guard` marks a test the gate only
    requires not to be significant in the opposite direction (G1 secondary, G5 (c))."""
    return {"family": family, "id": tid, "label": label, "kind": kind, "statistic": statistic, "versus": versus,
            "estimate": float(estimate), "null": null, "required": required, "guard": guard,
            "draws": np.asarray(draws, dtype=np.float64), "effect": effect}


def effect(name: str, estimate: float, draws: np.ndarray, rows: int | None = None) -> dict[str, Any]:
    return {"name": name, "estimate": float(estimate), "draws": np.asarray(draws, dtype=np.float64), "rows": rows}


class Verifier:
    """Max |difference| between recomputed values and the owning prompt's JSON, per family; must stay <= TOL."""

    def __init__(self) -> None:
        self.max: dict[str, float] = {}
        self.count: dict[str, int] = {}

    def __call__(self, family: str, got: Any, expected: Any) -> None:
        g, e = np.atleast_1d(np.asarray(got, dtype=np.float64)), np.atleast_1d(np.asarray(expected, dtype=np.float64))
        assert g.shape == e.shape, (family, g, e)
        diff = float(np.max(np.abs(g - e))) if g.size else 0.0
        self.max[family] = max(self.max.get(family, 0.0), diff)
        self.count[family] = self.count.get(family, 0) + int(g.size)
        assert diff <= TOL, f"{family}: recomputed value {g} differs from the owning prompt's {e} by {diff}"


def load_json(rel: str) -> tuple[dict[str, Any], str]:
    path = RESULTS / rel
    return json.loads(path.read_text(encoding="utf-8")), ch_sims.sha256_file(path)


def candidates() -> pd.DataFrame:
    p14 = json.loads((P14_DIR / "candidates.json").read_text(encoding="utf-8"))
    assert ch_sims.sha256_file(P14_DIR / "candidates.csv") == p14["artifacts"]["candidates.csv"]["sha256"], "candidates.csv differs from P14"
    return pd.read_csv(P14_DIR / "candidates.csv", dtype={"id": str, "candidate_id": str, "random_candidate_id": str})


def bootstrap(prompt: str, n: int, resamples: int) -> np.ndarray:
    return numpy_rng(derive_seed(0, "bootstrap", prompt)).integers(0, n, size=(resamples, n))


# ---------------------------------------------------------------------------------------------- families G1-G5 (rebuild)

def family_g1(rec: dict[str, Any], resamples: int, check: Verifier) -> list[dict[str, Any]]:
    """G1 (P16): the 9 primary MMD^2 differences and the 6 secondary k-NN differences, as in P16's main()."""
    manifest = F.load_manifest()
    masks = {s: F.usable(manifest, s) for s in ("train", "test")}
    raw, stats = F.load_pooled("raw"), F.load_normalization()
    means = json.loads((RESULTS / "p11_mean_replacement/train_means.json").read_text(encoding="utf-8"))
    cand = candidates()
    assert ch_sims.sha256_file(P14_DIR / "candidates.csv") == rec["candidates_sha256"]
    test_rows, train_rows = np.flatnonzero(masks["test"]), np.flatnonzero(masks["train"])
    ids = manifest["id"].to_numpy()
    row_of = pd.Series(np.arange(len(manifest)), index=manifest["id"])
    pos_in_train = pd.Series(np.arange(len(train_rows)), index=train_rows)
    r_test = {m: raw[m][test_rows] for m in MODALITIES}
    n = len(test_rows)
    assert n == rec["test_rows"] and resamples == rec["bootstrap_resamples"]
    boot = bootstrap("P16", n, resamples)
    rows = {(r["modality"], r["condition"]): r for r in rec["rows"]}
    tests = []
    for m in MODALITIES:
        train_z = F.normalize(m, raw[m][train_rows], stats)
        sigma = median_bandwidth(train_z)
        assert abs(sigma - rec["bandwidth"][m]) < 1e-9, (m, sigma)
        x = F.normalize(m, r_test[m], stats)
        cm = cand[(cand["split"] == "test") & (cand["modality"] == m)].set_index("id").loc[ids[test_rows]]
        assert cm["candidate_id"].notna().all() and len(cm) == n
        c_rows = row_of.loc[cm["candidate_id"]].to_numpy()
        assert masks["train"][c_rows].all() and not np.isin(c_rows, test_rows).any()
        ys = {"zero": (F.normalize(m, zero_mask(r_test, m)[m], stats), None),
              "mean": (F.normalize(m, mean_replace(r_test, m, np.asarray(means[m]))[m], stats), None),
              "noise_medium": (F.normalize(m, gaussian_noise(r_test, m, stats[m][1], "medium")[m], stats), None),
              "proposed": (F.normalize(m, raw[m][c_rows], stats), pos_in_train.loc[c_rows].to_numpy())}
        block = shift_block(x, ys, sigma, TrainNeighbours(train_z), np.arange(n), boot)
        for c, b in block.items():
            ref = rows[(m, c)]
            check("G1", [b["mmd2"], *interval(b["mmd2_draws"])[0], b["knn_shift"], *interval(b["knn_draws"])[0]],
                  [ref["mmd2"], *ref["mmd2_ci"], ref["knn_shift"], *ref["knn_shift_ci"]])
        comp = {r["versus"]: r for r in rec["comparisons"][m]}
        p = block["proposed"]
        for v in CONVENTIONAL:
            o = block[v]
            d = p["mmd2_draws"] - o["mmd2_draws"]
            check("G1", [p["mmd2"] - o["mmd2"], *interval(d)[0]], [comp[v]["delta_mmd2"], *comp[v]["delta_mmd2_ci"]])
            tests.append(make_test("G1", f"G1/mmd2/{m}/{v}", f"{NAME[m]}: proposed − {LABEL[v]}", "primary", "ΔMMD²",
                                   p["mmd2"] - o["mmd2"], d, v, required="lower",
                                   effect=effect("relative reduction", relative_reduction(p["mmd2"], o["mmd2"]),
                                                 relative_reduction(p["mmd2_draws"], o["mmd2_draws"]))))
        for v in ("zero", "noise_medium"):
            o = block[v]
            d = p["knn_draws"] - o["knn_draws"]
            check("G1", [p["knn_shift"] - o["knn_shift"], *interval(d)[0]], [comp[v]["delta_knn"], *comp[v]["delta_knn_ci"]])
            per = p["d5_y"] - o["d5_y"]                       # (d5(y_prop) - d5(x)) - (d5(y_I) - d5(x)) per row
            assert abs(per.mean() - (p["knn_shift"] - o["knn_shift"])) < 1e-9
            tests.append(make_test("G1", f"G1/knn/{m}/{v}", f"{NAME[m]}: proposed − {LABEL[v]} (k-NN)", "secondary",
                                   "Δk-NN shift", p["knn_shift"] - o["knn_shift"], d, v, required="lower", guard=True,
                                   effect=effect("d_z", dz(per), dz_draws(per, boot), int(np.isfinite(per).sum()))))
    return tests


def family_g2(rec: dict[str, Any], resamples: int, check: Verifier) -> list[dict[str, Any]]:
    """G2 (P17): conditions (a), (b), (c) per target modality, as in P17's main()."""
    manifest = F.load_manifest()
    masks = {s: F.usable(manifest, s) for s in ("train", "test")}
    lab = F.load_labels(manifest).set_index(manifest["id"])
    ids = manifest["id"].to_numpy()
    cand = candidates()
    assert ch_sims.sha256_file(P14_DIR / "candidates.csv") == rec["candidates_sha256"]
    train_ids = set(ids[masks["train"]])
    test_ids = ids[masks["test"]]
    n = len(test_ids)
    assert n == rec["test_rows"] and resamples == rec["bootstrap_resamples"]
    boot = bootstrap("P17", n, resamples)
    lx = labels_of(lab, test_ids)
    conds = {(c["target"], c["condition"], c["k"]): c for c in rec["conditions"]}
    tests = []
    for m in MODALITIES:
        cm = cand[(cand["split"] == "test") & (cand["modality"] == m)].set_index("id").loc[test_ids]
        assert set(cm["candidate_id"]) <= train_ids and set(cm["random_candidate_id"]) <= train_ids
        prop = semantic_rows(lx, labels_of(lab, cm["candidate_id"]), m)
        rand = semantic_rows(lx, labels_of(lab, cm["random_candidate_id"]), m)
        pairs = [("a", None, prop["target_change"], rand["target_change"], "higher",
                  f"{NAME[m]} (a): target change, proposed − random", "random")]
        pairs += [("b", k, prop["drift"][k], rand["drift"][k], "lower", f"{NAME[m]} (b): drift → {k}, proposed − random", "random")
                  for k in prop["drift"]]
        pairs += [("c", k, prop["target_change"], prop["drift"][k], "higher", f"{NAME[m]} (c): target change − drift → {k}", "own drift")
                  for k in prop["drift"]]
        for cond, k, a, b, req, label, versus in pairs:
            per = np.asarray(a, dtype=np.float64) - np.asarray(b, dtype=np.float64)
            draws = per[boot].mean(axis=1)
            ref = conds[(m, cond, k)]
            check("G2", [per.mean(), *interval(draws)[0]], [ref["difference"], *ref["ci"]])
            tests.append(make_test("G2", f"G2/{m}/{cond}{'' if k is None else '/' + k}", label, cond, "Δ label units",
                                   per.mean(), draws, versus, required=req,
                                   effect=effect("d_z", dz(per), dz_draws(per, boot), n)))
    return tests


def family_g3(rec: dict[str, Any], resamples: int, check: Verifier) -> list[dict[str, Any]]:
    """G3 (P18): leakage proposed − random for the 6 pairs, with the frozen probes refitted exactly as in P18."""
    manifest = F.load_manifest()
    masks = {s: F.usable(manifest, s) for s in ("train", "valid", "test")}
    ids = manifest["id"].to_numpy()
    row_of = pd.Series(np.arange(len(manifest)), index=manifest["id"])
    labels = F.load_labels(manifest)
    lab = {k: labels[k].to_numpy(dtype=np.float64) for k in ("T", "A", "V")}
    z_stored, raw, stats = F.load_pooled("z"), F.load_pooled("raw"), F.load_normalization()
    cand = candidates()
    assert ch_sims.sha256_file(P14_DIR / "candidates.csv") == rec["candidates_sha256"]
    # the frozen probes P18 saved (pre-registered: "not refitted afterwards"), in the dtype they were fitted in (float32,
    # like the stored z); a refit is a recorded cross-check
    art = rec["probes"]["artifact"]
    assert ch_sims.sha256_file(PROJECT_ROOT / art["path"]) == art["sha256"], "leakage_probes.json differs from P18"
    saved = json.loads((PROJECT_ROOT / art["path"]).read_text(encoding="utf-8"))
    refit, _ = fit_probes(z_stored, lab, np.flatnonzero(masks["train"]), np.flatnonzero(masks["valid"]), ALPHAS)
    probes = {}
    for (m, k), pr in refit.items():
        s = saved[f"{m}->{k}"]
        assert pr.alpha == s["alpha"], (m, k, "refit alpha differs from P18")
        frozen = Ridge(alpha=s["alpha"])
        frozen.coef_ = np.asarray(s["coef"], dtype=pr.coef_.dtype)
        frozen.intercept_, frozen.n_features_in_ = np.asarray(s["intercept"], dtype=pr.coef_.dtype)[()], len(s["coef"])
        probes[m, k] = frozen
        diff = float(np.max(np.abs(np.r_[pr.coef_.astype(np.float64) - s["coef"], float(pr.intercept_) - s["intercept"]])))
        REFIT["max_abs_coef_difference"] = max(REFIT["max_abs_coef_difference"], diff)
    assert REFIT["max_abs_coef_difference"] <= 1e-9, REFIT
    test_rows = np.flatnonzero(masks["test"])
    n = len(test_rows)
    assert n == rec["test_rows"] and resamples == rec["bootstrap_resamples"]
    boot = bootstrap("P18", n, resamples)
    conds = {(c["target"], c["k"]): c for c in rec["conditions"]}
    tests = []
    for m in MODALITIES:
        x = F.normalize(m, raw[m][test_rows], stats)
        cm = cand[(cand["split"] == "test") & (cand["modality"] == m)].set_index("id").loc[ids[test_rows]]
        c_rows, r_rows = row_of.loc[cm["candidate_id"]].to_numpy(), row_of.loc[cm["random_candidate_id"]].to_numpy()
        assert masks["train"][c_rows].all() and masks["train"][r_rows].all()
        prop = leakage_rows(probes, m, x, F.normalize(m, raw[m][c_rows], stats))
        rand = leakage_rows(probes, m, x, F.normalize(m, raw[m][r_rows], stats))
        for k in prop["leakage"]:
            per = np.asarray(prop["leakage"][k], dtype=np.float64) - np.asarray(rand["leakage"][k], dtype=np.float64)  # as analysis.leakage.paired
            draws = per[boot].mean(axis=1)
            ref = conds[(m, k)]
            check("G3", [per.mean(), *interval(draws)[0]], [ref["difference"], *ref["ci"]])
            tests.append(make_test("G3", f"G3/{m}/{k}", f"{NAME[m]} → {k}: leakage, proposed − random", "difference",
                                   "Δ probe units", per.mean(), draws, "random", required="lower",
                                   effect=effect("d_z", dz(per), dz_draws(per, boot), n)))
    return tests


def family_g4(rec: dict[str, Any], resamples: int, check: Verifier) -> list[dict[str, Any]]:
    """G4 (P20): ΔPA against zero, mean, noise (medium) and PA(proposed) against the 0.5 floor, as in P20's main()."""
    record = load_record()
    seeds = [int(s) for s in record["seeds"]]
    p19 = json.loads((RESULTS / "p19_compute_cmc/cmc.json").read_text(encoding="utf-8"))
    assert ch_sims.sha256_file(CMC.PREDICTIONS) == p19["predictions"]["sha256"] == rec["predictions"]["sha256"]
    manifest = F.load_manifest()
    y = pd.Series(F.load_labels(manifest)["M"].to_numpy(dtype=np.float64), index=manifest["id"])
    pred = pd.read_csv(CMC.PREDICTIONS, dtype={"id": str})
    per_seed = {s: CMC.per_sample(pred, y, s) for s in seeds}
    n = len(per_seed[seeds[0]][0])
    assert n == rec["test_rows"] and resamples == rec["bootstrap_resamples"] and seeds == rec["seeds"]
    boot = bootstrap("P20", n, resamples)
    pa, est = {}, {}
    for c in CONVENTIONAL + ("proposed",):
        pa[c] = seed_stability([vectors(per_seed[s][1][c]) for s in seeds])["per_row"]["agreement"]
        est[c] = CMC.estimate(pa[c], boot)
        ref = rec["seed_stability"][c]["agreement"]
        check("G4", [est[c]["estimate"], *est[c]["ci"]], [ref["estimate"], *ref["ci"]])
    tests = []
    p = est["proposed"]
    for v in CONVENTIONAL:
        draws = p["draws"] - est[v]["draws"]
        ref = rec["g4"]["differences"][v]
        check("G4", [p["estimate"] - est[v]["estimate"], *interval(draws)[0]], [ref["difference"], *ref["ci"]])
        per = pa["proposed"] - pa[v]                      # NaN where either per-row ranking agreement is undefined
        tests.append(make_test("G4", f"G4/{v}", f"PA: proposed − {LABEL[v]}", "difference", "ΔPA",
                               p["estimate"] - est[v]["estimate"], draws, v, required="higher",
                               effect=effect("d_z", dz(per), dz_draws(per, boot), int(np.isfinite(per).sum()))))
    check("G4", rec["g4"]["proposed_ci"], p["ci"])
    tests.append(make_test("G4", "G4/floor", "PA(proposed) against chance 0.5", "floor", "PA", p["estimate"], p["draws"],
                           "chance", null=0.5, required="higher"))
    return tests


def family_g5(rec: dict[str, Any], resamples: int, check: Verifier) -> list[dict[str, Any]]:
    """G5 (P25): (a) proposed pooled ρ against 0, (b) pooled Δρ, (c) within-modality Δρ at medium, as in P25's main()."""
    record = load_record()
    primary = int(record["primary_seed"])
    for key, path in (("p19_predictions", CMC.PREDICTIONS), ("p24_predictions", RESULTS / "p24_controlled_corruption/predictions.csv")):
        assert ch_sims.sha256_file(path) == rec["inputs"][key]["sha256"], key
    manifest = F.load_manifest()
    y = pd.Series(F.load_labels(manifest)["M"].to_numpy(dtype=np.float64), index=manifest["id"])
    pred19 = pd.read_csv(CMC.PREDICTIONS, dtype={"id": str})
    pred24 = pd.read_csv(RESULTS / "p24_controlled_corruption/predictions.csv", dtype={"id": str})
    ids, cmc_rows, cs_rows = behavioral_inputs(pred19, pred24, y, primary)
    n = len(ids)
    assert n == rec["test_rows"] and resamples == rec["bootstrap_resamples"] and primary == rec["primary_seed"]
    boot = bootstrap("P25", n, resamples)
    A = {c: matrix(cmc_rows[c]) for c in CONVENTIONAL + ("proposed",)}
    B = {s: matrix(cs_rows[s]) for s in SEVERITIES}
    q = {c: {s: {sc: correlation(A[c], B[s], boot, "spearman", sc) for sc in ("pooled",) + MODALITIES} for s in SEVERITIES}
         for c in A}
    for c in q:
        for s in SEVERITIES:
            for sc, r in q[c][s].items():
                ref = rec["correlations"][c][s]["spearman"][sc]
                check("G5", [r["estimate"], *r["ci"]], [ref["estimate"], *ref["ci"]])
    tests = []
    for s in SEVERITIES:
        r = q["proposed"][s]["pooled"]
        tests.append(make_test("G5", f"G5/a/{s}", f"(a) pooled ρ(proposed), {SEV[s]}", "a", "ρ", r["estimate"], r["draws"],
                               "zero correlation", required="higher"))
    for s in SEVERITIES:
        for v in CONVENTIONAL:
            a, b = q["proposed"][s]["pooled"], q[v][s]["pooled"]
            draws = a["draws"] - b["draws"]
            ref = rec["proposed_minus"]["spearman"][s][v]["pooled"]
            check("G5", [a["estimate"] - b["estimate"], *interval(draws)[0]], [ref["difference"], *ref["ci"]])
            tests.append(make_test("G5", f"G5/b/{s}/{v}", f"(b) pooled Δρ, {SEV[s]}: proposed − {LABEL[v]}", "b", "Δρ",
                                   a["estimate"] - b["estimate"], draws, v, required="higher"))
    for m in MODALITIES:
        for v in CONVENTIONAL:
            a, b = q["proposed"]["medium"][m], q[v]["medium"][m]
            draws = a["draws"] - b["draws"]
            ref = rec["proposed_minus"]["spearman"]["medium"][v][m]
            check("G5", [a["estimate"] - b["estimate"], *interval(draws)[0]], [ref["difference"], *ref["ci"]])
            tests.append(make_test("G5", f"G5/c/{m}/{v}", f"(c) {NAME[m]} Δρ_m, medium: proposed − {LABEL[v]}", "c", "Δρ_m",
                                   a["estimate"] - b["estimate"], draws, v, required="higher", guard=True))
    return tests


# ------------------------------------------------------------------------------------------- inference and gate rules

def finish(tests: list[dict[str, Any]]) -> None:
    """p-values, Holm within the family, significance by the CI rule and by p, concordance, effect-size intervals."""
    for t in tests:
        t["ci"], t["undefined_draws"] = interval(t["draws"])
        t["p"], t["B"] = bootstrap_p(t["draws"], t["null"])
        t["ci_result"] = ci_result(t["ci"], t["null"])
        t["p_result"] = p_result(t["estimate"], t["p"], t["null"])
        t["concordant"] = t["ci_result"] == t["p_result"]
        if t["effect"] is not None:
            t["effect"]["ci"], t["effect"]["undefined_draws"] = interval(t["effect"]["draws"])
    for fam in sorted({t["family"] for t in tests}):
        members = [t for t in tests if t["family"] == fam]
        for t, adj in zip(members, holm([t["p"] for t in members])):
            t["p_holm"] = adj
            t["holm_result"] = p_result(t["estimate"], adj, t["null"])


def gate_rule(family: str, tests: list[dict[str, Any]], key: str) -> str:
    """The pre-registered gate rule of `family`, with significance taken from t[key] ('ci_result' or 'holm_result')."""
    sig = lambda t: t[key]  # noqa: E731
    kind = lambda k: [t for t in tests if t["kind"] == k]  # noqa: E731
    if family == "G1":
        prim, sec = kind("primary"), kind("secondary")
        if any(sig(t) == "higher" for t in prim):
            return "FAIL"
        return "PASS" if all(sig(t) == "lower" for t in prim) and not any(sig(t) == "higher" for t in sec) else "NEEDS-JUDGEMENT"
    if family in ("G2", "G3"):
        if any(sig(t) == OPPOSITE[t["required"]] for t in tests):
            return "FAIL"
        return "PASS" if all(sig(t) == t["required"] for t in tests) else "NEEDS-JUDGEMENT"
    if family == "G4":
        diffs, floor = kind("difference"), kind("floor")
        if any(sig(t) == "lower" for t in diffs) or any(sig(t) != "higher" for t in floor):
            return "FAIL"
        return "PASS" if all(sig(t) == "higher" for t in diffs) else "NEEDS-JUDGEMENT"
    if family == "G5":
        if any(sig(t) != "higher" for t in kind("a")) or any(sig(t) == "lower" for t in kind("b")):
            return "FAIL"
        if any(sig(t) != "higher" for t in kind("b")) or any(sig(t) == "lower" for t in kind("c")):
            return "NEEDS-JUDGEMENT"
        return "PASS"
    raise ValueError(family)


def verdict(outcomes: list[str]) -> str:
    """Plan section 7: every gate PASS -> supported; any FAIL -> not supported; otherwise inconclusive."""
    if all(o == "PASS" for o in outcomes):
        return "supported"
    return "not supported" if "FAIL" in outcomes else "inconclusive"


def counts(tests: list[dict[str, Any]], key: str = "ci_result") -> dict[str, int]:
    return {"required_direction": sum(t[key] == t["required"] for t in tests),
            "opposite_direction": sum(t[key] == OPPOSITE[t["required"]] for t in tests),
            "neither": sum(t[key] == "not significant" for t in tests), "tests": len(tests)}


# Plan section 7: the effect shown as "smallest effect in the required direction" per family
HEADLINE = {"G1": ("primary", "relative reduction"), "G2": (None, "d_z"), "G3": (None, "d_z"), "G4": ("difference", "estimate"),
            "G5": ("b", "estimate")}


def smallest_effect(family: str, tests: list[dict[str, Any]]) -> dict[str, Any] | None:
    kind, what = HEADLINE[family]
    sel = [t for t in tests if (kind is None or t["kind"] == kind) and t["ci_result"] == t["required"]]
    if not sel:
        return None
    val = (lambda t: abs(t["estimate"] - t["null"])) if what == "estimate" else (lambda t: abs(t["effect"]["estimate"]))
    t = min(sel, key=val)
    e = t["effect"] if what != "estimate" else {"name": t["statistic"], "estimate": t["estimate"], "ci": t["ci"]}
    return {"test": t["id"], "label": t["label"], "name": e["name"], "estimate": e["estimate"], "ci": e["ci"]}


# ------------------------------------------------------------------------------------ copied: rankings, seeds, models

PERFORMANCE = (("P05", "p05_text_baseline", "Text only"), ("P06", "p06_audio_baseline", "Audio only"),
               ("P07", "p07_visual_baseline", "Visual only"), ("P08", "p08_multimodal_concat_baseline", "T+A+V concatenation (frozen baseline, P09)"),
               ("P21", "p21_gating_model", "Gating model"), ("P22", "p22_attention_model", "Attention model"))
METRICS = ("mae", "pearson", "acc2", "f1")


def performance() -> tuple[list[dict[str, Any]], float]:
    rows, worst = [], 0.0
    for prompt, folder, label in PERFORMANCE:
        d = json.loads((RESULTS / folder / "results.json").read_text(encoding="utf-8"))
        per = d["per_seed"]["test"]
        assert len(per) == len(d["seeds"]) >= 5, prompt
        row = {"prompt": prompt, "model": label, "seeds": len(per), "seed_list": d["seeds"], "run_dir": d["run_dir"]}
        for k in METRICS:
            v = np.array([s[k] for s in per], dtype=np.float64)
            mean, std = float(v.mean()), float(v.std(ddof=1))
            worst = max(worst, abs(mean - d["metrics"]["test"][k]["mean"]), abs(std - d["metrics"]["test"][k]["std"]))
            row[k] = {"mean": mean, "std": std}
        rows.append(row)
    assert worst <= TOL, f"recomputed mean/std differs from the owners' records by {worst}"
    return rows, worst


def rankings(p20: dict[str, Any], p25: dict[str, Any]) -> dict[str, Any]:
    """Spearman and Kendall of every ranking relationship already computed (P20, P23, P25); copied, no p-values."""
    p23 = json.loads((RESULTS / "p23_weight_contribution_gap/wcg.json").read_text(encoding="utf-8"))
    shown = CONVENTIONAL + ("proposed", "random")
    seed = {c: {st: {"estimate": p20["seed_stability"][c][st]["estimate"], "ci": p20["seed_stability"][c][st]["ci"],
                     "seed_pairs_std": p20["seed_stability"][c][st]["seed_pairs_std"]}
                for st in ("spearman", "kendall", "agreement")} for c in shown}
    seed_diff = {st: {v: p20["proposed_minus"][st][v] for v in CONVENTIONAL + ("random",)} for st in ("spearman", "kendall", "agreement")}
    beh = {c: {s: {st: {"estimate": p25["correlations"][c][s][st]["pooled"]["estimate"], "ci": p25["correlations"][c][s][st]["pooled"]["ci"],
                        "seeds_mean": p25["seeds_summary"][c][s][st]["pooled"]["mean"], "seeds_std": p25["seeds_summary"][c][s][st]["pooled"]["std"]}
                   for st in ("spearman", "kendall")} for s in SEVERITIES} for c in shown}
    wcg = {mdl: {c: {m: {st: {k: p23["sample_correlations"][mdl][c][m][st][k] for k in ("estimate", "ci", "seeds_mean", "seeds_std")}
                         for st in ("spearman", "kendall")} for m in MODALITIES} for c in CONVENTIONAL + ("proposed",)}
           for mdl in ("gating", "attention")}
    return {"seed_stability_P20": seed, "seed_stability_proposed_minus_P20": seed_diff,
            "g4_rule_with": {"agreement": p20["g4"]["outcome"], **p20["g4"]["descriptive_same_rule"]},
            "behavioral_pooled_P25": beh, "g5_rule_with": {"spearman": p25["g5"]["outcome"], "kendall": p25["g5"]["descriptive"]["kendall_same_rule"]},
            "weight_vs_contribution_P23": wcg}


AUDIT = (  # prompt, record, bootstrap RNG when the record does not state it (from the code), paired comparisons
    ("P05", "p05_text_baseline/results.json", "derive_seed(0, 'bootstrap', 'P05') (baseline_training.py)", "n/a: no between-condition comparison"),
    ("P06", "p06_audio_baseline/results.json", "derive_seed(0, 'bootstrap', 'P06') (baseline_training.py)", "n/a: no between-condition comparison"),
    ("P07", "p07_visual_baseline/results.json", "derive_seed(0, 'bootstrap', 'P07') (baseline_training.py)", "n/a: no between-condition comparison"),
    ("P08", "p08_multimodal_concat_baseline/results.json", "derive_seed(0, 'bootstrap', 'P08') (baseline_training.py)", "n/a: no between-condition comparison"),
    ("P10", "p10_zero_masking/results.json", "derive_seed(0, 'bootstrap', 'P10') (conventional_runner.py)", "within-row change (intervened − original)"),
    ("P11", "p11_mean_replacement/results.json", "derive_seed(0, 'bootstrap', 'P11') (conventional_runner.py)", "within-row change (intervened − original)"),
    ("P12", "p12_noise_intervention/results.json", "derive_seed(0, 'bootstrap', 'P12') (conventional_runner.py)", "within-row change (intervened − original)"),
    ("P13", "p13_distribution_shift/shift.json", "derive_seed(0, 'bootstrap', 'P13') (p13_distribution_shift.py)", "yes: one resample matrix for every condition"),
    ("P16", "p16_compare_distribution_shift/shift.json", None, "yes: one resample matrix for every condition"),
    ("P17", "p17_semantic_minimality/semantic.json", None, "yes: one resample matrix for every quantity and target"),
    ("P18", "p18_cross_modal_leakage/leakage.json", None, "yes: one resample matrix for every quantity and condition"),
    ("P19", "p19_compute_cmc/cmc.json", None, "yes: one resample matrix for every condition"),
    ("P20", "p20_attribution_stability/stability.json", None, "yes: one resample matrix for every condition"),
    ("P21", "p21_gating_model/results.json", "derive_seed(0, 'bootstrap', 'P21') (p21_gating_model.py)", "n/a: no between-condition comparison"),
    ("P22", "p22_attention_model/results.json", "derive_seed(0, 'bootstrap', 'P22') (p22_attention_model.py)", "n/a: no between-condition comparison"),
    ("P23", "p23_weight_contribution_gap/wcg.json", None, "yes: one resample matrix for every intervention and model"),
    ("P24", "p24_controlled_corruption/degradation.json", None, "within-row change (corrupted − original)"),
    ("P25", "p25_cmc_vs_corruption/behavioral.json", None, "yes: one cluster-bootstrap matrix for every intervention and severity"),
)


def audit() -> list[dict[str, Any]]:
    rows = []
    for prompt, rel, rng, paired in AUDIT:
        d = json.loads((RESULTS / rel).read_text(encoding="utf-8"))
        cfg = yaml.safe_load((PROJECT_ROOT / d["run_dir"] / "config.yaml").read_text(encoding="utf-8"))
        resamples = int(cfg["statistics"]["bootstrap_resamples"])
        if "bootstrap_resamples" in d:
            assert int(d["bootstrap_resamples"]) == resamples, prompt
        if "seeds" in d:
            seeds = len(d["seeds"])
        elif "conditions" in d and "per_seed" in d["conditions"][0]:
            seeds = len(d["conditions"][0]["per_seed"])
        else:
            seeds = None
        rows.append({"prompt": prompt, "record": f"results/{rel}", "run_dir": d["run_dir"], "resamples": resamples,
                     "ci_level": cfg["statistics"]["ci_level"], "ci_type": "percentile", "bootstrap_rng": d.get("bootstrap_seed") or rng,
                     "paired": paired, "seeds": seeds, "meets_1000": resamples >= 1000,
                     "meets_5_seeds": None if seeds is None else seeds >= 5})
    return rows


# ------------------------------------------------------------------------------------------------------------ outputs

def num(v: float, d: int = 3, signed: bool = False) -> str:
    if v is None or not np.isfinite(v):
        return "—"
    s = f"{v:+.{d}f}" if signed else f"{v:.{d}f}"
    return s.replace("-", "−")


DECIMALS = {"ΔMMD²": 4, "Δk-NN shift": 2}


def est_ci(t: dict[str, Any]) -> str:
    d = DECIMALS.get(t["statistic"], 3)
    signed = t["statistic"] not in ("PA",)
    return f"{num(t['estimate'], d, signed)} [{num(t['ci'][0], d, signed)}, {num(t['ci'][1], d, signed)}]"


def eff(t: dict[str, Any]) -> str:
    e = t["effect"]
    if e is None:
        return "—"
    signed, d = e["name"] == "d_z", 2 if e["name"] == "d_z" else 3
    s = f"{e['name']} {num(e['estimate'], d, signed)} [{num(e['ci'][0], d, signed)}, {num(e['ci'][1], d, signed)}]"
    return s + (f" ({e['undefined_draws']} resamples undefined)" if e["undefined_draws"] else "")


SIGN = {"higher": "above {null:g}", "lower": "below {null:g}", "not significant": "n.s."}


def strip(t: dict[str, Any]) -> dict[str, Any]:
    out = {k: v for k, v in t.items() if k != "draws"}
    if t["effect"] is not None:
        out["effect"] = {k: v for k, v in t["effect"].items() if k != "draws"}
    return out


def write_csv(path: Path, tests: list[dict[str, Any]]) -> None:
    rows = []
    for t in tests:
        e = t["effect"] or {}
        rows.append({"family": t["family"], "hypothesis": HYPOTHESIS[t["family"]], "test": t["id"], "label": t["label"],
                     "kind": t["kind"], "statistic": t["statistic"], "versus": t["versus"], "null": t["null"],
                     "required": t["required"], "gate_requires": "not opposite" if t["guard"] else "required direction",
                     "estimate": t["estimate"], "ci_low": t["ci"][0], "ci_high": t["ci"][1], "draws_defined": t["B"],
                     "p": t["p"], "p_holm": t["p_holm"], "ci_result": t["ci_result"], "p_result": t["p_result"],
                     "holm_result": t["holm_result"], "concordant": t["concordant"], "effect": e.get("name"),
                     "effect_estimate": e.get("estimate"), "effect_ci_low": (e.get("ci") or [None, None])[0],
                     "effect_ci_high": (e.get("ci") or [None, None])[1], "effect_rows": e.get("rows"),
                     "effect_undefined_draws": e.get("undefined_draws")})
    pd.DataFrame(rows).to_csv(path, index=False, lineterminator="\n")


def family_table(tests: list[dict[str, Any]]) -> list[str]:
    L = ["| Test | Estimate [95% CI] | p | Holm p | Gate significance (CI) | Effect size [95% CI] |", "|---|---|---|---|---|---|"]
    for t in tests:
        sig = SIGN[t["ci_result"]].format(null=t["null"]) + ("" if t["ci_result"] in ("not significant", t["required"]) else " (opposite)")
        guard = " (guard)" if t["guard"] else ""
        L.append(f"| {t['label']}{guard} | {est_ci(t)} | {fmt_p(t['p'], t['B'])} | {fmt_p(t['p_holm'], t['B'])} | {sig} | {eff(t)} |")
    return L


FAMILY_TITLE = {"G1": "G1 (H1): distribution shift, P16", "G2": "G2 (H2): semantic minimality, P17",
                "G3": "G3 (H2): cross-modal leakage, P18", "G4": "G4 (H3): attribution stability, P20",
                "G5": "G5 (H4): CMC against corruption sensitivity, P25"}
FAMILY_NOTE = {
    "G1": "ΔMMD² = MMD²(proposed) − MMD²(conventional), z-space; < 0 means the proposed replacement shifts the distribution less. Relative reduction = 1 − MMD²(proposed)/MMD²(conventional). The k-NN tests are the gate's secondary guard (must not be significantly > 0); d_z over the 457 per-row paired differences.",
    "G2": "Label units: CH-SIMS unimodal labels in [−1, 1], used as semantic supervision (SR5). (a) target change above random, (b) drift below random, (c) target change above the own drift. d_z over the 457 per-row paired differences.",
    "G3": "Probe units: frozen train-only cross-modal ridge probes. < 0 means less leakage than a random training replacement. d_z over the 457 per-row paired differences.",
    "G4": "PA = pairwise ranking agreement of the per-row modality ranking between two of the 5 frozen seed models (chance 0.5). d_z over the rows where both per-row PAs are defined (noise has 12 undefined rows).",
    "G5": "Spearman ρ between CMC and corruption sensitivity, cluster bootstrap by test row. A correlation is itself a standardized effect size, so no further effect size is added. (c) is the gate's within-modality guard (must not be significantly < 0)."}


def write_report(path: Path, res: dict[str, Any], tests: list[dict[str, Any]], version: str) -> None:
    fams = VERSIONS[version]
    L = [f"# P27 — Statistical analysis · {VERSION_TITLE[version]}", "",
         f"Run `{res['run_dir']}`, commit `{(res['git_commit'] or '')[:12]}`. Definitions: `{PLAN}` (pre-registered in commit "
         f"`{res['plan_commit']}`). CH-SIMS test set, 457 rows, primary frozen model (seed 0) unless stated.", "",
         "Every confirmatory comparison is a test inside a pre-registered gate rule; one family per gate. Bootstrap draws were "
         "rebuilt with the owning prompt's inputs, code and RNG (1,000 resamples), and every estimate and CI reproduces the "
         f"owning prompt's record (max |difference| {max(res['verification']['max_abs_difference'].values()):.1e} over "
         f"{sum(res['verification']['values_checked'].values())} values). p = two-sided percentile-bootstrap p-value "
         "(CI inversion, add-one; floor 2/1,001 ≈ 0.002). Holm = Holm–Bonferroni within the family. No gate outcome is "
         "re-judged: the gates use the CI.", "",
         "## H1–H4 summary", "",
         "| Hypothesis | Gate(s) as recorded | Verdict | Tests in the required direction / opposite / n.s. | Smallest effect in the required direction | Robust to Holm? | Main caveat |",
         "|---|---|---|---|---|---|---|"]
    for v in res["verdicts"]:
        c = v["counts"]
        se = v["smallest_effect"]
        se_s = "—" if se is None else f"{se['label']}: {se['name']} {num(se['estimate'], 3, se['name'] in ('d_z', 'Δρ', 'ΔPA'))} [{num(se['ci'][0], 3, se['name'] in ('d_z', 'Δρ', 'ΔPA'))}, {num(se['ci'][1], 3, se['name'] in ('d_z', 'Δρ', 'ΔPA'))}]"
        gates = ", ".join(f"{g} {o}" for g, o in v["gates"].items())
        holm_s = "yes" if v["robust_to_holm"] else "no: " + ", ".join(f"{g} → {o}" for g, o in v["gates_holm"].items() if o != v["gates"][g])
        L.append(f"| **{v['hypothesis']}** | {gates} | **{v['verdict']}** ({v['scope']}) | {c['required_direction']} / {c['opposite_direction']} / {c['neither']} of {c['tests']} | {se_s} | {holm_s} | {v['caveat']} |")
    L += ["", "Verdict rule (plan §7): every gate PASS → supported; any gate FAIL → not supported; otherwise inconclusive. "
          "A part of a hypothesis that no gate tested is \"not tested\". H4 is not supported by decision 7; G2/G3 are recorded "
          "under decision 3.", ""]
    for g in fams:
        ft = [t for t in tests if t["family"] == g]
        L += [f"## {FAMILY_TITLE[g]}", "", FAMILY_NOTE[g], ""] + family_table(ft) + [""]
        o = res["gates"][g]
        L += [f"Gate rule with the CI: **{o['recomputed_ci']}** (recorded {o['recorded']}). With Holm-adjusted p < 0.05: "
              f"**{o['recomputed_holm']}** (descriptive). Discordant CI/p decisions: "
              f"{', '.join(o['discordant']) if o['discordant'] else 'none'}.", ""]
    rk = res["rankings"]
    L += ["## Ranking relationships: Spearman and Kendall (copied from the owning prompts, no p-values added)", "",
          "**Seed stability of the per-row modality ranking** (P20, Table 8; mean over the 10 seed-model pairs and 457 rows [95% CI]).", "",
          "| Intervention | Spearman ρ | Kendall τ_b | PA | proposed − this: ρ / τ_b / PA |", "|---|---|---|---|---|"]
    for c in CONVENTIONAL + ("proposed", "random"):
        s = rk["seed_stability_P20"][c]
        cell = lambda st: f"{num(s[st]['estimate'])} [{num(s[st]['ci'][0])}, {num(s[st]['ci'][1])}]"  # noqa: E731
        diff = "—" if c == "proposed" else " / ".join(num(rk["seed_stability_proposed_minus_P20"][st][c]["difference"], 3, True)
                                                    for st in ("spearman", "kendall", "agreement"))
        L.append(f"| {LABEL.get(c, c)} | {cell('spearman')} | {cell('kendall')} | {cell('agreement')} | {diff} |")
    L += ["", f"The G4 rule gives {rk['g4_rule_with']['agreement']} with PA, {rk['g4_rule_with']['spearman']} with Spearman and "
          f"{rk['g4_rule_with']['kendall']} with Kendall (P20).", "",
          "**CMC against corruption sensitivity, pooled** (P25, Table 9; primary model [95% CI]; 5-seed mean ± std).", "",
          "| Intervention | Severity | Spearman ρ | Kendall τ_b | ρ, 5 seeds | τ_b, 5 seeds |", "|---|---|---|---|---|---|"]
    for c in CONVENTIONAL + ("proposed", "random"):
        for s in SEVERITIES:
            b = rk["behavioral_pooled_P25"][c][s]
            L.append(f"| {LABEL.get(c, c)} | {s} | {num(b['spearman']['estimate'], 3, True)} [{num(b['spearman']['ci'][0], 3, True)}, "
                     f"{num(b['spearman']['ci'][1], 3, True)}] | {num(b['kendall']['estimate'], 3, True)} [{num(b['kendall']['ci'][0], 3, True)}, "
                     f"{num(b['kendall']['ci'][1], 3, True)}] | {num(b['spearman']['seeds_mean'], 3, True)} ± {num(b['spearman']['seeds_std'])} | "
                     f"{num(b['kendall']['seeds_mean'], 3, True)} ± {num(b['kendall']['seeds_std'])} |")
    L += ["", f"The G5 rule gives {rk['g5_rule_with']['spearman']} with Spearman and {rk['g5_rule_with']['kendall']} with Kendall (P25).", "",
          "**Learned weight against counterfactual contribution, per modality** (P23, descriptive agreement diagnostic; Spearman ρ / "
          "Kendall τ_b across test rows, primary model).", "",
          "| Model | Intervention | Text ρ / τ_b | Audio ρ / τ_b | Visual ρ / τ_b |", "|---|---|---|---|---|"]
    for mdl in ("gating", "attention"):
        for c in CONVENTIONAL + ("proposed",):
            w = rk["weight_vs_contribution_P23"][mdl][c]
            L.append(f"| {mdl} | {LABEL.get(c, c)} | " + " | ".join(
                f"{num(w[m]['spearman']['estimate'], 3, True)} / {num(w[m]['kendall']['estimate'], 3, True)}" for m in MODALITIES) + " |")
    L += ["", "## Final model performance: mean ± std over 5 seeds (test, 457 rows)", "",
          "| Model | Prompt | MAE ↓ | Pearson r ↑ | Acc-2 ↑ | F1 ↑ |", "|---|---|---|---|---|---|"]
    for r in res["performance"]:
        L.append(f"| {r['model']} | {r['prompt']} | " + " | ".join(f"{r[k]['mean']:.3f} ± {r[k]['std']:.3f}" for k in METRICS) + " |")
    L += ["", f"Recomputed from the per-seed values (std with ddof = 1) and equal to the owners' records (max |difference| "
          f"{res['performance_check_max_abs']:.1e}). Seeds 0–4 for every model.", "",
          "## Statistical-plan compliance audit (problem statement §7)", "",
          "| Prompt | Resamples | CI | Bootstrap RNG | Paired comparisons | Seeds |", "|---|---|---|---|---|---|"]
    for a in res["audit"]:
        L.append(f"| {a['prompt']} | {a['resamples']:,} | {a['ci_type']} {a['ci_level']:.0%} | `{a['bootstrap_rng']}` | {a['paired']} | "
                 f"{'— (no model run)' if a['seeds'] is None else a['seeds']} |")
    L += ["", "Every prompt used 1,000 resamples (≥ 1,000 required) and every multi-seed result uses 5 seeds (≥ 5 required). No "
          "threshold or corruption strength was chosen on test data (P14 chose ε on validation, P24 fixed the severities in its "
          "pre-registered spec).", "",
          "## Notes", "",
          "- p-values are reported for the confirmatory tests only. Comparisons that the owning prompts pre-registered as "
          "descriptive (for example proposed − random in P19, P20 and P25) keep their CIs and get no p-value. \"Not "
          "distinguishable from random\" means the CI contains 0; it is not evidence of equivalence (no equivalence margin "
          "was pre-registered).",
          "- A PASS needs every test of its family to reject (an intersection–union test), so it needs no multiplicity "
          "adjustment; a FAIL is a union of tests and is not protected. The Holm column shows how much each conclusion "
          "depends on that.",
          "- Contribution estimates are counterfactual contribution estimates and the correlations are agreement diagnostics, "
          "not causal effects (SR4).", ""]
    path.write_text("\n".join(L), encoding="utf-8", newline="\n")


def short_label(t: dict[str, Any]) -> str:
    """Row label inside a figure panel, without what the panel title already says."""
    lab, k = t["label"], t["kind"]
    if t["family"] == "G5":
        if k == "a":
            return lab.split(", ")[-1]
        return lab.replace("(b) pooled Δρ, ", "") if k == "b" else lab.replace("(c) ", "").replace(" Δρ_m, medium", "")
    if t["family"] == "G4":
        return "PA(proposed)" if k == "floor" else lab.split(": ", 1)[-1]
    if t["family"] == "G3":
        return lab.replace(": leakage, proposed − random", "")
    return lab.replace(" (k-NN)", "")


def figure(tests: list[dict[str, Any]], version: str, fig_dir: Path) -> str:
    """Forest plot: one panel per gate family, each in its own units; filled = significant after Holm, hollow =
    significant unadjusted only, small grey = not significant."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    panels = []
    for g in VERSIONS[version]:
        ft = [t for t in tests if t["family"] == g]
        if g == "G1":
            panels += [("G1 (H1) · ΔMMD², primary", [t for t in ft if t["kind"] == "primary"]),
                       ("G1 (H1) · Δk-NN shift, secondary guard", [t for t in ft if t["kind"] == "secondary"])]
        elif g == "G4":
            panels += [("G4 (H3) · ΔPA", [t for t in ft if t["kind"] == "difference"]),
                       ("G4 (H3) · PA(proposed) vs chance 0.5", [t for t in ft if t["kind"] == "floor"])]
        elif g == "G5":
            panels += [("G5 (H4) · (a) pooled ρ(proposed) vs 0", [t for t in ft if t["kind"] == "a"]),
                       ("G5 (H4) · (b) pooled Δρ", [t for t in ft if t["kind"] == "b"]),
                       ("G5 (H4) · (c) within-modality Δρ_m, medium (guard)", [t for t in ft if t["kind"] == "c"])]
        elif g == "G2":
            panels += [("G2 (H2) · semantic minimality, label units", ft)]
        else:
            panels += [("G3 (H2) · leakage, proposed − random, probe units", ft)]
    heights = [max(len(p[1]), 1) * 0.28 + 0.75 for p in panels]
    fig, axes = plt.subplots(len(panels), 1, figsize=(9.6, sum(heights) + 1.0), gridspec_kw={"height_ratios": heights})
    fig.patch.set_facecolor(SURFACE)
    for ax, (title, ft) in zip(np.atleast_1d(axes), panels):
        ax.set_facecolor(SURFACE)
        ys = np.arange(len(ft))[::-1]
        null = ft[0]["null"]
        ax.axvline(null, color=AXIS, linewidth=1.0, zorder=1)
        for y, t in zip(ys, ft):
            color = COLORS.get(t["versus"], COLORS["proposed"])
            sig_holm, sig = t["holm_result"] != "not significant", t["ci_result"] != "not significant"
            ax.plot(t["ci"], [y, y], color=color if sig else MUTED, linewidth=2.0, solid_capstyle="round", zorder=2)
            ax.plot([t["estimate"]], [y], marker="o", markersize=7, zorder=3, linestyle="none",
                    markerfacecolor=color if sig_holm else SURFACE, markeredgecolor=color if sig else MUTED, markeredgewidth=1.6)
            ax.annotate(f"p {fmt_p(t['p'], t['B'])} · Holm {fmt_p(t['p_holm'], t['B'])}", xy=(1.0, y), xycoords=("axes fraction", "data"),
                        xytext=(6, 0), textcoords="offset points", va="center", ha="left", fontsize=7, color=INK_2)
        ax.set_yticks(ys)
        ax.set_yticklabels([short_label(t) for t in ft], fontsize=7.5, color=INK)
        ax.set_title(title, loc="left", fontsize=9, color=INK, pad=4)
        ax.tick_params(axis="x", labelsize=7.5, colors=INK_2)
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="x", color=GRID, linewidth=0.6)
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(AXIS)
        ax.set_ylim(-0.7, len(ft) - 0.3)
    present = {t["versus"] for t in tests}
    handles = [Line2D([], [], marker="o", linestyle="none", markerfacecolor=COLORS[k], markeredgecolor=COLORS[k], markersize=7,
                      label=f"vs {LABEL[k]}") for k in ("zero", "mean", "noise_medium", "random") if k in present]
    handles += [Line2D([], [], marker="o", linestyle="none", markerfacecolor=COLORS["proposed"], markeredgecolor=COLORS["proposed"],
                       markersize=7, label="proposed vs a fixed null / own drift"),
                Line2D([], [], marker="o", linestyle="none", markerfacecolor=SURFACE, markeredgecolor=INK_2, markersize=7,
                       label="significant without Holm only"),
                Line2D([], [], marker="o", linestyle="none", markerfacecolor=SURFACE, markeredgecolor=MUTED, markersize=7,
                       label="not significant (grey)")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.01, 1.0), ncol=4, fontsize=7.5, frameon=False, labelcolor=INK_2)
    fig.text(0.01, 0.004, "Points: estimate on 457 CH-SIMS test rows; bars: 95% percentile CI from the owning prompt's 1,000 paired "
             "resamples (reproduced exactly).\nFilled = significant after Holm within the gate family. Each panel has its own units; "
             "the vertical line is the null value.", fontsize=7, color=MUTED, linespacing=1.5)
    fig.tight_layout(rect=(0, 0.025, 0.86, 0.96))
    name = f"statistical_tests_{version}.png"
    fig.savefig(fig_dir / name, dpi=200, facecolor=SURFACE)
    plt.close(fig)
    return f"figures/p27_statistical_analysis/{name}"


# ---------------------------------------------------------------------------------------------------------------- main

def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: {TITLE}"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "stats", config) as run:
        log = run.logger
        resamples = int(config["statistics"]["bootstrap_resamples"])
        assert resamples >= 1000
        records, shas = {}, {}
        for g, (prompt, rel, _) in SOURCES.items():
            records[g], shas[f"results/{rel}"] = load_json(rel)
        check = Verifier()
        builders = {"G1": family_g1, "G2": family_g2, "G3": family_g3, "G4": family_g4, "G5": family_g5}
        tests: list[dict[str, Any]] = []
        for g, build in builders.items():
            ft = build(records[g], resamples, check)
            log.info("%s: %d tests rebuilt; %d values reproduce %s (max |difference| %.1e)", g, len(ft), check.count[g],
                     SOURCES[g][0], check.max[g])
            tests += ft
        finish(tests)

        gates = {}
        for g in builders:
            ft = [t for t in tests if t["family"] == g]
            recorded = records[g][SOURCES[g][2]]["outcome"]
            rec_ci, rec_holm = gate_rule(g, ft, "ci_result"), gate_rule(g, ft, "holm_result")
            assert rec_ci == recorded, f"{g}: the gate rule recomputed with the CI gives {rec_ci}, recorded {recorded}"
            gates[g] = {"recorded": recorded, "recomputed_ci": rec_ci, "recomputed_holm": rec_holm,
                        "counts_ci": counts(ft), "counts_holm": counts(ft, "holm_result"),
                        "discordant": [t["id"] for t in ft if not t["concordant"]], "source": SOURCES[g][0]}
            log.info("%s: recorded %s, CI rule %s, Holm rule %s; %s; discordant %s", g, recorded, rec_ci, rec_holm,
                     gates[g]["counts_ci"], gates[g]["discordant"])
            for t in ft:
                log.info("  %-28s %+.4f [%+.4f, %+.4f] p %.4f holm %.4f %s%s", t["id"], t["estimate"], *t["ci"], t["p"], t["p_holm"],
                         t["ci_result"], "" if t["effect"] is None else f" | {t['effect']['name']} {t['effect']['estimate']:+.3f}")
                run.log_metrics(test=t["id"], estimate=t["estimate"], p=t["p"], p_holm=t["p_holm"])

        verdicts = []
        for h, gs in HYP_GATES.items():
            ft = [t for t in tests if t["family"] in gs]
            v = verdict([gates[g]["recorded"] for g in gs])
            vh = verdict([gates[g]["recomputed_holm"] for g in gs])
            se = [smallest_effect(g, [t for t in tests if t["family"] == g]) for g in gs]
            verdicts.append({"hypothesis": h, "text": HYP_TEXT[h], "gates": {g: gates[g]["recorded"] for g in gs},
                             "gates_holm": {g: gates[g]["recomputed_holm"] for g in gs}, "verdict": v, "verdict_under_holm": vh,
                             "robust_to_holm": all(gates[g]["recomputed_holm"] == gates[g]["recorded"] for g in gs),
                             "scope": SCOPE_NOTE[h], "counts": counts(ft), "smallest_effect": next((s for s in se if s), None),
                             "caveat": CAVEAT[h], "versions": ["all_rq"] if h == "H2" else ["main", "all_rq"]})
            log.info("%s: %s (gates %s; Holm %s)", h, v, verdicts[-1]["gates"], verdicts[-1]["gates_holm"])

        perf, perf_check = performance()
        rk = rankings(records["G4"], records["G5"])
        aud = audit()
        assert all(a["meets_1000"] for a in aud) and all(a["meets_5_seeds"] in (True, None) for a in aud)

        fig_dir = output_dir("figures", PROMPT, SLUG)
        base = output_dir("results", PROMPT, SLUG)
        for version, fams in VERSIONS.items():
            out = base if version == "main" else base / "all_rq"
            out.mkdir(parents=True, exist_ok=True)
            vt = [t for t in tests if t["family"] in fams]
            hyps = {HYPOTHESIS[g] for g in fams}
            res = {"prompt": PROMPT, "title": TITLE, "version": version, "version_title": VERSION_TITLE[version],
                   "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(), "git_commit": run.meta["environment"]["git"]["commit"],
                   "plan": PLAN, "plan_commit": PLAN_COMMIT, "test_rows": 457, "bootstrap_resamples": resamples,
                   "p_value": "two-sided percentile-bootstrap (CI inversion, add-one): min(1, 2*min(1+#{d<=null}, 1+#{d>=null})/(B+1))",
                   "multiplicity": "Holm-Bonferroni within each gate family; gate rules re-applied with Holm-adjusted p < 0.05 (descriptive)",
                   "inputs_sha256": shas,
                   "verification": {"tolerance": TOL, "max_abs_difference": {g: check.max[g] for g in fams},
                                    "values_checked": {g: check.count[g] for g in fams},
                                    **({"g3_probes": "frozen P18 coefficients (leakage_probes.json); refit cross-check max |coef difference| "
                                        f"{REFIT['max_abs_coef_difference']:.1e}"} if "G3" in fams else {})},
                   "gates": {g: gates[g] for g in fams}, "verdicts": [v for v in verdicts if v["hypothesis"] in hyps],
                   "tests": [strip(t) for t in vt], "rankings": rk, "performance": perf,
                   "performance_check_max_abs": perf_check, "audit": aud}
            res["figure"] = figure(vt, version, fig_dir)
            write_json(out / "statistics.json", res)
            write_csv(out / "tests.csv", vt)
            pd.DataFrame([{"hypothesis": v["hypothesis"], "gates": "; ".join(f"{g} {o}" for g, o in v["gates"].items()),
                           "verdict": v["verdict"], "scope": v["scope"], "required_direction": v["counts"]["required_direction"],
                           "opposite_direction": v["counts"]["opposite_direction"], "not_significant": v["counts"]["neither"],
                           "tests": v["counts"]["tests"], "gates_under_holm": "; ".join(f"{g} {o}" for g, o in v["gates_holm"].items()),
                           "robust_to_holm": v["robust_to_holm"], "caveat": v["caveat"]} for v in res["verdicts"]]
                         ).to_csv(out / "verdicts.csv", index=False, lineterminator="\n")
            pd.DataFrame([{"prompt": r["prompt"], "model": r["model"], "seeds": r["seeds"],
                           **{f"{k}_{s}": r[k][s] for k in METRICS for s in ("mean", "std")}} for r in perf]
                         ).to_csv(out / "performance.csv", index=False, lineterminator="\n")
            write_report(out / "report.md", res, vt, version)
            log.info("%s version written to %s", version, out)
        return 0


if __name__ == "__main__":
    sys.exit(main())
