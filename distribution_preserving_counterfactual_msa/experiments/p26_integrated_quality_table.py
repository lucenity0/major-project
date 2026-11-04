"""P26: the integrated intervention-quality table (problem statement Experiment 14), by analysis/INTEGRATED_TABLE_SPEC.md,
which was pre-registered in its own commit before this script existed.

- For each intervention and modality, copies the estimates [95% CI] that the owning prompts already reported:
  distribution shift (P16), target semantic change and non-target drift (P17), cross-modal leakage (P18), attribution
  stability (P20) and behavioral correlation (P25). Each dimension is shown with its gate's primary statistic, plus the
  owning prompt's per-modality statistic where the primary one is not per modality (spec section 1).
- Markers copy the owning prompts' paired differences "proposed - X" (spec section 4).
- No statistic is computed, no model is run, no bootstrap is drawn and no data split is read. No composite score is
  formed: each dimension keeps its own statistic, units and axis.
- Two versions (supervisor decision 4): main (RQ1, RQ3, RQ4) in the results folder, all-RQ (adds RQ2) in all_rq/.

    .venv/Scripts/python -m experiments.p26_integrated_quality_table
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from analysis.integrated import BETTER, NOT_SIGNIFICANT, WORSE, cell, marker
from common import ch_sims
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir

PROMPT, SLUG, TITLE = "P26", "integrated_quality_table", "Build the integrated intervention-quality table"
RESULTS = PROJECT_ROOT / "results"
SPEC = "analysis/INTEGRATED_TABLE_SPEC.md"
TEST_ROWS = 457
MODALITIES = ("text", "audio", "visual")
SEVERITIES = ("mild", "medium", "severe")
OCCLUDED = {"mild": 25, "medium": 50, "severe": 75}
CONDITIONS = ("zero", "mean", "noise_mild", "noise_medium", "noise_severe", "proposed", "random")
SHOWN = ("zero", "mean", "noise_medium", "proposed", "random")          # table columns (spec section 2)
NOISES = ("noise_mild", "noise_medium", "noise_severe")
LABEL = {"zero": "Zero", "mean": "Mean", "noise_mild": "Noise (mild)", "noise_medium": "Noise (medium)",
         "noise_severe": "Noise (severe)", "proposed": "Proposed", "random": "Random training (reference)"}
HEAD = {**LABEL, "proposed": "**Proposed**", "random": "*Random (reference)*"}
NAME = {"text": "Text", "audio": "Audio", "visual": "Visual"}
VERSIONS = {"main": "Main version (RQ1, RQ3, RQ4)", "all_rq": "All-RQ version (RQ1–RQ4)"}
ARROW = {"up": "↑", "down": "↓"}
COLORS = {"zero": "#2a78d6", "mean": "#eb6834", "noise_medium": "#1baf7a", "proposed": "#eda100", "random": "#e87ba4"}  # P16 slots
INK, INK_2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"

# prompt -> (results folder, JSON record, CSV files, gate key in the JSON, gate name)
SOURCES = {
    "P16": ("p16_compare_distribution_shift", "shift.json", ("shift_table.csv", "paired_differences.csv"), "gate_g1", "G1"),
    "P17": ("p17_semantic_minimality", "semantic.json", ("semantic_table.csv", "g2_conditions.csv"), "gate_g2", "G2"),
    "P18": ("p18_cross_modal_leakage", "leakage.json", ("leakage_table.csv", "paired_differences.csv"), "gate_g3", "G3"),
    "P20": ("p20_attribution_stability", "stability.json", ("stability_table.csv", "sample_reproducibility.csv"), "g4", "G4"),
    "P25": ("p25_cmc_vs_corruption", "behavioral.json", ("behavioral_table.csv", "differences.csv"), "g5", "G5"),
}
GATE_NOTE = {"G2": "recorded, not blocking (decision 3)", "G3": "recorded, not blocking (decision 3)",
             "G5": "recorded; H4 not supported (decision 7)"}


def dim(label: str, statistic: str, short: str, direction: str, source: str, gate: str | None = None, decimals: int = 3,
        signed: bool = False, table: bool = True, main: bool = True, role: str = "descriptive") -> dict[str, Any]:
    return {"label": label, "statistic": statistic, "short": short, "direction": direction, "source": source, "gate": gate,
            "decimals": decimals, "signed": signed, "in_table": table, "main": main, "role": role}


# Spec section 1, in the order of the research chain. table=False rows are secondary statistics (machine-readable only).
DIMS: dict[str, dict[str, Any]] = {
    "shift": dim("Distribution shift", "MMD²_u, RBF kernel, training-normalized z-space (SHIFT_METRICS.md)", "MMD²",
                 "down", "P16", "G1", decimals=4, role="G1 primary"),
    "target_change": dim("Target semantic change", "mean |l_m(c) − l_m(x)|, CH-SIMS unimodal label of the target modality",
                         "label-based", "up", "P17", "G2", main=False, role="G2 (a)"),
    "target_change_probe": dim("Target change, probe-based", "mean |p_m→m(z_m(y)) − p_m→m(z_m(x))|, own-modality probe "
                               "(P14's selection probe; partly circular for the proposed intervention)", "own probe",
                               "up", "P18", main=False),
    "drift": dim("Non-target semantic drift", "mean |l_k(c) − l_k(x)|, k ≠ m, CH-SIMS unimodal labels", "label-based",
                 "down", "P17", "G2", main=False, role="G2 (b)"),
    "leakage": dim("Cross-modal leakage", "mean |p_m→k(z_m(y)) − p_m→k(z_m(x))|, k ≠ m, frozen cross-modal ridge probes",
                   "cross-modal probe", "down", "P18", "G3", main=False, role="G3"),
    "stability_modality": dim("Attribution stability, per modality", "Spearman ρ of the per-row CMC_m between two frozen "
                              "seed models, mean over the 10 seed pairs (STABILITY_SPEC §7)", "ρ of CMC_m across seeds",
                              "up", "P20"),
    "stability_ranking": dim("Attribution stability, modality ranking", "pairwise ranking agreement PA of the per-row "
                             "modality ranking across the 10 seed-model pairs; chance 0.5 (STABILITY_SPEC §4)",
                             "ranking agreement PA", "up", "P20", "G4", role="G4 primary"),
    "behavioral_pooled": dim("Behavioral correlation, pooled", "Spearman ρ(CMC, corruption sensitivity) over the 1,371 "
                             "pooled (test row, modality) pairs", "Spearman ρ, pooled", "up", "P25", "G5", signed=True,
                             role="G5 primary"),
    "behavioral_modality": dim("Behavioral correlation, per modality", "Spearman ρ_m(CMC, corruption sensitivity) over the "
                               "457 rows of one modality; G5's guard (c) uses it at the medium severity", "Spearman ρ_m", "up", "P25",
                               signed=True, role="G5 secondary"),
    # secondary statistics, machine-readable file and report only (spec section 1)
    "shift_knn": dim("k-NN distance shift", "mean d₅(intervened) − d₅(original), z-units", "k-NN shift", "down", "P16",
                     decimals=2, signed=True, table=False, role="G1 secondary"),
    "flip_rate": dim("Target-label sign-flip rate", "share of rows where sign(l_m(c)) ≠ sign(l_m(x))", "flip rate", "up",
                     "P17", table=False, main=False),
    "stability_modality_kendall": dim("Attribution stability, per modality", "Kendall τ_b of CMC_m between seed models",
                                      "τ_b of CMC_m across seeds", "up", "P20", table=False),
    "stability_ranking_spearman": dim("Attribution stability, modality ranking", "Spearman ρ of the modality ranking "
                                      "across seed models", "Spearman ρ", "up", "P20", table=False),
    "stability_ranking_kendall": dim("Attribution stability, modality ranking", "Kendall τ_b of the modality ranking "
                                     "across seed models", "Kendall τ_b", "up", "P20", table=False),
    "behavioral_pooled_kendall": dim("Behavioral correlation, pooled", "Kendall τ_b(CMC, CS), pooled", "Kendall τ_b, pooled",
                                     "up", "P25", signed=True, table=False),
    "behavioral_modality_kendall": dim("Behavioral correlation, per modality", "Kendall τ_b(CMC, CS) within one modality",
                                       "Kendall τ_b", "up", "P25", signed=True, table=False),
}


def val(estimate: Any, lo: Any, hi: Any) -> dict[str, Any]:
    return {"estimate": float(estimate), "ci": [float(lo), float(hi)]}


def vs(difference: Any, lo: Any, hi: Any, result: Any) -> dict[str, Any]:
    return {"difference": float(difference), "ci": [float(lo), float(hi)], "result": str(result)}


def one(df: pd.DataFrame, **match: Any) -> pd.Series:
    """The single row of `df` matching every column = value."""
    mask = pd.Series(True, index=df.index)
    for k, v in match.items():
        mask &= df[k] == v
    hit = df[mask]
    assert len(hit) == 1, (match, len(hit))
    return hit.iloc[0]


class Table:
    def __init__(self) -> None:
        self.rows: list[dict[str, Any]] = []

    def add(self, key: str, scope: str, scope_label: str, values: dict[str, dict], versus: dict[str, dict] | None = None) -> None:
        meta, versus = DIMS[key], versus or {}
        assert set(values) <= set(CONDITIONS) and set(versus) <= set(CONDITIONS) - {"proposed"}, (key, scope)
        assert "proposed" in values, (key, scope)
        cells = {}
        for c in CONDITIONS:
            v = values.get(c)
            d = versus.get(c)
            mark = marker(d["ci"], meta["direction"], d["result"]) if (d and meta["in_table"]) else None
            if d and not meta["in_table"]:
                marker(d["ci"], meta["direction"], d["result"])   # still check the source label against its CI
            cells[c] = {"estimate": None if v is None else v["estimate"], "ci": None if v is None else v["ci"],
                        "versus": d, "marker": mark}
        self.rows.append({"dimension": key, "scope": scope, "scope_label": scope_label, "cells": cells})


def load_sources() -> tuple[dict[str, Any], dict[str, dict], dict[str, dict[str, pd.DataFrame]]]:
    records, info, csv = {}, {}, {}
    for p, (folder, record, tables, gate_key, gate) in SOURCES.items():
        base = RESULTS / folder
        rec = json.loads((base / record).read_text(encoding="utf-8"))
        assert rec["prompt"] == p and int(rec["test_rows"]) == TEST_ROWS, (p, rec.get("prompt"), rec.get("test_rows"))
        records[p] = rec
        csv[p] = {t: pd.read_csv(base / t) for t in tables}
        files = {f: {"path": f"results/{folder}/{f}", "sha256": ch_sims.sha256_file(base / f)} for f in (record, *tables)}
        info[p] = {"title": rec.get("title"), "run_id": rec["run_id"], "run_dir": rec.get("run_dir"),
                   "git_commit": rec.get("git_commit"), "gate": gate, "gate_outcome": rec[gate_key]["outcome"],
                   "files": files}
    return records, info, csv


def build(records: dict[str, Any], csv: dict[str, dict[str, pd.DataFrame]]) -> Table:
    t = Table()
    # P16: distribution shift
    st, pd16 = csv["P16"]["shift_table.csv"], csv["P16"]["paired_differences.csv"]
    pd16 = pd16[pd16["analysis"] == "main"]
    for m in MODALITIES:
        rows = {c: one(st, modality=m, condition=c) for c in CONDITIONS}
        diffs = {v: one(pd16, modality=m, versus=v) for v in pd16.loc[pd16["modality"] == m, "versus"]}
        t.add("shift", m, NAME[m], {c: val(r.mmd2, r.mmd2_ci_low, r.mmd2_ci_high) for c, r in rows.items()},
              {v: vs(d.delta_mmd2, d.delta_mmd2_ci_low, d.delta_mmd2_ci_high, d.mmd2_result) for v, d in diffs.items()})
        t.add("shift_knn", m, NAME[m], {c: val(r.knn_shift, r.knn_shift_ci_low, r.knn_shift_ci_high) for c, r in rows.items()},
              {v: vs(d.delta_knn, d.delta_knn_ci_low, d.delta_knn_ci_high, d.knn_result) for v, d in diffs.items()})

    # P17: target change, drift and flip rate (proposed and random only; undefined for zero, mean and noise)
    sm, g2 = csv["P17"]["semantic_table.csv"], csv["P17"]["g2_conditions.csv"]
    sm, g2 = sm[sm["analysis"] == "main"], g2[g2["analysis"] == "main"]
    lab = lambda m, rep, q: (lambda r: val(r.estimate, r.ci_low, r.ci_high))(one(sm, target=m, replacement=rep, quantity=q))
    for m in MODALITIES:
        a = one(g2, target=m, condition="a")
        t.add("target_change", m, NAME[m], {rep: lab(m, rep, "target_change") for rep in ("proposed", "random")},
              {"random": vs(a.difference, a.ci_low, a.ci_high, a.result)})
        t.add("flip_rate", m, NAME[m], {rep: lab(m, rep, "flip_rate") for rep in ("proposed", "random")})
    for m in MODALITIES:
        for k in MODALITIES:
            if k != m:
                b = one(g2, target=m, condition="b", k=k)
                t.add("drift", f"{m}>{k}", f"{NAME[m]} → {k}", {rep: lab(m, rep, f"drift_{k}") for rep in ("proposed", "random")},
                      {"random": vs(b.difference, b.ci_low, b.ci_high, b.result)})

    # P18: probe-based target change (descriptive, no paired differences) and cross-modal leakage
    lt, pd18 = csv["P18"]["leakage_table.csv"], csv["P18"]["paired_differences.csv"]
    lt, pd18 = lt[lt["analysis"] == "main"], pd18[pd18["analysis"] == "main"]
    leak = lambda m, c, q: (lambda r: val(r.estimate, r.ci_low, r.ci_high))(one(lt, target=m, condition=c, quantity=q))
    for m in MODALITIES:
        t.add("target_change_probe", m, NAME[m], {c: leak(m, c, "probe_target_change") for c in CONDITIONS})
    for m in MODALITIES:
        for k in MODALITIES:
            if k != m:
                d = pd18[(pd18["target"] == m) & (pd18["k"] == k)]
                t.add("leakage", f"{m}>{k}", f"{NAME[m]} → {k}", {c: leak(m, c, f"leakage_{k}") for c in CONDITIONS},
                      {v: vs(r.difference, r.ci_low, r.ci_high, r.result) for v, r in zip(d["versus"], d.itertuples())})

    # P20: per-modality sample-level reproducibility (descriptive) and seed stability of the modality ranking (G4)
    sr, stb, pm = csv["P20"]["sample_reproducibility.csv"], csv["P20"]["stability_table.csv"], records["P20"]["proposed_minus"]
    for key, stat in (("stability_modality", "spearman"), ("stability_modality_kendall", "kendall")):
        for m in MODALITIES:
            t.add(key, m, NAME[m], {c: (lambda r: val(r.estimate, r.ci_low, r.ci_high))(one(sr, condition=c, modality=m, statistic=stat))
                                    for c in CONDITIONS})
    for key, stat in (("stability_ranking", "agreement"), ("stability_ranking_spearman", "spearman"),
                      ("stability_ranking_kendall", "kendall")):
        t.add(key, "all", "All three modalities",
              {c: (lambda r: val(r.estimate, r.ci_low, r.ci_high))(one(stb, condition=c, statistic=stat)) for c in CONDITIONS},
              {v: vs(d["difference"], *d["ci"], d["result"]) for v, d in pm[stat].items()})

    # P25: behavioral correlation, pooled (G5) and within each modality
    bt, df = csv["P25"]["behavioral_table.csv"], csv["P25"]["differences.csv"]
    for stat, pooled, within in (("spearman", "behavioral_pooled", "behavioral_modality"),
                                 ("kendall", "behavioral_pooled_kendall", "behavioral_modality_kendall")):
        def add25(key: str, scope: str, severity: str, label: str) -> None:
            t.add(key, f"{scope}/{severity}", label,
                  {c: (lambda r: val(r.estimate, r.ci_low, r.ci_high))(one(bt, condition=c, severity=severity, statistic=stat, scope=scope))
                   for c in CONDITIONS},
                  {v: (lambda r: vs(r.difference, r.ci_low, r.ci_high, r.result))(one(df, statistic=stat, severity=severity, versus=v, scope=scope))
                   for v in df.loc[(df["statistic"] == stat) & (df["severity"] == severity) & (df["scope"] == scope), "versus"]})
        for s in SEVERITIES:
            add25(pooled, "pooled", s, f"Pooled · {s} ({OCCLUDED[s]}% occluded)")
        for m in MODALITIES:
            for s in SEVERITIES:
                add25(within, m, s, f"{NAME[m]} · {s}")
    return t


def checks(t: Table, records: dict[str, Any]) -> dict[str, Any]:
    """Cross-checks of the copied CSV values against the owning prompts' JSON records."""
    get = lambda key, scope, c: next(r for r in t.rows if r["dimension"] == key and r["scope"] == scope)["cells"][c]
    diff = []
    for c in CONDITIONS:
        diff.append(abs(get("stability_ranking", "all", c)["estimate"] - records["P20"]["seed_stability"][c]["agreement"]["estimate"]))
        for s in SEVERITIES:
            for m in ("pooled",) + MODALITIES:
                key = "behavioral_pooled" if m == "pooled" else "behavioral_modality"
                diff.append(abs(get(key, f"{m}/{s}", c)["estimate"] - records["P25"]["correlations"][c][s]["spearman"][m]["estimate"]))
    g4 = records["P20"]["g4"]["differences"]
    for v, d in g4.items():
        diff.append(abs(get("stability_ranking", "all", v)["versus"]["difference"] - d["difference"]))
    max_abs = max(diff)
    assert max_abs <= 1e-12, max_abs
    table_rows = [r for r in t.rows if DIMS[r["dimension"]]["in_table"]]
    assert all(r["cells"]["proposed"]["estimate"] is not None for r in t.rows)
    undefined = sorted({(r["dimension"], c) for r in table_rows for c in SHOWN if r["cells"][c]["estimate"] is None})
    assert {d for d, _ in undefined} <= {"target_change", "drift"}, undefined   # spec section 3: the only undefined cells
    return {"csv_vs_json_max_abs": max_abs, "compared_values": len(diff), "tolerance": 1e-12,
            "undefined_table_cells": [f"{d}/{c}" for d, c in undefined]}


