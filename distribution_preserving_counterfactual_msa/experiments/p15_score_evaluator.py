"""P15: score the Mandarin-fluent evaluator's ratings exactly as pre-registered in Amendment 2 of
interventions/INSPECTION_PROTOCOL.md. Run only after the evaluator's export has been received.

    .venv/Scripts/python -m experiments.p15_score_evaluator --ratings "<path to inspection_ratings_<name>.csv>"

1. Checks before scoring: complete, IDs match the sample, plausible independence (visual not identical to Saanvi's
   in all 400 cells; first-to-last rating span >= 60 min). On a failed check nothing is scored (exit code 2).
2. Each modality scored with the unchanged rule; evaluator outcome = sound only if all three are sound.
3. Agreement on visual with Saanvi's ratings: unweighted Cohen's kappa per criterion and for the overall class,
   95% bootstrap CI over pairs (1,000 resamples, seed derive_seed(0, "P15-kappa")). Descriptive only.
The Amendment 1 outcome (Saanvi) is reported alongside and is not changed. P15 stays BLOCKED for the supervisor.

Writes results/p15_manual_inspection/evaluator_{results.csv, summary.json, report.md} and
figures/p15_manual_inspection/evaluator_outcome.png.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed
from experiments.p15_score_inspection import CLASSES, CRIT, VALID, classify, overall_outcome, plot, soundness

PROMPT, SLUG = "P15", "manual_inspection"
MODALITIES = ("text", "audio", "visual")
MIN_SPAN_MINUTES = 60
LEVELS = {"criteria": ("yes", "partly", "no"), "overall": CLASSES}


def cohen_kappa(a: np.ndarray, b: np.ndarray, levels: tuple[str, ...]) -> float:
    """Unweighted Cohen's kappa; nan when chance agreement is 1 (only one category used by both raters)."""
    pa = np.array([(a == v).mean() for v in levels])
    pb = np.array([(b == v).mean() for v in levels])
    po, pe = float((a == b).mean()), float(pa @ pb)
    return float("nan") if pe >= 1.0 else (po - pe) / (1.0 - pe)


def kappa_with_ci(a: np.ndarray, b: np.ndarray, levels: tuple[str, ...], n_boot: int, seed: int) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(a), size=(n_boot, len(a)))
    boots = np.array([cohen_kappa(a[i], b[i], levels) for i in idx])
    finite = boots[np.isfinite(boots)]
    lo, hi = (np.percentile(finite, [2.5, 97.5]) if len(finite) else (np.nan, np.nan))
    return {"kappa": cohen_kappa(a, b, levels), "ci95": [float(lo), float(hi)], "observed_agreement": float((a == b).mean()),
            "n_boot_finite": int(len(finite))}


def validity_checks(ev: pd.DataFrame, pairs: pd.DataFrame, saanvi: pd.DataFrame) -> dict[str, Any]:
    """The three pre-registered checks. ev has one row per rated pair (already normalised)."""
    out: dict[str, Any] = {}
    merged = pairs.merge(ev, on="pair_id", how="left", suffixes=("", "_ev"))
    out["complete"] = bool(len(ev) == len(pairs) and merged[CRIT].isin(VALID).all(axis=None))
    out["ids_match"] = bool(ev["pair_id"].is_unique and set(ev["pair_id"]) == set(pairs["pair_id"])
                            and (merged["original_id"] == merged["original_id_ev"]).all()
                            and (merged["candidate_id"] == merged["candidate_id_ev"]).all())
    vis = merged[merged["modality"] == "visual"].set_index("pair_id")[CRIT]
    sv = saanvi.set_index("pair_id").loc[vis.index, CRIT]
    out["visual_identical_to_saanvi"] = bool((vis == sv).all(axis=None))
    times = pd.to_datetime(pd.concat([ev["first_rated_at"], ev["last_rated_at"]]), errors="coerce", utc=True)
    span = (times.max() - times.min()).total_seconds() / 60 if times.notna().any() else float("nan")
    out["span_minutes"] = float(span)
    out["independence"] = bool(not out["visual_identical_to_saanvi"] and np.isfinite(span) and span >= MIN_SPAN_MINUTES)
    out["passed"] = out["complete"] and out["ids_match"] and out["independence"]
    return out


def score(ev: pd.DataFrame, pairs: pd.DataFrame, saanvi: pd.DataFrame, n_boot: int) -> tuple[pd.DataFrame, dict[str, Any]]:
    df = pairs.merge(ev[["pair_id", *CRIT, "notes", "inspector", "first_rated_at", "last_rated_at"]], on="pair_id", how="left")
    df["overall"] = df.apply(classify, axis=1)
    out: dict[str, Any] = {"inspector": sorted(set(df["inspector"]) - {""}), "per_modality": {}}
    for m in MODALITIES:
        d = df[df["modality"] == m]
        share = d["overall"].value_counts(normalize=True)
        entry = {"label": m, "n": int(len(d)), "share": {k: float(share.get(k, 0.0)) for k in CLASSES},
                 "count": {k: int((d["overall"] == k).sum()) for k in CLASSES},
                 "criteria": {c: {v: int((d[c] == v).sum()) for v in ("yes", "partly", "no")} for c in CRIT}}
        entry["outcome"] = soundness(entry["share"]["unsuccessful"])
        out["per_modality"][m] = entry
    out["outcome_original_protocol"] = overall_outcome([out["per_modality"][m]["outcome"] for m in MODALITIES])
    vis = df[df["modality"] == "visual"].set_index("pair_id")
    sv = saanvi.set_index("pair_id").loc[vis.index]
    seed = derive_seed(0, "P15-kappa")
    out["visual_agreement_with_saanvi"] = {
        **{c: kappa_with_ci(sv[c].to_numpy(), vis[c].to_numpy(), LEVELS["criteria"], n_boot, seed) for c in CRIT},
        "overall": kappa_with_ci(sv["overall"].to_numpy(), vis["overall"].to_numpy(), LEVELS["overall"], n_boot, seed)}
    return df, out


