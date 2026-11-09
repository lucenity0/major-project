"""P28 step 3: train the concatenation baseline, the gating model and the attention model on CMU-MOSEI with the
frozen training protocol of P08 / P21 / P22 (analysis/EXTERNAL_MOSEI_SPEC.md section 3).

Same function (experiments.baseline_training.train_one), loss, optimiser, batch size, epochs, early stopping, grid
(config.yaml -> baseline) and seeds as on CH-SIMS. The configuration is selected on MOSEI validation only (lowest
mean validation MAE over the 5 seeds, grid order breaks ties); the test inputs are built only after selection and
test is evaluated once. Target: the MOSEI multimodal label divided by 3.

    .venv/Scripts/python -m experiments.p28_train_models --family concat|gating|attention

Writes results/p28_external_mosei/models/<family>/{record.json, grid_validation.csv, predictions.csv,
seed<k>.pt} (predictions: ids, predictions and, for gating/attention, the modality weights; no labels).
"""
from __future__ import annotations

import argparse
import itertools
import sys
from typing import Any

import numpy as np
import pandas as pd
import torch

from analysis.metrics import METRICS, regression_metrics
from common import mosei_features as MF
from common.ch_sims import sha256_file
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from experiments.baseline_training import train_one
from models.attention import AttentionFusionRegressor
from models.gating import GatedFusionRegressor
from models.mlp import MLPRegressor

PROMPT, SLUG = "P28", "external_mosei"
FAMILIES = ("concat", "gating", "attention")


def build_fn(family: str, dims: list[int], in_dim: int):
    def build(hp: dict[str, Any]) -> torch.nn.Module:
        if family == "concat":
            return MLPRegressor(in_dim, hp["hidden"], hp["dropout"])
        if family == "gating":
            return GatedFusionRegressor(dims, hp["hidden"], hp["dropout"])
        return AttentionFusionRegressor(dims, hp["hidden"], hp["dropout"])
    return build