def block_label(key: str, gates: dict[str, str]) -> str:
    meta = DIMS[key]
    tag = f"{meta['gate']} {gates[meta['gate']]}" if meta["gate"] else meta["role"]
    return f"**{meta['label']} {ARROW[meta['direction']]}** ({meta['short']}; {tag})"


def md_table(rows: list[dict[str, Any]], gates: dict[str, str], conds=SHOWN, marks: bool = True) -> list[str]:
    L = ["| Dimension (statistic; gate) | Scope | " + " | ".join(HEAD[c] for c in conds) + " |",
         "|" + "---|" * (2 + len(conds))]
    prev = None
    for r in rows:
        meta = DIMS[r["dimension"]]
        first = block_label(r["dimension"], gates) if r["dimension"] != prev else ""
        prev = r["dimension"]
        cells = [cell(x["estimate"], x["ci"], meta["decimals"], meta["signed"], x["marker"] if marks else None)
                 for x in (r["cells"][c] for c in conds)]
        L.append(f"| {first} | {r['scope_label']} | " + " | ".join(cells) + " |")
    return L


def version_rows(t: Table, version: str, in_table: bool) -> list[dict[str, Any]]:
    keep = [k for k, m in DIMS.items() if m["in_table"] == in_table and (version == "all_rq" or m["main"])]
    return [r for k in keep for r in t.rows if r["dimension"] == k]


