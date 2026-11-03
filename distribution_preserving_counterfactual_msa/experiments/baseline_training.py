"""Shared training protocol of the baselines (P05-P08), configured by config.yaml -> baseline.

For one input (one modality, or the plain T+A+V concatenation):
1. Train every grid configuration with every seed (reproducibility.seeds) on the training rows (after the
   committed exclusions), early-stopping on validation MAE and restoring the best-validation epoch.
2. Select the configuration with the lowest mean validation MAE over the seeds (grid order breaks ties).
3. Only then build the test inputs and evaluate the selected configuration's seed models on test.

Writes results/pNN_<slug>/{results.json, report.md, grid_validation.csv, predictions.csv, checkpoints/seed<k>.pt}.
predictions.csv holds sample ids and predictions only; labels are read from the release, never stored.
"""
from __future__ import annotations

import argparse
import itertools
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as nnf
from torch import nn

from analysis.metrics import METRICS, bootstrap_ci, regression_metrics, seed_mean
from common import ch_sims
from common import features as F
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed, numpy_rng, set_seed, torch_generator
from models.mlp import MLPRegressor

INPUTS = {"text": ("text",), "audio": ("audio",), "visual": ("visual",), "concat": ("text", "audio", "visual")}
SPLITS = ("train", "valid", "test")


def load_inputs(input_name: str) -> tuple[pd.DataFrame, np.ndarray, np.ndarray, dict[str, np.ndarray]]:
    manifest = F.load_manifest()
    z = F.load_pooled("z")
    x = np.concatenate([z[m] for m in INPUTS[input_name]], axis=1).astype(np.float32)
    y = F.load_labels(manifest)["M"].to_numpy(np.float32)
    masks = {s: F.usable(manifest, s) for s in SPLITS}
    return manifest, x, y, masks


def train_one(x_tr: torch.Tensor, y_tr: torch.Tensor, x_va: torch.Tensor, y_va: np.ndarray, hp: dict[str, Any],
              seed: int, cfg: dict[str, Any], device: torch.device,
              build: Callable[[], nn.Module] | None = None) -> dict[str, Any]:
    """`build` creates the model after seeding (default: the baseline head; P21/P22 pass their own model)."""
    set_seed(seed)
    model = (build() if build is not None else MLPRegressor(x_tr.shape[1], hp["hidden"], hp["dropout"])).to(device)
    opt = torch.optim.Adam(model.parameters(), lr=hp["lr"])
    gen = torch_generator(seed)
    n, bs = len(x_tr), cfg["batch_size"]
    best_mae, best_state, best_epoch, wait, history = float("inf"), None, -1, 0, []
    for epoch in range(cfg["max_epochs"]):
        model.train()
        perm = torch.randperm(n, generator=gen)
        for i in range(0, n, bs):
            b = perm[i : i + bs].to(device)
            opt.zero_grad()
            nnf.l1_loss(model(x_tr[b]), y_tr[b]).backward()
            opt.step()
        model.eval()
        with torch.no_grad():
            val_mae = regression_metrics(model(x_va).cpu().numpy(), y_va)["mae"]
        history.append(round(val_mae, 6))
        if val_mae < best_mae - 1e-7:
            best_mae, best_epoch, wait = val_mae, epoch, 0
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        else:
            wait += 1
            if wait >= cfg["patience"]:
                break
    return {"state": best_state, "best_epoch": best_epoch, "val_mae": best_mae, "epochs_run": len(history), "history": history}


def predict(state: dict[str, torch.Tensor], hp: dict[str, Any], in_dim: int, x: torch.Tensor, device: torch.device) -> np.ndarray:
    model = MLPRegressor(in_dim, hp["hidden"], hp["dropout"]).to(device)
    model.load_state_dict(state)
    model.eval()
    with torch.no_grad():
        return model(x).cpu().numpy()


