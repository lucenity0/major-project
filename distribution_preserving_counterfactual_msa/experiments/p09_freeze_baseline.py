"""P09: freeze the multimodal baseline, and the exact evaluation script for the frozen model.

    .venv/Scripts/python -m experiments.p09_freeze_baseline

The configuration was selected on validation data only in P08 (lowest mean validation MAE over seeds 0-4). All
5 seed models of that configuration are frozen (P20 needs them for seed stability); the primary model is seed 0,
the study's default seed fixed in P00, so no seed is picked by its results.

Writes frozen_baseline.json and FROZEN.md (project root): SHA-256 of every frozen artifact, which
models.frozen.FrozenBaseline asserts on every load. Then re-evaluates the frozen models through that loader from
the RAW pooled features (the path interventions use) and checks they reproduce the P08 predictions; the test set
is evaluated only to verify reproduction, never to choose anything.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

import numpy as np
import pandas as pd

from analysis.metrics import METRICS, regression_metrics
from common import ch_sims
from common import features as F
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from models import frozen

PROMPT, SLUG, TITLE = "P09", "freeze_baseline", "Freeze the baseline"
P08 = PROJECT_ROOT / "results" / "p08_multimodal_concat_baseline"
TOL = 1e-5


def entry(path) -> dict[str, str]:
    return {"path": path.relative_to(PROJECT_ROOT).as_posix(), "sha256": ch_sims.sha256_file(path)}


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description="P09: freeze the multimodal baseline"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "freeze", config) as run:
        log = run.logger
        p08 = json.loads((P08 / "results.json").read_text(encoding="utf-8"))
        for name, c in p08["checkpoints"].items():  # P08 checkpoints must be untouched since P08
            if ch_sims.sha256_file(PROJECT_ROOT / c["path"]) != c["sha256"]:
                raise RuntimeError(f"P08 checkpoint {name} changed since P08")
        p08_config = next((PROJECT_ROOT / p08["run_dir"]).glob("config.yaml"))
        primary = int(config["reproducibility"]["seed"])
        spec_arrays = F.load_spec()["arrays"]
        record: dict[str, Any] = {
            "frozen_on": run.meta["started"], "frozen_by_run": run.run_id,
            "git_commit": run.meta["environment"]["git"]["commit"],
            "selection": {"by": "P08: lowest mean validation MAE over seeds 0-4 (validation only)",
                          "config_index": p08["selected"]["config"], "grid": p08["protocol"]["grid"]},
            "model": {"type": "MLPRegressor", "input": p08["input"], "modalities": p08["modalities"], "in_dim": p08["in_dim"],
                      "hidden": p08["selected"]["hidden"], "dropout": p08["selected"]["dropout"], "lr": p08["selected"]["lr"],
                      "target": p08["target"], "inference": "CPU, float32; input = raw pooled r_m -> frozen z-score -> concat"},
            "primary_seed": primary,
            "seeds": p08["seeds"],
            "checkpoints": {k: {"path": c["path"], "sha256": c["sha256"]} for k, c in p08["checkpoints"].items()},
            "preprocessing": {
                "feature_spec": entry(F.SPEC_JSON),
                "normalization": entry(F.NORMALIZATION_JSON),
                "manifest": entry(F.MANIFEST_CSV),
                "exclusions": entry(ch_sims.resolve(ch_sims.EXCLUSIONS_FILE)),
                **{f"array_{k}": {"path": v["path"], "sha256": v["sha256"]} for k, v in spec_arrays.items()},
            },
            "training_config": entry(p08_config),
            "evaluation_script": {**entry(PROJECT_ROOT / "experiments" / "p09_freeze_baseline.py"),
                                  "loader": entry(PROJECT_ROOT / "models" / "frozen.py")},
            "unimodal_reference_checkpoints": {
                name: json.loads((PROJECT_ROOT / "results" / d / "results.json").read_text(encoding="utf-8"))["checkpoints"]
                for name, d in (("text", "p05_text_baseline"), ("audio", "p06_audio_baseline"), ("visual", "p07_visual_baseline"))},
        }
        write_json(frozen.FROZEN_JSON, record)

        # exact evaluation through the frozen loader, from RAW pooled features
        manifest = F.load_manifest()
        raw = F.load_pooled("raw")
        y = F.load_labels(manifest)["M"].to_numpy()
        old = pd.read_csv(P08 / "predictions.csv", dtype={"id": str})
        models = frozen.FrozenBaseline.load_all()
        evaluation, max_diff, ref_rows = {}, 0.0, []
        for split in ("valid", "test"):
            mask = F.usable(manifest, split)
            ids = manifest.loc[mask, "id"].to_numpy()
            r = {m: raw[m][mask] for m in F.MODALITIES}
            per_seed = {}
            for mdl in models:
                pred = mdl.predict_raw(r)
                ref = old[(old["split"] == split) & (old["seed"] == mdl.seed)].set_index("id").loc[ids, "pred"].to_numpy()
                max_diff = max(max_diff, float(np.abs(pred - ref).max()))
                per_seed[mdl.seed] = regression_metrics(pred, y[mask])
                ref_rows += [{"id": i, "split": split, "seed": mdl.seed, "pred": float(p)} for i, p in zip(ids, pred)]
            evaluation[split] = {"per_seed": per_seed,
                                 "mean": {k: float(np.mean([m[k] for m in per_seed.values()])) for k in METRICS},
                                 "std": {k: float(np.std([m[k] for m in per_seed.values()], ddof=1)) for k in METRICS},
                                 "primary": per_seed[primary]}
        reproduced = max_diff <= TOL
        log.info("max |frozen CPU prediction - P08 prediction| = %.2e (tolerance %.0e): %s", max_diff, TOL, reproduced)
        if not reproduced:
            raise RuntimeError("frozen models do not reproduce the P08 predictions")

        results_dir = output_dir("results", PROMPT, SLUG)
        ref = pd.DataFrame(ref_rows)
        ref["pred"] = ref["pred"].map(lambda v: f"{v:.7f}")
        ref.to_csv(results_dir / "frozen_reference_predictions.csv", index=False, lineterminator="\n")
        res = {"prompt": PROMPT, "title": TITLE, "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
               "git_commit": run.meta["environment"]["git"]["commit"], "frozen_record": frozen.FROZEN_JSON.name,
               "frozen_record_sha256": ch_sims.sha256_file(frozen.FROZEN_JSON), "reproduction_max_abs_diff": max_diff,
               "reproduced": reproduced, "evaluation": evaluation,
               "reference_predictions": entry(results_dir / "frozen_reference_predictions.csv")}
        write_json(results_dir / "freeze.json", res)
        write_docs(record, res, results_dir)
        t = evaluation["test"]
        log.info("frozen primary (seed %d) test MAE %.4f r %.4f; 5-seed MAE %.4f ± %.4f", primary, t["primary"]["mae"],
                 t["primary"]["pearson"], t["mean"]["mae"], t["std"]["mae"])
    return 0


def write_docs(record: dict[str, Any], res: dict[str, Any], results_dir) -> None:
    ev, m = res["evaluation"], record["model"]
    L = ["# FROZEN — the multimodal baseline used by every intervention experiment", "",
         f"Frozen by P09 on {record['frozen_on']} (run `{record['frozen_by_run']}`, commit `{(record['git_commit'] or '')[:12]}`). "
         "**It is never retrained.** `models.frozen.FrozenBaseline.load()` asserts every SHA-256 below before use; "
         "machine-readable record: `frozen_baseline.json`.", "",
         "## Model", "",
         f"- Plain concatenation [z_T ; z_A ; z_V] ({m['in_dim']}-d) → Linear({m['hidden']}) → ReLU → Dropout({m['dropout']}) → Linear(1); "
         f"target: multimodal label {m['target']}.",
         f"- Configuration selected in P08 on validation only ({record['selection']['by']}): hidden {m['hidden']}, dropout {m['dropout']}, lr {m['lr']}.",
         f"- **Primary model: seed {record['primary_seed']}** (the study default seed fixed in P00); all seeds {record['seeds']} are frozen for "
         "seed-stability analyses.",
         f"- Inference: {m['inference']}. Interventions act on the raw pooled r_m (`features/FEATURE_SPEC.md` §6).", "",
         "## Frozen artifacts (SHA-256)", "", "| Artifact | Path | SHA-256 |", "|---|---|---|"]
    for k, e in record["checkpoints"].items():
        L.append(f"| checkpoint {k}{' (primary)' if k == f'seed{record['primary_seed']}' else ''} | `{e['path']}` | `{e['sha256']}` |")
    for k, e in record["preprocessing"].items():
        L.append(f"| {k} | `{e['path']}` | `{e['sha256']}` |")
    L += [f"| training config (P08 run) | `{record['training_config']['path']}` | `{record['training_config']['sha256']}` |",
          f"| evaluation script | `{record['evaluation_script']['path']}` | `{record['evaluation_script']['sha256']}` |",
          f"| frozen loader | `{record['evaluation_script']['loader']['path']}` | `{record['evaluation_script']['loader']['sha256']}` |", "",
          "## Reference performance (frozen loader, raw features, CPU)", "",
          "| Split | Primary seed MAE / r / Acc-2 / F1 | 5 seeds MAE | 5 seeds r |", "|---|---|---|---|"]
    for split in ("valid", "test"):
        p, mean, std = ev[split]["primary"], ev[split]["mean"], ev[split]["std"]
        L.append(f"| {split} | {p['mae']:.4f} / {p['pearson']:.4f} / {p['acc2']:.4f} / {p['f1']:.4f} | "
                 f"{mean['mae']:.4f} ± {std['mae']:.4f} | {mean['pearson']:.4f} ± {std['pearson']:.4f} |")
    L += ["", f"The frozen models reproduce the P08 predictions (max |difference| {res['reproduction_max_abs_diff']:.1e}; CPU vs the "
          "original CUDA run). Reference predictions: `results/p09_freeze_baseline/frozen_reference_predictions.csv`.",
          "", "## Usage", "", "```python", "from models.frozen import FrozenBaseline",
          "model = FrozenBaseline.load()        # primary (seed 0), checksums asserted",
          "yhat = model.predict_raw(r)          # r: dict of raw pooled representations per modality", "```"]
    text = "\n".join(L) + "\n"
    for path in (PROJECT_ROOT / "FROZEN.md", results_dir / "report.md"):
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)


if __name__ == "__main__":
    sys.exit(main())