def legend_lines() -> list[str]:
    return [f"Cells: estimate [95% CI], copied from the owning prompt (primary frozen model, {TEST_ROWS} CH-SIMS test rows, "
            "that prompt's 1,000 bootstrap resamples). Markers on a comparator cell copy the owning prompt's paired difference "
            f"proposed − that intervention: **{BETTER}** the proposed intervention is significantly better in the row's direction "
            f"(↓ lower is better, ↑ higher is better), **{WORSE}** significantly worse, **{NOT_SIGNIFICANT}** the 95% CI contains 0; "
            "no marker = the owning prompt computed no such paired difference. **—** = undefined. Noise = medium severity. "
            "Each row is its own statistic in its own units; no composite score is formed."]


def write_report(path: Path, res: dict[str, Any], t: Table, version: str) -> None:
    gates = {i["gate"]: i["gate_outcome"] for i in res["sources"].values()}
    L = [f"# {PROMPT} — {TITLE}: report, {VERSIONS[version].lower().replace('rq', 'RQ')}", "",
         f"Pre-registered layout and rule: `{SPEC}`. Every value is copied from the owning prompt's machine-readable output "
         f"(sources below, with SHA-256). Nothing is recomputed. Run `{res['run_dir']}`, commit `{(res['git_commit'] or '')[:12]}`.", ""]
    if version == "main":
        L += ["Main version (supervisor decision 4): target change, non-target drift and cross-modal leakage are left out "
              "(RQ2 is excluded from the main paper). The all-RQ version with every dimension is in `all_rq/report.md`.", ""]
    else:
        L += ["All-RQ version (supervisor decision 4): every dimension, including RQ2's target change, non-target drift and "
              "cross-modal leakage (P17, P18). P15's inspection was closed as unsound (decision 1) and is reported with RQ2.", ""]
    L += ["## Integrated intervention-quality table (Supplementary S4)", ""]
    L += md_table(version_rows(t, version, True), gates)
    L += ["", *legend_lines(), "", "## Gate outcomes (copied, not re-judged)", ""]
    for p, i in res["sources"].items():
        L.append(f"- **{i['gate']}** ({p}): {i['gate_outcome']}" + (f", {GATE_NOTE[i['gate']]}" if i["gate"] in GATE_NOTE else "") +
                 ("" if version == "all_rq" or i["gate"] not in ("G2", "G3") else " (all-RQ version only)"))
    L += ["", "## Definitions (one statistic per dimension, spec section 1)", ""]
    for k in dict.fromkeys(r["dimension"] for r in version_rows(t, version, True)):
        m = DIMS[k]
        L.append(f"- **{m['label']} {ARROW[m['direction']]}** ({m['source']}, {m['role']}): {m['statistic']}.")
    if version == "all_rq":
        L += ["- **Undefined cells.** Label-based target change and drift need a natural sample with a CH-SIMS annotation. Zero, "
              "mean and noise substitute none, so those cells are \"—\" (P17). The probe-based row is the only target-change "
              "measure defined for them. It is descriptive, and for the proposed intervention it is partly circular (P14 selected "
              "with the same probe).",
              "- **Conventional leakage** is descriptive (P18). A low value can mean removed information, e.g. mean replacement "
              "sets every probe to its intercept."]
    L += ["", "## Secondary statistics (machine-readable file and this report only)", ""]
    L += md_table(version_rows(t, version, False), gates, marks=False)
    L += ["", "Paired differences of these rows are in `integrated_table.csv` (`versus_*` columns), without markers.", "",
          "## Noise at every severity (table rows where the owning prompt computed them)", ""]
    noise_rows = [r for r in version_rows(t, version, True) if any(r["cells"][c]["estimate"] is not None for c in NOISES)]
    L += md_table(noise_rows, gates, conds=NOISES, marks=False)
    L += ["", "## Sources", "", "| Prompt | Gate | Run | Commit | File | SHA-256 |", "|---|---|---|---|---|---|"]
    for p, i in res["sources"].items():
        for f in i["files"].values():
            L.append(f"| {p} | {i['gate']} {i['gate_outcome']} | `{i['run_id']}` | `{(i['git_commit'] or '')[:8]}` | `{f['path']}` | "
                     f"`{f['sha256'][:16]}…` |")
    c = res["checks"]
    L += ["", "## Checks", "",
          f"- {c['compared_values']} copied values compared with the owning JSON records (P20 seed stability and G4 differences, "
          f"P25 correlations): max |difference| {c['csv_vs_json_max_abs']:.1e} (asserted ≤ {c['tolerance']:.0e}).",
          "- Every marker's source significance label was checked against its CI (`analysis.integrated.marker`).",
          f"- Undefined table cells: {', '.join(c['undefined_table_cells']) or 'none'} (expected: label-based target change "
          "and drift for zero, mean and noise only).", "",
          "Counterfactual contribution estimates and agreement diagnostics, not causal effects (SR4). CH-SIMS unimodal labels are "
          "semantic supervision, not causal ground truth (SR5).", "", f"Figure: `{res['figure']}`"]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")