def run_baseline(prompt: str, slug: str, title: str, input_name: str, argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{prompt}: {title}"))
    config = config_from_args(parser.parse_args(argv))
    cfg, seeds = config["baseline"], [int(s) for s in config["reproducibility"]["seeds"]]
    with Run(prompt, slug, "train", config) as run:
        log, device = run.logger, run.device
        manifest, x, y, masks = load_inputs(input_name)
        tr, va = masks["train"], masks["valid"]
        x_tr, y_tr = torch.as_tensor(x[tr], device=device), torch.as_tensor(y[tr], device=device)
        x_va, y_va = torch.as_tensor(x[va], device=device), y[va]
        grid = [dict(hidden=h, dropout=d, lr=lr) for h, d, lr in
                itertools.product(cfg["grid"]["hidden"], cfg["grid"]["dropout"], cfg["grid"]["lr"])]
        log.info("%s: input %s (%d dims); train %d, valid %d; %d configs x %d seeds", prompt, input_name, x.shape[1],
                 tr.sum(), va.sum(), len(grid), len(seeds))

        rows, states = [], {}
        for gi, hp in enumerate(grid):
            for seed in seeds:
                r = train_one(x_tr, y_tr, x_va, y_va, hp, seed, cfg, device)
                states[(gi, seed)] = r["state"]
                rows.append({"config": gi, **hp, "seed": seed, "val_mae": r["val_mae"], "best_epoch": r["best_epoch"],
                             "epochs_run": r["epochs_run"]})
                run.log_metrics(step=gi, seed=seed, val_mae=r["val_mae"], best_epoch=r["best_epoch"])
            m = np.mean([q["val_mae"] for q in rows if q["config"] == gi])
            log.info("config %2d %s: mean val MAE %.4f", gi, hp, m)
        gv = pd.DataFrame(rows)
        summary = gv.groupby("config").agg(val_mae_mean=("val_mae", "mean"), val_mae_std=("val_mae", "std")).reset_index()
        selected = int(summary.sort_values(["val_mae_mean", "config"]).iloc[0]["config"])  # ties -> grid order
        hp = grid[selected]
        log.info("selected config %d %s on validation only", selected, hp)

        # final evaluation: test inputs exist only from here on
        te = masks["test"]
        x_te, y_te = torch.as_tensor(x[te], device=device), y[te]
        preds = {"valid": np.stack([predict(states[(selected, s)], hp, x.shape[1], x_va, device) for s in seeds]),
                 "test": np.stack([predict(states[(selected, s)], hp, x.shape[1], x_te, device) for s in seeds])}
        truth = {"valid": y_va, "test": y_te}
        per_seed = {sp: [regression_metrics(p, truth[sp]) for p in preds[sp]] for sp in ("valid", "test")}
        agg = {sp: {k: {"mean": float(np.mean([m[k] for m in per_seed[sp]])), "std": float(np.std([m[k] for m in per_seed[sp]], ddof=1))}
                    for k in METRICS} for sp in ("valid", "test")}
        rng = numpy_rng(derive_seed(int(config["reproducibility"]["seed"]), "bootstrap", prompt))
        ci = bootstrap_ci(lambda idx: seed_mean(preds["test"][:, idx], y_te[idx]), len(y_te),
                          int(config["statistics"]["bootstrap_resamples"]), rng, float(config["statistics"]["ci_level"]))

        results_dir = output_dir("results", prompt, slug)
        ckpt_dir = results_dir / "checkpoints"
        ckpt_dir.mkdir(exist_ok=True)
        spec = F.load_spec()
        checkpoints = {}
        for s in seeds:
            path = ckpt_dir / f"seed{s}.pt"
            torch.save({"state_dict": states[(selected, s)], "model": "MLPRegressor", "in_dim": int(x.shape[1]), **hp,
                        "seed": s, "input": input_name, "modalities": list(INPUTS[input_name]), "target": cfg["target"],
                        "feature_arrays_sha256": {m: spec["arrays"][f"{m}_z"]["sha256"] for m in INPUTS[input_name]}}, path)
            checkpoints[f"seed{s}"] = {"path": path.relative_to(PROJECT_ROOT).as_posix(), "sha256": ch_sims.sha256_file(path)}
        pred_rows = []
        for sp, mask in (("valid", va), ("test", te)):
            ids = manifest.loc[mask, "id"].to_numpy()
            for k, s in enumerate(seeds):
                pred_rows += [{"id": i, "split": sp, "seed": s, "pred": round(float(p), 6)} for i, p in zip(ids, preds[sp][k])]
        pd.DataFrame(pred_rows).to_csv(results_dir / "predictions.csv", index=False, lineterminator="\n")
        gv.to_csv(results_dir / "grid_validation.csv", index=False, lineterminator="\n", float_format="%.6f")

        res = {
            "prompt": prompt, "title": title, "input": input_name, "modalities": list(INPUTS[input_name]),
            "in_dim": int(x.shape[1]), "target": cfg["target"], "run_id": run.run_id,
            "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(), "git_commit": run.meta["environment"]["git"]["commit"],
            "device": str(device), "seeds": seeds, "rows": {s: int(masks[s].sum()) for s in SPLITS},
            "protocol": {k: cfg[k] for k in ("loss", "batch_size", "max_epochs", "patience", "grid")},
            "grid_summary": summary.assign(**{k: [grid[int(c)][k] for c in summary["config"]] for k in ("hidden", "dropout", "lr")}).to_dict("records"),
            "selected": {"config": selected, **hp},
            "per_seed": per_seed, "metrics": agg, "test_ci95": ci, "checkpoints": checkpoints,
            "best_epochs_selected": gv.loc[gv["config"] == selected, "best_epoch"].tolist(),
        }
        write_json(results_dir / "results.json", res)
        write_report(results_dir / "report.md", res)
        t = agg["test"]
        log.info("TEST (5 seeds): MAE %.4f ± %.4f, Pearson %.4f ± %.4f, Acc-2 %.4f, F1 %.4f", t["mae"]["mean"], t["mae"]["std"],
                 t["pearson"]["mean"], t["pearson"]["std"], t["acc2"]["mean"], t["f1"]["mean"])
    return 0


def write_report(path: Path, res: dict[str, Any]) -> None:
    t, v, ci = res["metrics"]["test"], res["metrics"]["valid"], res["test_ci95"]
    sel = res["selected"]
    L = [f"# {res['prompt']} — {res['title']}: report", "",
         f"Input `{res['input']}` ({res['in_dim']}-d z-scored pooled features), target = multimodal label {res['target']}. "
         f"Run `{res['run_dir']}`, commit `{(res['git_commit'] or 'unknown')[:12]}`, device {res['device']}. "
         f"Rows: train {res['rows']['train']}, valid {res['rows']['valid']}, test {res['rows']['test']}.", "",
         "## Final result (selected configuration, 5 seeds; test evaluated once, after selection)", "",
         "| Split | MAE ↓ | Pearson ↑ | Acc-2 | F1 |", "|---|---|---|---|---|"]
    for name, m in (("Validation", v), ("Test", t)):
        L.append(f"| {name} | " + " | ".join(f"{m[k]['mean']:.4f} ± {m[k]['std']:.4f}" for k in METRICS) + " |")
    L.append("| Test 95% CI (bootstrap, seed mean) | " + " | ".join(f"[{ci[k][0]:.4f}, {ci[k][1]:.4f}]" for k in METRICS) + " |")
    L += ["", f"Selected configuration (validation only): hidden {sel['hidden']}, dropout {sel['dropout']}, lr {sel['lr']} "
          f"(best epochs per seed: {res['best_epochs_selected']}).", "",
          "## Grid (validation MAE, mean ± std over seeds)", "", "| Config | Hidden | Dropout | LR | Val MAE |", "|---:|---:|---:|---:|---|"]
    for g in res["grid_summary"]:
        mark = " **(selected)**" if int(g["config"]) == sel["config"] else ""
        L.append(f"| {int(g['config'])} | {g['hidden']} | {g['dropout']} | {g['lr']} | {g['val_mae_mean']:.4f} ± {g['val_mae_std']:.4f}{mark} |")
    L += ["", "Metrics follow the MMSA CH-SIMS convention (clip to [-1, 1]; Acc-2 classes [-1, 0] vs (0, 1]; weighted F1). "
          "CI: 1,000 bootstrap resamples of the test samples, metric averaged over the 5 seed models.", "",
          "## Files", "", "- `results.json`, `grid_validation.csv`, `predictions.csv` (ids and predictions only), "
          "`checkpoints/seed<k>.pt` (SHA-256 in `results.json`)"]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")