def predict(net: torch.nn.Module, x: torch.Tensor) -> tuple[np.ndarray, np.ndarray | None]:
    net.eval()
    with torch.no_grad():
        if hasattr(net, "forward_with_weights"):
            yhat, w = net.forward_with_weights(x)
            return yhat.cpu().numpy(), w.cpu().numpy()
        return net(x).cpu().numpy(), None


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: train the MOSEI models"))
    parser.add_argument("--family", choices=FAMILIES, required=True)
    args = parser.parse_args(argv)
    config = config_from_args(args)
    cfg, seeds = config["baseline"], [int(s) for s in config["reproducibility"]["seeds"]]
    family = args.family
    with Run(PROMPT, SLUG, f"train_{family}", config) as run:
        log, device = run.logger, run.device
        man = MF.load_manifest()
        z = MF.load_pooled("z")
        y = MF.load_labels(man).to_numpy(np.float32)
        dims = [int(z[m].shape[1]) for m in MF.MODALITIES]
        x = np.concatenate([z[m] for m in MF.MODALITIES], axis=1).astype(np.float32)
        masks = {s: MF.usable(man, s) for s in ("train", "valid", "test")}
        tr, va = masks["train"], masks["valid"]
        x_tr, y_tr = torch.as_tensor(x[tr], device=device), torch.as_tensor(y[tr], device=device)
        x_va, y_va = torch.as_tensor(x[va], device=device), y[va]
        grid = [dict(hidden=h, dropout=d, lr=lr) for h, d, lr in
                itertools.product(cfg["grid"]["hidden"], cfg["grid"]["dropout"], cfg["grid"]["lr"])]
        build = build_fn(family, dims, x.shape[1])
        log.info("%s on MOSEI: %d dims %s; train %d, valid %d; %d configs x %d seeds", family, x.shape[1], dims,
                 tr.sum(), va.sum(), len(grid), len(seeds))
        rows, states = [], {}
        ckpt_dir = PROJECT_ROOT / "data/processed/p28_mosei/train_ckpt" / family   # resumable (git-ignored)
        ckpt_dir.mkdir(parents=True, exist_ok=True)
        for gi, hp in enumerate(grid):
            for seed in seeds:
                ck = ckpt_dir / f"config{gi}_seed{seed}.pt"
                if ck.exists():  # train_one seeds itself, so a resumed run gives the same result
                    r = torch.load(ck, map_location="cpu", weights_only=True)
                    assert r["hp"] == hp and r["seed"] == seed
                else:
                    r = train_one(x_tr, y_tr, x_va, y_va, hp, seed, cfg, device, build=lambda hp=hp: build(hp))
                    torch.save({"state": r["state"], "val_mae": r["val_mae"], "best_epoch": r["best_epoch"],
                                "epochs_run": r["epochs_run"], "hp": hp, "seed": seed}, ck)
                states[(gi, seed)] = r["state"]
                rows.append({"config": gi, **hp, "seed": seed, "val_mae": r["val_mae"], "best_epoch": r["best_epoch"],
                             "epochs_run": r["epochs_run"]})
                run.log_metrics(step=gi, seed=seed, val_mae=r["val_mae"], best_epoch=r["best_epoch"])
            log.info("config %2d %s: mean val MAE %.4f", gi, hp, np.mean([q["val_mae"] for q in rows if q["config"] == gi]))
        gv = pd.DataFrame(rows)
        summary = gv.groupby("config").agg(val_mae_mean=("val_mae", "mean"), val_mae_std=("val_mae", "std")).reset_index()
        selected = int(summary.sort_values(["val_mae_mean", "config"]).iloc[0]["config"])  # ties -> grid order
        hp = grid[selected]
        log.info("selected config %d %s on validation only", selected, hp)

        te = masks["test"]  # test inputs exist only from here on
        x_te, y_te = torch.as_tensor(x[te], device=device), y[te]
        out_dir = output_dir("results", PROMPT, SLUG) / "models" / family
        out_dir.mkdir(parents=True, exist_ok=True)
        checkpoints, pred_rows, per_seed = {}, [], {"valid": [], "test": []}
        for s in seeds:
            net = build(hp).to(device)
            net.load_state_dict(states[(selected, s)])
            for sp, xs, ys, mask in (("valid", x_va, y_va, va), ("test", x_te, y_te, te)):
                yhat, w = predict(net, xs)
                per_seed[sp].append(regression_metrics(yhat, ys))
                ids = man.loc[mask, "id"].to_numpy()
                for k, i in enumerate(ids):
                    row = {"id": i, "split": sp, "seed": s, "pred": round(float(yhat[k]), 7)}
                    if w is not None:
                        row.update({f"w_{m}": round(float(w[k, j]), 7) for j, m in enumerate(MF.MODALITIES)})
                    pred_rows.append(row)
            path = out_dir / f"seed{s}.pt"
            torch.save({"state_dict": {k: v.cpu() for k, v in states[(selected, s)].items()}, "family": family, "dims": dims,
                        "in_dim": int(x.shape[1]), **hp, "seed": s, "modalities": list(MF.MODALITIES),
                        "target": "MOSEI multimodal label / 3",
                        "feature_arrays_sha256": {m: MF.load_spec()["arrays"][f"{m}_z"]["sha256"] for m in MF.MODALITIES}}, path)
            checkpoints[f"seed{s}"] = {"path": path.relative_to(PROJECT_ROOT).as_posix(), "sha256": sha256_file(path)}
        pd.DataFrame(pred_rows).to_csv(out_dir / "predictions.csv", index=False, lineterminator="\n")
        gv.to_csv(out_dir / "grid_validation.csv", index=False, lineterminator="\n", float_format="%.6f")
        agg = {sp: {k: {"mean": float(np.mean([m[k] for m in per_seed[sp]])), "std": float(np.std([m[k] for m in per_seed[sp]], ddof=1))}
                    for k in METRICS} for sp in ("valid", "test")}
        record = {"prompt": PROMPT, "family": family, "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
                  "git_commit": run.meta["environment"]["git"]["commit"], "device": str(device), "seeds": seeds, "primary_seed": 0,
                  "model": {"family": family, "dims": dims, "in_dim": int(x.shape[1]), "modalities": list(MF.MODALITIES), **hp},
                  "rows": {s: int(masks[s].sum()) for s in masks}, "protocol": {k: cfg[k] for k in ("loss", "batch_size", "max_epochs", "patience", "grid")},
                  "grid_summary": summary.to_dict("records"), "selected": {"config": selected, **hp},
                  "best_epochs_selected": gv.loc[gv["config"] == selected, "best_epoch"].tolist(),
                  "per_seed": per_seed, "metrics": agg, "checkpoints": checkpoints,
                  "predictions_csv": {"path": (out_dir / "predictions.csv").relative_to(PROJECT_ROOT).as_posix(),
                                      "sha256": sha256_file(out_dir / "predictions.csv")},
                  "feature_spec_sha256": sha256_file(MF.SPEC_JSON)}
        write_json(out_dir / "record.json", record)
        t = agg["test"]
        log.info("%s TEST (5 seeds): MAE %.4f ± %.4f (x3 = %.4f), Pearson %.4f ± %.4f, Acc-2 %.4f", family, t["mae"]["mean"],
                 t["mae"]["std"], 3 * t["mae"]["mean"], t["pearson"]["mean"], t["pearson"]["std"], t["acc2"]["mean"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