def normalise(ratings: pd.DataFrame) -> pd.DataFrame:
    r = ratings.copy()
    for c in ("notes", "inspector", "first_rated_at", "last_rated_at"):
        if c not in r:
            r[c] = ""
    for c in [*CRIT, "notes", "inspector", "pair_id", "original_id", "candidate_id"]:
        r[c] = r[c].fillna("").astype(str).str.strip()
    for c in CRIT:
        r[c] = r[c].str.lower()
    return r


def report(summary: dict[str, Any], a1: dict[str, Any]) -> str:
    pm = summary["per_modality"]
    L = ["# P15 — Mandarin-fluent evaluator (Amendment 2): results", "",
         f"Evaluator: {', '.join(summary['inspector']) or 'not recorded'} (a human; fluent in Mandarin). Claude did not rate "
         "any pair. Original protocol, all 300 pairs; classes computed from C1–C4 by the pre-registered rule.", "",
         f"Checks before scoring: complete, IDs, independence (rating span {summary['checks']['span_minutes']:.0f} min): passed.", "",
         f"## Evaluator outcome (original protocol): **{summary['outcome_original_protocol']}**", "",
         f"Amendment 1 outcome (Saanvi; visual, and audio on non-semantic aspects only): **{a1['outcome']}**, unchanged. "
         "P15 stays BLOCKED; the supervisor decides.", "",
         "| Modality | n | Successful | Partially successful | Unsuccessful | Outcome |", "|---|---:|---:|---:|---:|---|"]
    for m in MODALITIES:
        s = pm[m]["share"]
        L.append(f"| {m} | {pm[m]['n']} | {s['successful']:.0%} | {s['partially successful']:.0%} | {s['unsuccessful']:.0%} | {pm[m]['outcome']} |")
    L += ["", "| Criterion | " + " | ".join(f"{m} yes / partly / no" for m in MODALITIES) + " |", "|---|---|---|---|"]
    for c in CRIT:
        L.append(f"| {c} | " + " | ".join("{yes} / {partly} / {no}".format(**pm[m]["criteria"][c]) for m in MODALITIES) + " |")
    L += ["", "## Agreement with Saanvi on visual (descriptive)", "",
          "| | Cohen's κ [95% CI] | Observed agreement |", "|---|---|---:|"]
    for k, v in summary["visual_agreement_with_saanvi"].items():
        L.append(f"| {k} | {v['kappa']:.2f} [{v['ci95'][0]:.2f}, {v['ci95'][1]:.2f}] | {v['observed_agreement']:.0%} |")
    L += ["", "Soundness rule (pre-registered): unsuccessful ≤ 30% sound; > 50% unsound; otherwise NEEDS-JUDGEMENT."]
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description="P15: score the evaluator (Amendment 2)"))
    parser.add_argument("--ratings", required=True, type=Path, help="the evaluator's exported CSV")
    args = parser.parse_args(argv)
    config = config_from_args(args)
    with Run(PROMPT, SLUG, "evaluator_score", config) as run:
        out = output_dir("results", PROMPT, SLUG)
        pairs = pd.read_csv(out / "inspection_pairs.csv", dtype=str)
        saanvi = pd.read_csv(out / "inspection_results.csv", dtype=str, keep_default_na=False)
        ev = normalise(pd.read_csv(args.ratings, dtype=str, encoding="utf-8-sig", keep_default_na=False))
        checks = validity_checks(ev, pairs, saanvi)
        run.logger.info("checks before scoring: %s", checks)
        if not checks["passed"]:
            write_json(out / "evaluator_checks_failed.json", {"run_id": run.run_id, **checks})
            run.logger.error("a pre-registered check failed: nothing scored (report on #16)")
            return 2
        df, summary = score(ev, pairs, saanvi, int(config["statistics"]["bootstrap_resamples"]))
        summary["checks"] = checks
        a1 = json.loads((out / "summary.json").read_text(encoding="utf-8"))
        df.to_csv(out / "evaluator_results.csv", index=False, lineterminator="\n")
        write_json(out / "evaluator_summary.json", {"run_id": run.run_id, "protocol": "interventions/INSPECTION_PROTOCOL.md (Amendment 2)",
                                                    **summary, "amendment1_outcome": a1["outcome"]})
        (out / "evaluator_report.md").write_text(report(summary, a1), encoding="utf-8")
        plot(summary, output_dir("figures", PROMPT, SLUG) / "evaluator_outcome.png", modalities=MODALITIES,
             title="P15 Mandarin-fluent evaluator (original protocol, Amendment 2): text, audio and visual")
        run.logger.info("evaluator outcome (original protocol): %s %s", summary["outcome_original_protocol"],
                        {m: v["outcome"] for m, v in summary["per_modality"].items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
