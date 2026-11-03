"""P21: train the simple gating model of models/GATING_SPEC.md and save its per-sample modality weights.

- Model: h_m = tanh(W_m z_m), w = softmax(W_g [z_T ; z_A ; z_V]), yhat = Linear(Dropout(sum_m w_m h_m))
  (models/gating.py). No reliability, uncertainty, trust, auxiliary loss, temperature or GNN (Prompt 21, SR6).
- Protocol: the frozen baseline's (config.yaml -> baseline) with the same training function
  (experiments.baseline_training.train_one): L1 on M, the same grid and seeds, early stopping and selection on
  validation MAE only; the test inputs are built only after selection.
- Frozen evaluation protocol: the 5 selected seed models are checksummed in gating_record.json, reloaded with
  models.gating.GatingModel (CPU, float32, raw r_m -> frozen z-score), and every saved prediction and weight comes
  from that loader. Descriptive weight summaries only; the comparison with CMC is P23's (agreement diagnostic, SR4).

    .venv/Scripts/python -m experiments.p21_gating_model
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from itertools import combinations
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
from common.seed import derive_seed, numpy_rng
from experiments.baseline_training import load_inputs, train_one
from models import gating
from models.frozen import load_record as load_frozen_record
from models.gating import GatedFusionRegressor, GatingModel

PROMPT, SLUG, TITLE = "P21", "gating_model", "Train a simple gating model"
MODALITIES = F.MODALITIES
NAME = {"text": "Text", "audio": "Audio", "visual": "Visual"}
EVAL_SPLITS = ("valid", "test")
PERCENTILES = (5, 25, 50, 75, 95)
TOL_DEVICE, TOL_RAW, TOL_SUM = 1e-4, 1e-5, 1e-6
INK, INK_2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
MARK = "#008300"  # one series per panel; reference slot 6, unused by the intervention colours of P16-P20


def ci95(draws: np.ndarray) -> list[float]:
    return [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))]


def entropy(w: np.ndarray) -> np.ndarray:
    """Normalised entropy H(w) / ln 3 per row: 1 = equal weights, 0 = one modality only."""
    w = np.clip(w.astype(np.float64), 1e-300, 1.0)
    return -(w * np.log(w)).sum(axis=-1) / np.log(w.shape[-1])


def weight_stats(w: np.ndarray) -> dict[str, np.ndarray]:
    """w: (rows, 3) of one model. Mean weight, top-weight share (per modality) and mean normalised entropy."""
    top = np.argmax(w, axis=1)
    return {"mean": w.mean(axis=0), "top_share": np.bincount(top, minlength=w.shape[1]) / len(w),
            "entropy": np.array([entropy(w).mean()])}


def summarize_weights(W: np.ndarray, seeds: list[int], primary: int, rng: np.random.Generator, resamples: int) -> dict[str, Any]:
    """W: (seeds, rows, 3). GATING_SPEC section 6, items 2-6."""
    p = seeds.index(primary)
    n = W.shape[1]
    point = {s: weight_stats(W[k]) for k, s in enumerate(seeds)}
    draws: dict[str, list[np.ndarray]] = {k: [] for k in point[primary]}
    for _ in range(resamples):
        idx = rng.integers(0, n, size=n)
        for k, v in weight_stats(W[p, idx]).items():
            draws[k].append(v)
    out: dict[str, Any] = {"rows": int(n)}
    for k in ("mean", "top_share"):
        d = np.stack(draws[k])
        out[k] = {m: {"primary": float(point[primary][k][j]), "ci95": ci95(d[:, j]),
                      "per_seed": {str(s): float(point[s][k][j]) for s in seeds},
                      "seed_mean": float(np.mean([point[s][k][j] for s in seeds])),
                      "seed_std": float(np.std([point[s][k][j] for s in seeds], ddof=1))}
                  for j, m in enumerate(MODALITIES)}
    e = np.stack(draws["entropy"])[:, 0]
    out["entropy"] = {"primary": float(point[primary]["entropy"][0]), "ci95": ci95(e),
                      "per_seed": {str(s): float(point[s]["entropy"][0]) for s in seeds},
                      "seed_mean": float(np.mean([point[s]["entropy"][0] for s in seeds])),
                      "seed_std": float(np.std([point[s]["entropy"][0] for s in seeds], ddof=1))}
    wp = W[p]
    out["spread_primary"] = {m: {"std": float(wp[:, j].std(ddof=1)), "min": float(wp[:, j].min()), "max": float(wp[:, j].max()),
                                 **{f"p{q}": float(np.percentile(wp[:, j], q)) for q in PERCENTILES}}
                             for j, m in enumerate(MODALITIES)}
    tops = {s: np.argmax(W[k], axis=1) for k, s in enumerate(seeds)}
    pairs = {f"{a}-{b}": float((tops[a] == tops[b]).mean()) for a, b in combinations(seeds, 2)}
    out["top_seed_agreement"] = {"pairs": pairs, "mean": float(np.mean(list(pairs.values()))),
                                 "min": float(min(pairs.values())), "max": float(max(pairs.values()))}
    return out


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: {TITLE}"))
    config = config_from_args(parser.parse_args(argv))
    cfg, seeds = config["baseline"], [int(s) for s in config["reproducibility"]["seeds"]]
    base_seed, resamples = int(config["reproducibility"]["seed"]), int(config["statistics"]["bootstrap_resamples"])
    primary = base_seed
    with Run(PROMPT, SLUG, "gating", config) as run:
        log, device = run.logger, run.device
        manifest, x, y, masks = load_inputs("concat")  # the frozen baseline's input [z_T ; z_A ; z_V]
        dims = [int(F.load_spec()["dims"][m]) for m in MODALITIES]
        assert sum(dims) == x.shape[1], (dims, x.shape)
        tr, va = masks["train"], masks["valid"]
        x_tr, y_tr = torch.as_tensor(x[tr], device=device), torch.as_tensor(y[tr], device=device)
        x_va, y_va = torch.as_tensor(x[va], device=device), y[va]
        grid = [dict(hidden=h, dropout=d, lr=lr) for h, d, lr in
                itertools.product(cfg["grid"]["hidden"], cfg["grid"]["dropout"], cfg["grid"]["lr"])]
        log.info("%s: gating model on %s (dims %s); train %d, valid %d; %d configs x %d seeds", PROMPT, "concat", dims,
                 tr.sum(), va.sum(), len(grid), len(seeds))

        rows, states = [], {}
        for gi, hp in enumerate(grid):
            for seed in seeds:
                r = train_one(x_tr, y_tr, x_va, y_va, hp, seed, cfg, device,
                              build=lambda hp=hp: GatedFusionRegressor(dims, hp["hidden"], hp["dropout"]))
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
                net = GatedFusionRegressor(dims, hp["hidden"], hp["dropout"]).to(device)
                net.load_state_dict(states[(selected, s)])
                net.eval()
                with torch.no_grad():
                    out.append(net(xs).cpu().numpy())
            dev_pred[sp] = np.stack(out)

        # save and checksum the selected models: never retrained after P21
        results_dir = output_dir("results", PROMPT, SLUG)
        ckpt_dir = results_dir / "checkpoints"
        ckpt_dir.mkdir(exist_ok=True)
        spec, frozen = F.load_spec(), load_frozen_record()
        checkpoints = {}
        for s in seeds:
            path = ckpt_dir / f"seed{s}.pt"
            torch.save({"state_dict": states[(selected, s)], "model": "GatedFusionRegressor", "dims": dims, **hp, "seed": s,
                        "input": "concat", "modalities": list(MODALITIES), "target": cfg["target"],
                        "feature_arrays_sha256": {m: spec["arrays"][f"{m}_z"]["sha256"] for m in MODALITIES}}, path)
            checkpoints[f"seed{s}"] = {"path": path.relative_to(PROJECT_ROOT).as_posix(), "sha256": ch_sims.sha256_file(path)}
        record = {
            "prompt": PROMPT, "frozen_by_run": run.run_id, "git_commit": run.meta["environment"]["git"]["commit"],
            "spec": "models/GATING_SPEC.md",
            "selection": {"by": "lowest mean validation MAE over seeds 0-4 (validation only)", "config_index": selected,
                          "grid": cfg["grid"]},
            "model": {"type": "GatedFusionRegressor", "input": "concat", "modalities": list(MODALITIES), "dims": dims,
                      "hidden": hp["hidden"], "dropout": hp["dropout"], "lr": hp["lr"], "target": cfg["target"],
                      "weights": "w = softmax(W_g [z_T ; z_A ; z_V] + b_g), one scalar per modality, sums to 1",
                      "inference": "CPU, float32; input = raw pooled r_m -> frozen z-score -> concat"},
            "primary_seed": primary, "seeds": seeds, "checkpoints": checkpoints, "preprocessing": frozen["preprocessing"],
        }
        write_json(gating.GATING_JSON, record)

        # the frozen evaluation protocol: every saved number comes from the checksummed CPU loader
        models = GatingModel.load_all()
        assert [mdl.seed for mdl in models] == seeds
        raw, z = F.load_pooled("raw"), F.load_pooled("z")
        pred, W, checks = {}, {}, {"device_max_abs_diff": 0.0, "raw_vs_z_max_abs_diff": 0.0, "weight_sum_max_abs_dev": 0.0}
        for sp, mask in (("valid", va), ("test", te)):
            outs = [mdl.predict_raw({m: raw[m][mask] for m in MODALITIES}) for mdl in models]
            pred[sp], W[sp] = np.stack([o[0] for o in outs]), np.stack([o[1] for o in outs])
            zp = np.stack([mdl.predict_z({m: z[m][mask] for m in MODALITIES})[0] for mdl in models])
            checks["device_max_abs_diff"] = max(checks["device_max_abs_diff"], float(np.abs(pred[sp] - dev_pred[sp]).max()))
            checks["raw_vs_z_max_abs_diff"] = max(checks["raw_vs_z_max_abs_diff"], float(np.abs(pred[sp] - zp).max()))
            checks["weight_sum_max_abs_dev"] = max(checks["weight_sum_max_abs_dev"],
                                                   float(np.abs(W[sp].astype(np.float64).sum(-1) - 1).max()))
            assert W[sp].min() >= 0 and W[sp].max() <= 1, sp
        log.info("checks: %s", checks)
        assert checks["device_max_abs_diff"] <= TOL_DEVICE, checks
        assert checks["raw_vs_z_max_abs_diff"] <= TOL_RAW, checks
        assert checks["weight_sum_max_abs_dev"] <= TOL_SUM, checks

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
        reference = {sp: {k: {"mean": frozen_eval[sp]["mean"][k], "std": frozen_eval[sp]["std"][k]} for k in METRICS}
                     for sp in EVAL_SPLITS}
        fig_dir = output_dir("figures", PROMPT, SLUG)
        figure = plot(W["test"], weights["test"], seeds, primary, fig_dir)

        res = {
            "prompt": PROMPT, "title": TITLE, "spec": "models/GATING_SPEC.md", "run_id": run.run_id,
            "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(), "git_commit": run.meta["environment"]["git"]["commit"],
            "device_training": str(device), "device_evaluation": "cpu", "seeds": seeds, "primary_seed": primary,
            "rows": {s: int(masks[s].sum()) for s in ("train", "valid", "test")},
            "model": record["model"],
            "protocol": {k: cfg[k] for k in ("target", "loss", "batch_size", "max_epochs", "patience", "grid")},
            "grid_summary": summary.assign(**{k: [grid[int(c)][k] for c in summary["config"]] for k in ("hidden", "dropout", "lr")}).to_dict("records"),
            "selected": {"config": selected, **hp},
            "best_epochs_selected": gv.loc[gv["config"] == selected, "best_epoch"].tolist(),
            "checks": checks, "per_seed": per_seed, "metrics": agg, "test_ci95": perf_ci,
            "frozen_baseline_reference": reference, "weights": weights, "checkpoints": checkpoints,
            "gating_record": {"path": gating.GATING_JSON.relative_to(PROJECT_ROOT).as_posix(),
                              "sha256": ch_sims.sha256_file(gating.GATING_JSON)},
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


def plot(W: np.ndarray, q: dict[str, Any], seeds: list[int], primary: int, fig_dir: Path) -> str:
    """Left: per-row weight of each modality on the test rows (primary model) with IQR, median, mean and 95% CI, and
    the other seed models' means. Right: share of rows on which each modality has the largest weight."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.ticker import PercentFormatter

    p = seeds.index(primary)
    jitter = np.random.default_rng(derive_seed(0, PROMPT, "figure-jitter"))
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(13, 4.8), facecolor=SURFACE, gridspec_kw={"width_ratios": [2.2, 1]})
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
        ax.annotate(f"mean {e['primary']:.3f}", (1.15, y - 0.42), xytext=(0, 0), textcoords="offset points", ha="right",
                    va="center", color=INK_2, fontsize=8)
    ax.axvline(1 / 3, color=AXIS, linewidth=1.2, linestyle=(0, (4, 3)), zorder=1)
    ax.annotate("equal weights (1/3)", (1 / 3, len(MODALITIES) - 0.45), xytext=(4, 0), textcoords="offset points",
                color=MUTED, fontsize=7.5, va="center")
    ax.set_yticks(range(len(MODALITIES)), [NAME[m] for m in MODALITIES])
    ax.set_ylim(len(MODALITIES) - 0.4, -0.7)
    ax.set_xlim(0, 1.15)  # label column right of w = 1, clear of the data
    ax.set_xticks(np.arange(0, 1.01, 0.2))
    ax.set_xlabel("Gate weight w_m on one test row (w_T + w_A + w_V = 1)", color=INK_2, fontsize=8.5)
    ax.set_title("Per-row modality weights (primary model, seed 0)", color=INK, fontsize=10, loc="left")
    for y, m in enumerate(MODALITIES):
        e = q["top_share"][m]
        bx.barh(y, e["primary"], height=0.5, color=MARK, zorder=2)
        bx.hlines(y, *e["ci95"], color=INK, linewidth=1.8, zorder=3)
        others = [e["per_seed"][str(s)] for s in seeds if s != primary]
        bx.plot(others, [y] * len(others), marker="o", markersize=7, markerfacecolor="none", markeredgecolor=INK_2,
                markeredgewidth=1.2, linestyle="", zorder=4)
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
                      label="the other four seed models")]
    fig.suptitle(f"Simple gating model: learned per-sample modality weights ({W.shape[1]} test rows)", x=0.01, y=0.985,
                 ha="left", color=INK, fontsize=12)
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.005, 0.935), ncol=4, frameon=False, fontsize=8.5,
               labelcolor=INK_2)
    fig.text(0.01, 0.015, "w = softmax of one linear gate on [z_T ; z_A ; z_V] (models/GATING_SPEC.md). Gate weights are the "
             "model's allocation of its fused representation, not counterfactual contribution estimates or causal effects.\n"
             "CI: 1,000 bootstrap resamples of the test rows. The comparison with CMC is P23's.",
             color=MUTED, fontsize=7.5, linespacing=1.5)
    fig.tight_layout(rect=(0, 0.07, 1, 0.91))
    path = fig_dir / "gating_weights.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return path.relative_to(PROJECT_ROOT).as_posix()