def write_csv(path: Path, rows: list[dict[str, Any]], version: str) -> None:
    out = []
    for r in rows:
        m = DIMS[r["dimension"]]
        for c in CONDITIONS:
            x, d = r["cells"][c], r["cells"][c]["versus"]
            out.append({"version": version, "dimension": r["dimension"], "label": m["label"], "statistic": m["statistic"],
                        "direction": m["direction"], "role": m["role"], "in_table": m["in_table"], "source": m["source"],
                        "scope": r["scope"], "condition": c, "estimate": x["estimate"],
                        "ci_low": None if x["ci"] is None else x["ci"][0], "ci_high": None if x["ci"] is None else x["ci"][1],
                        "versus_difference": None if d is None else d["difference"],
                        "versus_ci_low": None if d is None else d["ci"][0], "versus_ci_high": None if d is None else d["ci"][1],
                        "versus_result": None if d is None else d["result"], "marker": x["marker"]})
    pd.DataFrame(out).to_csv(path, index=False, lineterminator="\n")


def figure(t: Table, version: str, gates: dict[str, str], fig_dir: Path) -> str:
    """One panel per dimension (own axis, own units), estimate and 95% CI per intervention, scopes as rows. No composite."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.ticker import NullLocator

    keys = list(dict.fromkeys(r["dimension"] for r in version_rows(t, version, True)))
    columns = ([["shift", "target_change", "target_change_probe", "drift", "leakage"],
                ["stability_modality", "stability_ranking", "behavioral_pooled", "behavioral_modality"]]
               if version == "all_rq" else [["shift", "stability_modality", "stability_ranking"],
                                            ["behavioral_pooled", "behavioral_modality"]])
    assert sorted(k for col in columns for k in col) == sorted(keys), (columns, keys)
    rows_of = {k: [r for r in t.rows if r["dimension"] == k] for k in keys}
    unit, title_h, tick_h, head_h, foot_h, width = 0.5, 0.62, 0.42, 0.8, 0.62, 14.0
    col_h = [sum(title_h + len(rows_of[k]) * unit + tick_h for k in col) for col in columns]
    height = head_h + foot_h + max(col_h)
    fig = plt.figure(figsize=(width, height), facecolor=SURFACE)
    xs = [(0.115, 0.455), (0.625, 0.975)]
    offsets = {c: o for c, o in zip(SHOWN, (-0.3, -0.15, 0.0, 0.15, 0.3))}
    for (x0, x1), col in zip(xs, columns):
        top = height - head_h
        for k in col:
            meta, rows = DIMS[k], rows_of[k]
            h = len(rows) * unit
            top -= title_h
            ax = fig.add_axes([x0, (top - h) / height, x1 - x0, h / height])
            top -= h + tick_h
            ax.set_facecolor(SURFACE)
            for side in ("top", "right", "left"):
                ax.spines[side].set_visible(False)
            ax.spines["bottom"].set_color(AXIS)
            ax.tick_params(colors=MUTED, labelsize=8, length=0)
            ax.xaxis.grid(True, color=GRID, linewidth=0.8)
            ax.set_axisbelow(True)
            for i in range(1, len(rows)):
                ax.axhline(i - 0.5, color=GRID, linewidth=0.6, zorder=1)
            if k not in ("target_change", "target_change_probe", "drift", "leakage"):   # those axes start at 0
                ax.axvline(0.5 if k == "stability_ranking" else 0.0, color=AXIS, linewidth=1.2, linestyle=(0, (4, 3)), zorder=1)
            undefined = []
            for i, r in enumerate(rows):
                for c in SHOWN:
                    x = r["cells"][c]
                    if x["estimate"] is None:
                        undefined.append(c)
                        continue
                    y = i + offsets[c]
                    ax.hlines(y, *x["ci"], color=COLORS[c], linewidth=1.6, zorder=3)
                    style = dict(marker="D", markersize=4.6, markerfacecolor=SURFACE, markeredgecolor=COLORS[c], markeredgewidth=1.4) \
                        if c == "random" else dict(marker="o", markersize=5.6, markerfacecolor=COLORS[c], markeredgecolor=SURFACE, markeredgewidth=1.0)
                    ax.plot(x["estimate"], y, linestyle="", zorder=4, **style)
            if k == "shift":
                ax.set_xscale("symlog", linthresh=1e-3, linscale=0.6)
                ax.set_xlim(-0.0015, 2.2)
                ax.set_xticks([0, 1e-3, 1e-2, 1e-1, 1], ["0", "0.001", "0.01", "0.1", "1"])
                ax.xaxis.set_minor_locator(NullLocator())
            elif k == "stability_ranking":
                ax.set_xlim(0.45, 0.85)
            elif k == "stability_modality":
                ax.set_xlim(-0.05, 1.0)
            elif k in ("target_change", "target_change_probe", "drift", "leakage"):
                ax.set_xlim(0, None)
            ax.set_ylim(len(rows) - 0.5, -0.5)
            ax.set_yticks(range(len(rows)), [r["scope_label"] for r in rows])
            ax.tick_params(axis="y", colors=INK_2, labelsize=8.5)
            tag = f"{meta['gate']} {gates[meta['gate']]}" if meta["gate"] else meta["role"]
            ax.set_title(f"{meta['label']} {ARROW[meta['direction']]}   ·   {tag}", color=INK, fontsize=10, loc="left", pad=6)
            note = meta["short"] + ("; zero, mean, noise undefined (no natural sample, no label)" if undefined else "")
            if k == "shift":
                note += "; symmetric-log axis, linear within ±0.001"
            if k == "stability_ranking":
                note += "; dashed line = chance (0.5)"
            ax.set_xlabel(note, color=INK_2, fontsize=7.5, labelpad=3)
    handles = [Line2D([], [], color=COLORS[c], linewidth=1.6, label=LABEL[c],
                      **(dict(marker="D", markersize=4.6, markerfacecolor=SURFACE, markeredgecolor=COLORS[c], markeredgewidth=1.4)
                         if c == "random" else dict(marker="o", markersize=5.6, markerfacecolor=COLORS[c], markeredgecolor=SURFACE)))
               for c in SHOWN]
    title = "Integrated intervention quality" + (" — all-RQ version (RQ1–RQ4)" if version == "all_rq" else " — main version (RQ1, RQ3, RQ4)")
    fig.text(0.01, 1 - 0.3 / height, title, color=INK, fontsize=12.5, va="top")
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.005, 1 - 0.58 / height), ncol=5, frameon=False,
               fontsize=8.5, labelcolor=INK_2)
    fig.text(0.01, 0.12 / height, f"Each panel is one dimension with its own statistic, units and axis; no composite score. Estimates "
             f"with 95% CIs copied from P16–P25 (primary frozen model, {TEST_ROWS} CH-SIMS test rows); noise = medium severity.\n"
             "Arrows give the better direction. Counterfactual contribution estimates and agreement diagnostics, not causal effects.",
             color=MUTED, fontsize=7.5, linespacing=1.5)
    path = fig_dir / f"integrated_quality_{version}.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return path.relative_to(PROJECT_ROOT).as_posix()


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: {TITLE}"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "integrated", config) as run:
        log = run.logger
        records, sources, csv = load_sources()
        for p, i in sources.items():
            log.info("%s %s: run %s, commit %s, %s %s", p, ", ".join(i["files"]), i["run_id"], (i["git_commit"] or "")[:8],
                     i["gate"], i["gate_outcome"])
        t = build(records, csv)
        chk = checks(t, records)
        log.info("%d rows built; checks %s", len(t.rows), chk)
        gates = {i["gate"]: i["gate_outcome"] for i in sources.values()}
        fig_dir = output_dir("figures", PROMPT, SLUG)
        base = output_dir("results", PROMPT, SLUG)
        for version in VERSIONS:
            out = base if version == "main" else base / "all_rq"
            out.mkdir(parents=True, exist_ok=True)
            fig = figure(t, version, gates, fig_dir)
            rows = version_rows(t, version, True) + version_rows(t, version, False)
            res = {"prompt": PROMPT, "title": TITLE, "version": version, "version_label": VERSIONS[version], "spec": SPEC,
                   "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
                   "git_commit": run.meta["environment"]["git"]["commit"], "test_rows": TEST_ROWS,
                   "conditions": list(CONDITIONS), "table_columns": list(SHOWN), "noise_reference": "noise_medium",
                   "composite_score": None, "markers": {"better": BETTER, "worse": WORSE, "not_significant": NOT_SIGNIFICANT},
                   "dimensions": {k: DIMS[k] for k in dict.fromkeys(r["dimension"] for r in rows)},
                   "sources": sources, "gates": gates, "checks": chk, "rows": rows, "figure": fig}
            write_json(out / "integrated.json", res)
            write_csv(out / "integrated_table.csv", rows, version)
            write_report(out / "report.md", res, t, version)
            log.info("%s: %d table rows, %d secondary rows -> %s, figure %s", version, len(version_rows(t, version, True)),
                     len(version_rows(t, version, False)), out.relative_to(PROJECT_ROOT).as_posix(), fig)
    return 0


if __name__ == "__main__":
    sys.exit(main())
