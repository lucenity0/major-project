"""P22: train the simple attention model of models/ATTENTION_SPEC.md and save its per-sample modality weights.

- Model: h_m = tanh(W_m z_m), e_m = q^T tanh(W_a h_m + b_a) with one scorer shared by the modalities,
  alpha = softmax(e), yhat = Linear(Dropout(sum_m alpha_m h_m)) (models/attention.py). No reliability, uncertainty,
  trust, auxiliary loss, temperature, multi-head or cross-modal attention or GNN (Prompt 22, SR6).
- Protocol: the frozen baseline's and the gating model's (config.yaml -> baseline) with the same training function
  (experiments.baseline_training.train_one): L1 on M, the same grid and seeds, early stopping and selection on
  validation MAE only; the test inputs are built only after selection.
- Frozen evaluation protocol: the 5 selected seed models are checksummed in attention_record.json, reloaded with
  models.attention.AttentionModel (CPU, float32, raw r_m -> frozen z-score), and every saved prediction and weight
  comes from that loader. Descriptive summaries only (ATTENTION_SPEC section 6): P21's weight summaries, the trained
  attention against its initialisation, and the agreement with the gating model's weights. The comparison with CMC is
  P23's (agreement diagnostic, SR4).

    .venv/Scripts/python -m experiments.p22_attention_model
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch

from analysis.metrics import METRICS, bootstrap_ci, regression_metrics, seed_mean
from common import ch_sims
from common import features as F
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed, numpy_rng, set_seed
from experiments.baseline_training import load_inputs, train_one
from experiments.p21_gating_model import (AXIS, GRID, INK, INK_2, MUTED, PERCENTILES, SURFACE, TOL_DEVICE, TOL_RAW, TOL_SUM,
                                          entropy, summarize_weights)
from models import attention
from models.attention import AttentionFusionRegressor, AttentionModel
from models.frozen import load_record as load_frozen_record

PROMPT, SLUG, TITLE = "P22", "attention_model", "Train a simple attention model"
MODALITIES = F.MODALITIES
NAME = {"text": "Text", "audio": "Audio", "visual": "Visual"}
EVAL_SPLITS = ("valid", "test")
WCOLS = [f"w_{m}" for m in MODALITIES]
TOL_SCORE = 1e-6
MARK = "#4a3aa7"     # attention model: reference slot 7, unused by P16-P21
GATING = "#008300"   # gating model (P21): reference slot 6, as in P21's figure
P21_DIR = PROJECT_ROOT / "results" / "p21_gating_model"


def own_score_check(model: AttentionModel, z: dict[str, np.ndarray], rng: np.random.Generator) -> float:
    """ATTENTION_SPEC check 5: permuting one modality's rows leaves the other modalities' scores unchanged."""
    e = model.scores_z(z)
    worst = 0.0
    for j, m in enumerate(MODALITIES):
        e2 = model.scores_z({**z, m: z[m][rng.permutation(len(z[m]))]})
        others = [k for k in range(len(MODALITIES)) if k != j]
        worst = max(worst, float(np.abs(e2[:, others] - e[:, others]).max()))
    return worst


def init_comparison(W: np.ndarray, x: torch.Tensor, models: list[AttentionModel], dims: list[int], hp: dict[str, Any]) -> dict[str, Any]:
    """ATTENTION_SPEC section 6, item 7. W: (seeds, rows, 3) trained weights from the loader; x: the rows' z (CPU).
    train_one seeds with set_seed(seed) and then builds the model, so each initialisation is rebuilt exactly."""
    out = {}
    for k, mdl in enumerate(models):
        set_seed(mdl.seed)
        init = AttentionFusionRegressor(dims, hp["hidden"], hp["dropout"]).eval()
        with torch.no_grad():
            w0 = init.forward_with_weights(x)[1].numpy().astype(np.float64)
        w1 = W[k].astype(np.float64)
        theta = lambda net: torch.cat([net.proj.weight.flatten(), net.proj.bias, net.query.weight.flatten()]).detach().numpy()
        t1, t0 = theta(mdl.net), theta(init)
        out[str(mdl.seed)] = {
            "mean_abs_change": float(np.abs(w1 - w0).mean()),
            "pearson_trained_vs_init": {m: float(np.corrcoef(w1[:, j], w0[:, j])[0, 1]) for j, m in enumerate(MODALITIES)},
            "top_same_as_init": float((w1.argmax(1) == w0.argmax(1)).mean()),
            "init_entropy": float(entropy(w0).mean()), "trained_entropy": float(entropy(w1).mean()),
            "init_mean_weight": {m: float(w0[:, j].mean()) for j, m in enumerate(MODALITIES)},
            "init_sd_weight": {m: float(w0[:, j].std(ddof=1)) for j, m in enumerate(MODALITIES)},
            "trained_sd_weight": {m: float(w1[:, j].std(ddof=1)) for j, m in enumerate(MODALITIES)},
            "scorer_relative_change": float(np.linalg.norm(t1 - t0) / np.linalg.norm(t0)),
        }
    return out


def gating_agreement(W: np.ndarray, G: np.ndarray, seeds: list[int], primary: int) -> dict[str, Any]:
    """ATTENTION_SPEC section 6, item 8. W, G: (seeds, rows, 3) attention and gating weights on the same rows, same
    seed order. Seed k's attention model against seed k's gating model."""
    per = {}
    for k, s in enumerate(seeds):
        a, g = W[k].astype(np.float64), G[k].astype(np.float64)
        per[str(s)] = {"pearson": {m: float(np.corrcoef(a[:, j], g[:, j])[0, 1]) for j, m in enumerate(MODALITIES)},
                       "mean_abs_diff": {m: float(np.abs(a[:, j] - g[:, j]).mean()) for j, m in enumerate(MODALITIES)},
                       "top_agreement": float((a.argmax(1) == g.argmax(1)).mean())}

    def ms(get) -> dict[str, float]:
        v = [get(per[str(s)]) for s in seeds]
        return {"mean": float(np.mean(v)), "std": float(np.std(v, ddof=1))}

    return {"primary": per[str(primary)], "per_seed": per,
            "seed_pairs": {"pearson": {m: ms(lambda d, m=m: d["pearson"][m]) for m in MODALITIES},
                           "mean_abs_diff": {m: ms(lambda d, m=m: d["mean_abs_diff"][m]) for m in MODALITIES},
                           "top_agreement": ms(lambda d: d["top_agreement"])}}


def load_gating_weights(manifest: pd.DataFrame, masks: dict[str, np.ndarray], seeds: list[int]) -> tuple[dict[str, np.ndarray], dict[str, Any]]:
    """P21's saved weights (checksum asserted against P21's results.json) in this run's row and seed order."""
    p21 = json.loads((P21_DIR / "results.json").read_text(encoding="utf-8"))
    entry = p21["weights_csv"]
    actual = ch_sims.sha256_file(PROJECT_ROOT / entry["path"])
    assert actual == entry["sha256"], f"{entry['path']}: sha256 {actual} != recorded {entry['sha256']}"
    gw = pd.read_csv(PROJECT_ROOT / entry["path"], dtype={"id": str}).set_index(["split", "seed", "id"])
    G = {sp: np.stack([gw.loc[(sp, s)].loc[manifest.loc[masks[sp], "id"].to_numpy(), WCOLS].to_numpy(np.float64) for s in seeds])
         for sp in EVAL_SPLITS}
    return G, p21


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: {TITLE}"))
    config = config_from_args(parser.parse_args(argv))
    cfg, seeds = config["baseline"], [int(s) for s in config["reproducibility"]["seeds"]]
    base_seed, resamples = int(config["reproducibility"]["seed"]), int(config["statistics"]["bootstrap_resamples"])
    primary = base_seed
    with Run(PROMPT, SLUG, "attention", config) as run:
        log, device = run.logger, run.device
        manifest, x, y, masks = load_inputs("concat")  # the frozen baseline's input [z_T ; z_A ; z_V]
        dims = [int(F.load_spec()["dims"][m]) for m in MODALITIES]
        assert sum(dims) == x.shape[1], (dims, x.shape)
        tr, va = masks["train"], masks["valid"]
        x_tr, y_tr = torch.as_tensor(x[tr], device=device), torch.as_tensor(y[tr], device=device)
        x_va, y_va = torch.as_tensor(x[va], device=device), y[va]
        grid = [dict(hidden=h, dropout=d, lr=lr) for h, d, lr in
                itertools.product(cfg["grid"]["hidden"], cfg["grid"]["dropout"], cfg["grid"]["lr"])]
        log.info("%s: attention model on %s (dims %s); train %d, valid %d; %d configs x %d seeds", PROMPT, "concat", dims,
                 tr.sum(), va.sum(), len(grid), len(seeds))

        rows, states = [], {}
        for gi, hp in enumerate(grid):
            for seed in seeds:
                r = train_one(x_tr, y_tr, x_va, y_va, hp, seed, cfg, device,
                              build=lambda hp=hp: AttentionFusionRegressor(dims, hp["hidden"], hp["dropout"]))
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

        # test inputs exist only from here on; training-device predictions are kept for check 3
        te = masks["test"]
        x_te = torch.as_tensor(x[te], device=device)
        dev_pred = {}
        for sp, xs in (("valid", x_va), ("test", x_te)):
            out = []
            for s in seeds:
                net = AttentionFusionRegressor(dims, hp["hidden"], hp["dropout"]).to(device)
                net.load_state_dict(states[(selected, s)])
                net.eval()
                with torch.no_grad():
                    out.append(net(xs).cpu().numpy())
            dev_pred[sp] = np.stack(out)

        # save and checksum the selected models: never retrained after P22
        results_dir = output_dir("results", PROMPT, SLUG)
        ckpt_dir = results_dir / "checkpoints"
        ckpt_dir.mkdir(exist_ok=True)
        spec, frozen = F.load_spec(), load_frozen_record()
        checkpoints = {}
        for s in seeds:
            path = ckpt_dir / f"seed{s}.pt"
            torch.save({"state_dict": states[(selected, s)], "model": "AttentionFusionRegressor", "dims": dims, **hp, "seed": s,
                        "input": "concat", "modalities": list(MODALITIES), "target": cfg["target"],
                        "feature_arrays_sha256": {m: spec["arrays"][f"{m}_z"]["sha256"] for m in MODALITIES}}, path)
            checkpoints[f"seed{s}"] = {"path": path.relative_to(PROJECT_ROOT).as_posix(), "sha256": ch_sims.sha256_file(path)}
        record = {
            "prompt": PROMPT, "frozen_by_run": run.run_id, "git_commit": run.meta["environment"]["git"]["commit"],
            "spec": "models/ATTENTION_SPEC.md",
            "selection": {"by": "lowest mean validation MAE over seeds 0-4 (validation only)", "config_index": selected,
                          "grid": cfg["grid"]},
            "model": {"type": "AttentionFusionRegressor", "input": "concat", "modalities": list(MODALITIES), "dims": dims,
                      "hidden": hp["hidden"], "dropout": hp["dropout"], "lr": hp["lr"], "target": cfg["target"],
                      "weights": "alpha = softmax(e_T, e_A, e_V), e_m = q^T tanh(W_a h_m + b_a), h_m = tanh(W_m z_m + b_m); "
                                 "one scorer shared by the modalities; one scalar per modality, sums to 1",
                      "inference": "CPU, float32; input = raw pooled r_m -> frozen z-score -> concat"},
            "primary_seed": primary, "seeds": seeds, "checkpoints": checkpoints, "preprocessing": frozen["preprocessing"],
        }
        write_json(attention.ATTENTION_JSON, record)

        # the frozen evaluation protocol: every saved number comes from the checksummed CPU loader
        models = AttentionModel.load_all()
        assert [mdl.seed for mdl in models] == seeds
        raw, z = F.load_pooled("raw"), F.load_pooled("z")
        pred, W = {}, {}
        checks = {"device_max_abs_diff": 0.0, "raw_vs_z_max_abs_diff": 0.0, "weight_sum_max_abs_dev": 0.0,
                  "own_score_max_abs_diff": 0.0}
        for sp, mask in (("valid", va), ("test", te)):
            outs = [mdl.predict_raw({m: raw[m][mask] for m in MODALITIES}) for mdl in models]
            pred[sp], W[sp] = np.stack([o[0] for o in outs]), np.stack([o[1] for o in outs])
            zp = np.stack([mdl.predict_z({m: z[m][mask] for m in MODALITIES})[0] for mdl in models])
            checks["device_max_abs_diff"] = max(checks["device_max_abs_diff"], float(np.abs(pred[sp] - dev_pred[sp]).max()))
            checks["raw_vs_z_max_abs_diff"] = max(checks["raw_vs_z_max_abs_diff"], float(np.abs(pred[sp] - zp).max()))
            checks["weight_sum_max_abs_dev"] = max(checks["weight_sum_max_abs_dev"],
                                                   float(np.abs(W[sp].astype(np.float64).sum(-1) - 1).max()))
            assert W[sp].min() >= 0 and W[sp].max() <= 1, sp
        prng = numpy_rng(derive_seed(base_seed, PROMPT, "own-score-check"))
        z_te = {m: z[m][te] for m in MODALITIES}
        checks["own_score_max_abs_diff"] = max(own_score_check(mdl, z_te, prng) for mdl in models)
        log.info("checks: %s", checks)
        assert checks["device_max_abs_diff"] <= TOL_DEVICE, checks
        assert checks["raw_vs_z_max_abs_diff"] <= TOL_RAW, checks
        assert checks["weight_sum_max_abs_dev"] <= TOL_SUM, checks
        assert checks["own_score_max_abs_diff"] <= TOL_SCORE, checks

        truth = {"valid": y_va, "test": y[te]}
        per_seed = {sp: [regression_metrics(p, truth[sp]) for p in pred[sp]] for sp in EVAL_SPLITS}
        agg = {sp: {k: {"mean": float(np.mean([m[k] for m in per_seed[sp]])), "std": float(np.std([m[k] for m in per_seed[sp]], ddof=1))}
                    for k in METRICS} for sp in EVAL_SPLITS}
        rng = numpy_rng(derive_seed(base_seed, "bootstrap", PROMPT))
        y_te = truth["test"]
        perf_ci = bootstrap_ci(lambda idx: seed_mean(pred["test"][:, idx], y_te[idx]), len(y_te), resamples, rng,
                               float(config["statistics"]["ci_level"]))
        wrng = numpy_rng(derive_seed(base_seed, "bootstrap", PROMPT, "weights"))
        weights = {sp: summarize_weights(W[sp], seeds, primary, wrng, resamples) for sp in ("test", "valid")}

        init = {sp: init_comparison(W[sp], torch.as_tensor(np.concatenate([z[m][mask] for m in MODALITIES], axis=1)),
                                    models, dims, hp)
                for sp, mask in (("test", te), ("valid", va))}
        G, p21 = load_gating_weights(manifest, masks, seeds)
        agreement = {sp: {**gating_agreement(W[sp], G[sp], seeds, primary),
                          "within_model_top_seed_agreement": {"attention": weights[sp]["top_seed_agreement"]["mean"],
                                                              "gating": p21["weights"][sp]["top_seed_agreement"]["mean"]}}
                     for sp in ("test", "valid")}
        log.info("init comparison (test): %s", {s: (round(v["mean_abs_change"], 4), round(v["top_same_as_init"], 3))
                                                for s, v in init["test"].items()})
        log.info("gating agreement (test, primary): %s", agreement["test"]["primary"])

        wrows = []
        for sp, mask in (("valid", va), ("test", te)):
            ids = manifest.loc[mask, "id"].to_numpy()
            for k, s in enumerate(seeds):
                wrows += [{"id": i, "split": sp, "seed": s, "pred": round(float(p), 7),
                           **{f"w_{m}": round(float(wv[j]), 7) for j, m in enumerate(MODALITIES)}}
                          for i, p, wv in zip(ids, pred[sp][k], W[sp][k])]
        pd.DataFrame(wrows).to_csv(results_dir / "weights.csv", index=False, lineterminator="\n")
        gv.to_csv(results_dir / "grid_validation.csv", index=False, lineterminator="\n", float_format="%.6f")

        frozen_eval = json.loads((PROJECT_ROOT / "results" / "p09_freeze_baseline" / "freeze.json").read_text(encoding="utf-8"))["evaluation"]
        reference = {"frozen_baseline": {sp: {k: {"mean": frozen_eval[sp]["mean"][k], "std": frozen_eval[sp]["std"][k]} for k in METRICS}
                                         for sp in EVAL_SPLITS},
                     "gating": {sp: p21["metrics"][sp] for sp in EVAL_SPLITS}}
        fig_dir = output_dir("figures", PROMPT, SLUG)
        figure = plot(W["test"], weights["test"], p21["weights"]["test"], seeds, primary, fig_dir)

        res = {
            "prompt": PROMPT, "title": TITLE, "spec": "models/ATTENTION_SPEC.md", "run_id": run.run_id,
            "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(), "git_commit": run.meta["environment"]["git"]["commit"],
            "device_training": str(device), "device_evaluation": "cpu", "seeds": seeds, "primary_seed": primary,
            "rows": {s: int(masks[s].sum()) for s in ("train", "valid", "test")},
            "model": record["model"],
            "protocol": {k: cfg[k] for k in ("target", "loss", "batch_size", "max_epochs", "patience", "grid")},
            "grid_summary": summary.assign(**{k: [grid[int(c)][k] for c in summary["config"]] for k in ("hidden", "dropout", "lr")}).to_dict("records"),
            "selected": {"config": selected, **hp},
            "best_epochs_selected": gv.loc[gv["config"] == selected, "best_epoch"].tolist(),
            "checks": checks, "per_seed": per_seed, "metrics": agg, "test_ci95": perf_ci, "reference": reference,
            "weights": weights, "init_comparison": init, "gating_agreement": agreement,
            "gating_weights_csv": p21["weights_csv"], "checkpoints": checkpoints,
            "attention_record": {"path": attention.ATTENTION_JSON.relative_to(PROJECT_ROOT).as_posix(),
                                 "sha256": ch_sims.sha256_file(attention.ATTENTION_JSON)},
            "weights_csv": {"path": (results_dir / "weights.csv").relative_to(PROJECT_ROOT).as_posix(),
                            "sha256": ch_sims.sha256_file(results_dir / "weights.csv")},
            "figure": figure,
        }
        write_json(results_dir / "results.json", res)
        write_report(results_dir / "report.md", res)
        t, wt = agg["test"], weights["test"]
        log.info("TEST (5 seeds): MAE %.4f ± %.4f, Pearson %.4f ± %.4f", t["mae"]["mean"], t["mae"]["std"],
                 t["pearson"]["mean"], t["pearson"]["std"])
        log.info("TEST mean weights (primary): %s; entropy %.3f",
                 {m: round(wt["mean"][m]["primary"], 4) for m in MODALITIES}, wt["entropy"]["primary"])
    return 0