def _ms(v: dict[str, float], d: int = 4) -> str:
    return f"{v['mean']:.{d}f} ± {v['std']:.{d}f}"


def write_report(path: Path, res: dict[str, Any]) -> None:
    t, v, ci, ref = res["metrics"]["test"], res["metrics"]["valid"], res["test_ci95"], res["frozen_baseline_reference"]
    sel, ch = res["selected"], res["checks"]
    L = [f"# {res['prompt']} — {res['title']}: report", "",
         f"Specification: `{res['spec']}` (pre-registered). Run `{res['run_dir']}`, commit `{(res['git_commit'] or 'unknown')[:12]}`; "
         f"trained on {res['device_training']}, every saved number from the checksummed CPU loader. "
         f"Rows: train {res['rows']['train']}, valid {res['rows']['valid']}, test {res['rows']['test']}.", "",
         "Model: h_m = tanh(W_m z_m), **w = softmax(W_g [z_T ; z_A ; z_V])**, ŷ = Linear(Dropout(Σ_m w_m h_m)); L1 loss on M only. "
         "No reliability, uncertainty, trust, auxiliary loss, temperature or GNN (SR6).", "",
         "## Prediction performance (selected configuration, 5 seeds; test evaluated once, after selection)", "",
         "| Model | Split | MAE ↓ | Pearson ↑ | Acc-2 | F1 |", "|---|---|---|---|---|---|"]
    for name, m in (("Validation", v), ("Test", t)):
        L.append(f"| Gating | {name} | " + " | ".join(_ms(m[k]) for k in METRICS) + " |")
    L.append("| Gating | Test 95% CI (bootstrap, seed mean) | " + " | ".join(f"[{ci[k][0]:.4f}, {ci[k][1]:.4f}]" for k in METRICS) + " |")
    for name, sp in (("Validation", "valid"), ("Test", "test")):
        L.append(f"| *Frozen baseline (reference)* | {name} | " + " | ".join(_ms(ref[sp][k]) for k in METRICS) + " |")
    L += ["", f"Selected configuration (validation only): hidden {sel['hidden']}, dropout {sel['dropout']}, lr {sel['lr']} "
          f"(best epochs per seed: {res['best_epochs_selected']}). Accuracy is reported for completeness only (SR7).", ""]
    for sp, title in (("test", "Test"), ("valid", "Validation")):
        w = res["weights"][sp]
        L += [f"## Learned modality weights — {title} ({w['rows']} rows)", "",
              "| Modality | Mean w_m, primary [95% CI] | Mean w_m, 5 seeds | Top-weight share, primary [95% CI] | Top-weight share, 5 seeds |",
              "|---|---|---|---|---|"]
        for m in MODALITIES:
            a, b = w["mean"][m], w["top_share"][m]
            L.append(f"| {NAME[m]} | {a['primary']:.4f} [{a['ci95'][0]:.4f}, {a['ci95'][1]:.4f}] | {a['seed_mean']:.4f} ± {a['seed_std']:.4f} | "
                     f"{b['primary']:.3f} [{b['ci95'][0]:.3f}, {b['ci95'][1]:.3f}] | {b['seed_mean']:.3f} ± {b['seed_std']:.3f} |")
        e, ag = w["entropy"], w["top_seed_agreement"]
        L += ["", f"- Normalised weight entropy H(w)/ln 3 (1 = equal, 0 = one modality): primary {e['primary']:.4f} "
              f"[{e['ci95'][0]:.4f}, {e['ci95'][1]:.4f}]; 5 seeds {e['seed_mean']:.4f} ± {e['seed_std']:.4f}.",
              f"- Seed consistency of the top-weight modality (10 model pairs): mean {ag['mean']:.3f}, range "
              f"[{ag['min']:.3f}, {ag['max']:.3f}].", ""]
        if sp == "test":
            L += ["Per-row spread of w_m (primary model):", "", "| Modality | SD | Min | P5 | P25 | Median | P75 | P95 | Max |",
                  "|---|---|---|---|---|---|---|---|---|"]
            for m in MODALITIES:
                s = w["spread_primary"][m]
                L.append(f"| {NAME[m]} | {s['std']:.4f} | {s['min']:.4f} | " + " | ".join(f"{s[f'p{q}']:.4f}" for q in PERCENTILES)
                         + f" | {s['max']:.4f} |")
            L.append("")
    L += ["## Checks (asserted)", "",
          f"- CPU loader vs training device ({res['device_training']}): max |Δ prediction| {ch['device_max_abs_diff']:.2e} (≤ {TOL_DEVICE:g})",
          f"- raw-input path vs z-input path: max |Δ| {ch['raw_vs_z_max_abs_diff']:.2e} (≤ {TOL_RAW:g})",
          f"- every weight in [0, 1]; max |Σ_m w_m − 1| {ch['weight_sum_max_abs_dev']:.2e} (≤ {TOL_SUM:g})", "",
          "## Grid (validation MAE, mean ± std over seeds)", "", "| Config | Hidden | Dropout | LR | Val MAE |", "|---:|---:|---:|---:|---|"]
    for g in res["grid_summary"]:
        mark = " **(selected)**" if int(g["config"]) == sel["config"] else ""
        L.append(f"| {int(g['config'])} | {g['hidden']} | {g['dropout']} | {g['lr']} | {g['val_mae_mean']:.4f} ± {g['val_mae_std']:.4f}{mark} |")
    L += ["", "Gate weights are the model's allocation of its fused representation. They are not counterfactual contribution "
          "estimates or causal effects; P23 compares them with normalized CMC as an agreement diagnostic only (SR4).", "",
          "## Files", "",
          "- `results.json`: grid, selection, metrics, CI, weight summaries, checks, checksums",
          "- `weights.csv`: per validation/test row and seed model: prediction and w_text, w_audio, w_visual (ids only, no labels)",
          "- `gating_record.json`: frozen record (model, checkpoints and preprocessing with SHA-256) read by `models.gating.GatingModel`",
          "- `grid_validation.csv`: validation MAE of all 60 trainings",
          "- `checkpoints/seed<k>.pt`: the 5 selected seed models",
          f"- `{res['figure']}`: weight distribution and top-weight share"]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
