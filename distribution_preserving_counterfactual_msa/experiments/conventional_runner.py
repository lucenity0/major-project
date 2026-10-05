"""Shared runner for the conventional interventions (P10-P12), per interventions/CONVENTIONAL_SPEC.md.

For each condition (target modality, and severity for noise): build the intervened raw representations of all
457 test rows, run all 5 frozen models, and record predictions, prediction shift and MAE change (primary model with
a 95% bootstrap CI; 5-seed mean +/- std).

Writes results/pNN_<slug>/{results.json, report.md, predictions.csv}. predictions.csv holds ids and predictions only;
losses are recomputed from the released labels, which are never stored in the repository.
"""
from __future__ import annotations

import argparse
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from analysis.metrics import regression_metrics
from common import features as F
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed, numpy_rng
from models.frozen import FrozenBaseline, load_record

Condition = tuple[str, str, Callable[[dict[str, np.ndarray]], dict[str, np.ndarray]]]  # (modality, label, apply)


def clipped_mae_per_sample(pred: np.ndarray, y: np.ndarray) -> np.ndarray:
    return np.abs(np.clip(pred, -1, 1) - np.clip(y, -1, 1))


def run_conventional(prompt: str, slug: str, title: str, intervention: str,
                     make_conditions: Callable[[dict[str, Any]], tuple[list[Condition], dict[str, Any]]],
                     argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{prompt}: {title}"))
    config = config_from_args(parser.parse_args(argv))
    with Run(prompt, slug, intervention, config) as run:
        log = run.logger
        record = load_record()  # asserts every frozen checksum
        models = FrozenBaseline.load_all()
        primary = record["primary_seed"]
        manifest = F.load_manifest()
        test = F.usable(manifest, "test")
        ids = manifest.loc[test, "id"].to_numpy()
        raw_all = F.load_pooled("raw")
        r = {m: raw_all[m][test] for m in F.MODALITIES}
        y = F.load_labels(manifest)["M"].to_numpy()[test]
        conditions, metadata = make_conditions(r)
        log.info("%s: %d test rows, %d conditions, %d frozen models", prompt, len(ids), len(conditions), len(models))

        orig = {mdl.seed: mdl.predict_raw(r) for mdl in models}
        rows = [{"id": i, "model_seed": s, "intervention": "none", "modality": "none", "condition": "original",
                 "pred": f"{p:.7f}"} for s, pr in orig.items() for i, p in zip(ids, pr)]
        rng = numpy_rng(derive_seed(0, "bootstrap", prompt))
        resamples = int(config["statistics"]["bootstrap_resamples"])
        boot_idx = rng.integers(0, len(ids), size=(resamples, len(ids)))
        summary = []
        for modality, label, apply in conditions:
            r_int = apply(r)
            assert all(np.array_equal(r_int[m], r[m]) for m in F.MODALITIES if m != modality)  # others unchanged
            per_seed = {}
            for mdl in models:
                pred = mdl.predict_raw(r_int)
                rows += [{"id": i, "model_seed": mdl.seed, "intervention": intervention, "modality": modality,
                          "condition": label, "pred": f"{p:.7f}"} for i, p in zip(ids, pred)]
                shift = np.abs(pred - orig[mdl.seed])
                dloss = clipped_mae_per_sample(pred, y) - clipped_mae_per_sample(orig[mdl.seed], y)
                per_seed[mdl.seed] = {"prediction_shift": float(shift.mean()), "mae_change": float(dloss.mean()),
                                      "mae_intervened": regression_metrics(pred, y)["mae"],
                                      "mae_original": regression_metrics(orig[mdl.seed], y)["mae"],
                                      "pearson_intervened": regression_metrics(pred, y)["pearson"],
                                      "_shift": shift, "_dloss": dloss}
            p = per_seed[primary]
            ci = {k: [float(np.percentile(p[f"_{v}"][boot_idx].mean(axis=1), q)) for q in (2.5, 97.5)]
                  for k, v in (("prediction_shift", "shift"), ("mae_change", "dloss"))}
            entry = {"intervention": intervention, "modality": modality, "condition": label,
                     "primary": {k: p[k] for k in ("prediction_shift", "mae_change", "mae_original", "mae_intervened", "pearson_intervened")},
                     "primary_ci95": ci,
                     "seeds_mean": {k: float(np.mean([q[k] for q in per_seed.values()])) for k in ("prediction_shift", "mae_change")},
                     "seeds_std": {k: float(np.std([q[k] for q in per_seed.values()], ddof=1)) for k in ("prediction_shift", "mae_change")},
                     "per_seed": {s: {k: q[k] for k in ("prediction_shift", "mae_change")} for s, q in per_seed.items()}}
            summary.append(entry)
            log.info("%-6s %-8s %-8s pred shift %.4f [%.4f, %.4f] | MAE change %+.4f [%+.4f, %+.4f]", intervention, modality, label,
                     p["prediction_shift"], *ci["prediction_shift"], p["mae_change"], *ci["mae_change"])
            run.log_metrics(modality=modality, condition=label, prediction_shift=p["prediction_shift"], mae_change=p["mae_change"])

        results_dir = output_dir("results", prompt, slug)
        pd.DataFrame(rows).to_csv(results_dir / "predictions.csv", index=False, lineterminator="\n")
        res = {"prompt": prompt, "title": title, "intervention": intervention, "run_id": run.run_id,
               "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(), "git_commit": run.meta["environment"]["git"]["commit"],
               "spec": "interventions/CONVENTIONAL_SPEC.md", "frozen_record": "frozen_baseline.json", "primary_seed": primary,
               "test_rows": int(len(ids)), "bootstrap_resamples": resamples, "metadata": metadata, "conditions": summary}
        write_json(results_dir / "results.json", res)
        write_report(results_dir / "report.md", res)
    return 0


def write_report(path: Path, res: dict[str, Any]) -> None:
    L = [f"# {res['prompt']} — {res['title']}: report", "",
         f"Intervention `{res['intervention']}` as defined in `{res['spec']}`, applied to one modality at a time on all "
         f"{res['test_rows']} test rows; the frozen baseline is not retrained. Run `{res['run_dir']}`, commit "
         f"`{(res['git_commit'] or 'unknown')[:12]}`. Prediction changes only — not causal effects and not yet contribution "
         "estimates (SR4).", "",
         f"| Modality | Condition | Prediction shift, primary [95% CI] | MAE change, primary [95% CI] | MAE original → intervened | "
         "Prediction shift, 5 seeds | MAE change, 5 seeds |", "|---|---|---|---|---|---|---|"]
    for c in res["conditions"]:
        p, ci, mu, sd = c["primary"], c["primary_ci95"], c["seeds_mean"], c["seeds_std"]
        L.append(f"| {c['modality']} | {c['condition']} | {p['prediction_shift']:.4f} [{ci['prediction_shift'][0]:.4f}, {ci['prediction_shift'][1]:.4f}] | "
                 f"{p['mae_change']:+.4f} [{ci['mae_change'][0]:+.4f}, {ci['mae_change'][1]:+.4f}] | {p['mae_original']:.4f} → {p['mae_intervened']:.4f} | "
                 f"{mu['prediction_shift']:.4f} ± {sd['prediction_shift']:.4f} | {mu['mae_change']:+.4f} ± {sd['mae_change']:.4f} |")
    L += ["", "Prediction shift = mean |ŷ' − ŷ|; MAE change = MAE(ŷ') − MAE(ŷ) (MMSA MAE, clipped). Primary model = frozen seed "
          f"{res['primary_seed']}; CI = {res['bootstrap_resamples']} bootstrap resamples of test rows. Per-sample predictions of all "
          "frozen models: `predictions.csv`."]
    if res["metadata"]:
        L += ["", "## Intervention metadata", "", "```json", __import__("json").dumps(res["metadata"], indent=2)[:4000], "```"]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")