def plot(W: np.ndarray, q: dict[str, Any], g: dict[str, Any], seeds: list[int], primary: int, fig_dir: Path) -> str:
    """P21's figure for the attention model, with the gating model's primary values as a reference. Left: per-row weight
    of each modality on the test rows (primary model) with IQR, median, mean and 95% CI, and the other seed models'
    means. Right: share of rows on which each modality has the largest weight. g: P21's test weight summary."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.ticker import PercentFormatter

    p = seeds.index(primary)
    jitter = np.random.default_rng(derive_seed(0, PROMPT, "figure-jitter"))
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(13, 5.0), facecolor=SURFACE, gridspec_kw={"width_ratios": [2.2, 1]})
    for a in (ax, bx):
        a.set_facecolor(SURFACE)
        for side in ("top", "right"):
            a.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            a.spines[side].set_color(AXIS)
        a.tick_params(colors=INK_2, labelsize=8.5)
        a.grid(axis="x", color=GRID, linewidth=0.8)
        a.set_axisbelow(True)
    for y, m in enumerate(MODALITIES):
        v = W[p][:, y]
        ax.scatter(v, y + jitter.uniform(-0.28, 0.28, len(v)), s=6, color=MARK, alpha=0.35, linewidths=0, zorder=2)
        q1, med, q3 = np.percentile(v, [25, 50, 75])
        ax.add_patch(plt.Rectangle((q1, y - 0.32), q3 - q1, 0.64, fill=False, edgecolor=INK_2, linewidth=1.0, zorder=3))
        ax.vlines(med, y - 0.32, y + 0.32, color=INK_2, linewidth=1.6, zorder=3)
        e = q["mean"][m]
        ax.hlines(y - 0.42, *e["ci95"], color=INK, linewidth=2.2, zorder=4)
        ax.plot(e["primary"], y - 0.42, marker="D", markersize=7, markerfacecolor=MARK, markeredgecolor=INK,
                markeredgewidth=1.0, linestyle="", zorder=5)
        others = [e["per_seed"][str(s)] for s in seeds if s != primary]
        ax.plot(others, [y - 0.42] * len(others), marker="o", markersize=8, markerfacecolor="none", markeredgecolor=INK_2,
                markeredgewidth=1.2, linestyle="", zorder=4)
        ax.plot(g["mean"][m]["primary"], y - 0.42, marker="|", markersize=14, markeredgewidth=2.4, color=GATING,
                linestyle="", zorder=6)
        ax.annotate(f"mean {e['primary']:.3f}", (1.15, y - 0.42), xytext=(0, 0), textcoords="offset points", ha="right",
                    va="center", color=INK_2, fontsize=8)
    ax.axvline(1 / 3, color=AXIS, linewidth=1.2, linestyle=(0, (4, 3)), zorder=1)
    ax.annotate("equal weights (1/3)", (1 / 3, len(MODALITIES) - 0.45), xytext=(4, 0), textcoords="offset points",
                color=MUTED, fontsize=7.5, va="center")
    ax.set_yticks(range(len(MODALITIES)), [NAME[m] for m in MODALITIES])
    ax.set_ylim(len(MODALITIES) - 0.4, -0.7)
    ax.set_xlim(0, 1.15)  # label column right of w = 1, clear of the data
    ax.set_xticks(np.arange(0, 1.01, 0.2))
    ax.set_xlabel("Attention weight α_m on one test row (α_T + α_A + α_V = 1)", color=INK_2, fontsize=8.5)
    ax.set_title("Per-row modality weights (primary model, seed 0)", color=INK, fontsize=10, loc="left")
    for y, m in enumerate(MODALITIES):
        e = q["top_share"][m]
        bx.barh(y, e["primary"], height=0.5, color=MARK, zorder=2)
        bx.hlines(y, *e["ci95"], color=INK, linewidth=1.8, zorder=3)
        others = [e["per_seed"][str(s)] for s in seeds if s != primary]
        bx.plot(others, [y] * len(others), marker="o", markersize=7, markerfacecolor="none", markeredgecolor=INK_2,
                markeredgewidth=1.2, linestyle="", zorder=4)
        bx.plot(g["top_share"][m]["primary"], y, marker="|", markersize=22, markeredgewidth=2.4, color=GATING,
                linestyle="", zorder=5)
        bx.annotate(f"{e['primary']:.1%}", (1.2, y), xytext=(0, 0), textcoords="offset points", ha="right", va="center",
                    color=INK_2, fontsize=8)
    bx.set_yticks(range(len(MODALITIES)), [NAME[m] for m in MODALITIES])
    bx.set_ylim(len(MODALITIES) - 0.5, -0.5)
    bx.set_xlim(0, 1.2)
    bx.set_xticks(np.arange(0, 1.01, 0.25))
    bx.xaxis.set_major_formatter(PercentFormatter(1.0))
    bx.set_xlabel("Share of test rows where the modality has the largest weight", color=INK_2, fontsize=8.5)
    bx.set_title("Top-weight modality", color=INK, fontsize=10, loc="left")
    handles = [Line2D([], [], marker="o", markersize=4, color=MARK, alpha=0.6, linestyle="", label="one test row"),
               plt.Rectangle((0, 0), 1, 1, fill=False, edgecolor=INK_2, label="median and interquartile range"),
               Line2D([], [], marker="D", markersize=7, markerfacecolor=MARK, markeredgecolor=INK, color=INK, linewidth=2.2,
                      label="primary-model value with 95% bootstrap CI"),
               Line2D([], [], marker="o", markersize=8, markerfacecolor="none", markeredgecolor=INK_2, linestyle="",
                      label="the other four seed models"),
               Line2D([], [], marker="|", markersize=12, markeredgewidth=2.4, color=GATING, linestyle="",
                      label="gating model (P21), primary")]
    fig.suptitle(f"Simple attention model: learned per-sample modality weights ({W.shape[1]} test rows)", x=0.01, y=0.985,
                 ha="left", color=INK, fontsize=12)
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.005, 0.935), ncol=5, frameon=False, fontsize=8.5,
               labelcolor=INK_2)
    fig.text(0.01, 0.015, "α = softmax of one additive-attention scorer applied to each modality's own encoding "
             "(models/ATTENTION_SPEC.md). Attention weights are the model's allocation of its fused representation,\n"
             "not counterfactual contribution estimates or causal effects. CI: 1,000 bootstrap resamples of the test rows. "
             "The comparison with CMC is P23's.", color=MUTED, fontsize=7.5, linespacing=1.5)
    fig.tight_layout(rect=(0, 0.07, 1, 0.91))
    path = fig_dir / "attention_weights.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return path.relative_to(PROJECT_ROOT).as_posix()


def _ms(v: dict[str, float], d: int = 4) -> str:
    return f"{v['mean']:.{d}f} ± {v['std']:.{d}f}"


def write_report(path: Path, res: dict[str, Any]) -> None:
    t, v, ci, ref = res["metrics"]["test"], res["metrics"]["valid"], res["test_ci95"], res["reference"]
    sel, ch = res["selected"], res["checks"]
    L = [f"# {res['prompt']} — {res['title']}: report", "",
         f"Specification: `{res['spec']}` (pre-registered). Run `{res['run_dir']}`, commit `{(res['git_commit'] or 'unknown')[:12]}`; "
         f"trained on {res['device_training']}, every saved number from the checksummed CPU loader. "
         f"Rows: train {res['rows']['train']}, valid {res['rows']['valid']}, test {res['rows']['test']}.", "",
         "Model: h_m = tanh(W_m z_m), e_m = q^T tanh(W_a h_m + b_a) with **one scorer shared by the three modalities**, "
         "**α = softmax(e_T, e_A, e_V)**, ŷ = Linear(Dropout(Σ_m α_m h_m)); L1 loss on M only. No reliability, uncertainty, "
         "trust, auxiliary loss, temperature, multi-head or cross-modal attention or GNN (SR6).", "",
         "## Prediction performance (selected configuration, 5 seeds; test evaluated once, after selection)", "",
         "| Model | Split | MAE ↓ | Pearson ↑ | Acc-2 | F1 |", "|---|---|---|---|---|---|"]
    for name, m in (("Validation", v), ("Test", t)):
        L.append(f"| Attention | {name} | " + " | ".join(_ms(m[k]) for k in METRICS) + " |")
    L.append("| Attention | Test 95% CI (bootstrap, seed mean) | " + " | ".join(f"[{ci[k][0]:.4f}, {ci[k][1]:.4f}]" for k in METRICS) + " |")
    for model, label in (("gating", "*Gating model, P21 (reference)*"), ("frozen_baseline", "*Frozen baseline (reference)*")):
        for name, sp in (("Validation", "valid"), ("Test", "test")):
            L.append(f"| {label} | {name} | " + " | ".join(_ms(ref[model][sp][k]) for k in METRICS) + " |")
    L += ["", f"Selected configuration (validation only): hidden {sel['hidden']}, dropout {sel['dropout']}, lr {sel['lr']} "
          f"(best epochs per seed: {res['best_epochs_selected']}). Accuracy is reported for completeness only (SR7).", ""]
    for sp, title in (("test", "Test"), ("valid", "Validation")):
        w = res["weights"][sp]
        L += [f"## Learned modality weights — {title} ({w['rows']} rows)", "",
              "| Modality | Mean α_m, primary [95% CI] | Mean α_m, 5 seeds | Top-weight share, primary [95% CI] | Top-weight share, 5 seeds |",
              "|---|---|---|---|---|"]
        for m in MODALITIES:
            a, b = w["mean"][m], w["top_share"][m]
            L.append(f"| {NAME[m]} | {a['primary']:.4f} [{a['ci95'][0]:.4f}, {a['ci95'][1]:.4f}] | {a['seed_mean']:.4f} ± {a['seed_std']:.4f} | "
                     f"{b['primary']:.3f} [{b['ci95'][0]:.3f}, {b['ci95'][1]:.3f}] | {b['seed_mean']:.3f} ± {b['seed_std']:.3f} |")
        e, ag = w["entropy"], w["top_seed_agreement"]
        L += ["", f"- Normalised weight entropy H(α)/ln 3 (1 = equal, 0 = one modality): primary {e['primary']:.4f} "
              f"[{e['ci95'][0]:.4f}, {e['ci95'][1]:.4f}]; 5 seeds {e['seed_mean']:.4f} ± {e['seed_std']:.4f}.",
              f"- Seed consistency of the top-weight modality (10 model pairs): mean {ag['mean']:.3f}, range "
              f"[{ag['min']:.3f}, {ag['max']:.3f}].", ""]
        if sp == "test":
            L += ["Per-row spread of α_m (primary model):", "", "| Modality | SD | Min | P5 | P25 | Median | P75 | P95 | Max |",
                  "|---|---|---|---|---|---|---|---|---|"]
            for m in MODALITIES:
                s = w["spread_primary"][m]
                L.append(f"| {NAME[m]} | {s['std']:.4f} | {s['min']:.4f} | " + " | ".join(f"{s[f'p{q}']:.4f}" for q in PERCENTILES)
                         + f" | {s['max']:.4f} |")
            L.append("")
    L += ["## Trained attention vs its initialisation (pre-registered, item 7)", "",
          "Each seed model against the same seed's untrained model, rebuilt with `set_seed(seed)` as `train_one` builds it. "
          "P21 ran the same comparison for the gating model post hoc (`results/p21_gating_model/posthoc_gate_init.md`).", ""]
    for sp, title in (("test", "Test"), ("valid", "Validation")):
        L += [f"**{title}**", "", "| Seed | Mean abs(α − α_init) | r(α, α_init) T / A / V | Same top modality as init | "
              "Entropy init → trained | Per-row SD init → trained (T / A / V) | Scorer ‖Δθ‖/‖θ_init‖ |", "|---:|---|---|---|---|---|---|"]
        for s, d in res["init_comparison"][sp].items():
            r = " / ".join(f"{d['pearson_trained_vs_init'][m]:.3f}" for m in MODALITIES)
            sd = " / ".join(f"{d['init_sd_weight'][m]:.3f} → {d['trained_sd_weight'][m]:.3f}" for m in MODALITIES)
            L.append(f"| {s} | {d['mean_abs_change']:.4f} | {r} | {d['top_same_as_init']:.3f} | "
                     f"{d['init_entropy']:.3f} → {d['trained_entropy']:.3f} | {sd} | {d['scorer_relative_change']:.3f} |")
        L.append("")
    L += ["## Agreement with the gating model's weights (item 8, descriptive)", "",
          "Seed k's attention model against seed k's gating model (P21 `weights.csv`, checksum asserted), on the same rows. "
          "Reference: the within-model seed consistency of the top-weight modality.", "",
          "| Split | Pair | r(α_m, w_m) T / A / V | Mean abs(α_m − w_m) T / A / V | Same top modality |", "|---|---|---|---|---|"]
    for sp, title in (("test", "Test"), ("valid", "Validation")):
        a = res["gating_agreement"][sp]
        p, sp5 = a["primary"], a["seed_pairs"]
        L.append(f"| {title} | primary (seed 0) | " + " / ".join(f"{p['pearson'][m]:.3f}" for m in MODALITIES) + " | "
                 + " / ".join(f"{p['mean_abs_diff'][m]:.3f}" for m in MODALITIES) + f" | {p['top_agreement']:.3f} |")
        L.append(f"| {title} | 5 same-seed pairs | " + " / ".join(_ms(sp5['pearson'][m], 3) for m in MODALITIES) + " | "
                 + " / ".join(_ms(sp5['mean_abs_diff'][m], 3) for m in MODALITIES) + f" | {_ms(sp5['top_agreement'], 3)} |")
    wa = {sp: res["gating_agreement"][sp]["within_model_top_seed_agreement"] for sp in ("test", "valid")}
    L += ["", "Within-model seed consistency of the top-weight modality (mean over 10 seed pairs): "
          f"attention {wa['test']['attention']:.3f} (test) / {wa['valid']['attention']:.3f} (validation); "
          f"gating {wa['test']['gating']:.3f} / {wa['valid']['gating']:.3f}. Chance ≈ 1/3.", "",
          "## Checks (asserted)", "",
          f"- CPU loader vs training device ({res['device_training']}): max |Δ prediction| {ch['device_max_abs_diff']:.2e} (≤ {TOL_DEVICE:g})",
          f"- raw-input path vs z-input path: max |Δ| {ch['raw_vs_z_max_abs_diff']:.2e} (≤ {TOL_RAW:g})",
          f"- every weight in [0, 1]; max |Σ_m α_m − 1| {ch['weight_sum_max_abs_dev']:.2e} (≤ {TOL_SUM:g})",
          f"- own-representation scoring: permuting one modality across the test rows changes the other modalities' scores "
          f"by at most {ch['own_score_max_abs_diff']:.2e} (≤ {TOL_SCORE:g})", "",
          "## Grid (validation MAE, mean ± std over seeds)", "", "| Config | Hidden | Dropout | LR | Val MAE |", "|---:|---:|---:|---:|---|"]
    for g in res["grid_summary"]:
        mark = " **(selected)**" if int(g["config"]) == sel["config"] else ""
        L.append(f"| {int(g['config'])} | {g['hidden']} | {g['dropout']} | {g['lr']} | {g['val_mae_mean']:.4f} ± {g['val_mae_std']:.4f}{mark} |")
    L += ["", "Attention weights are the model's allocation of its fused representation. They are not counterfactual "
          "contribution estimates or causal effects; P23 compares them with normalized CMC as an agreement diagnostic only (SR4).", "",
          "## Files", "",
          "- `results.json`: grid, selection, metrics, CI, weight summaries, initialisation comparison, gating agreement, checks, checksums",
          "- `weights.csv`: per validation/test row and seed model: prediction and the attention weights as w_text, w_audio, "
          "w_visual (same columns as P21; ids only, no labels)",
          "- `attention_record.json`: frozen record (model, checkpoints and preprocessing with SHA-256) read by `models.attention.AttentionModel`",
          "- `grid_validation.csv`: validation MAE of all 60 trainings",
          "- `checkpoints/seed<k>.pt`: the 5 selected seed models",
          f"- `{res['figure']}`: weight distribution and top-weight share, with the gating model's primary values as reference"]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
