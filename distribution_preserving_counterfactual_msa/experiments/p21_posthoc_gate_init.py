"""P21 post-hoc diagnostic (not pre-registered; descriptive only): how far did the gate move from its initialisation?

The selected gating models give near-uniform mean weights with a wide per-row spread. A linear softmax gate on
1,507 z-scored inputs already gives such weights at its random initialisation, so this diagnostic compares each
seed model's trained weights with the weights of the same seed's untrained model. train_one seeds with set_seed(seed)
and then builds the model, so the initialisation is rebuilt exactly the same way on CPU.

No label is read and nothing in the model, its selection or the pre-registered P21 summaries changes.

    .venv/Scripts/python -m experiments.p21_posthoc_gate_init
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import torch

from common import features as F
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import set_seed
from experiments.p21_gating_model import MODALITIES, NAME, PROMPT, SLUG, entropy
from models.gating import GatedFusionRegressor, GatingModel, load_record


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: post-hoc gate-initialisation diagnostic"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "posthoc_gate_init", config) as run:
        record = load_record()
        cfg = record["model"]
        manifest = F.load_manifest()
        z = F.load_pooled("z")
        out = {"prompt": PROMPT, "kind": "post-hoc diagnostic, not pre-registered; descriptive only",
               "run_id": run.run_id, "git_commit": run.meta["environment"]["git"]["commit"], "splits": {}}
        for sp in ("test", "valid"):
            mask = F.usable(manifest, sp)
            x = torch.as_tensor(np.concatenate([z[m][mask] for m in MODALITIES], axis=1))
            per_seed = {}
            for s in record["seeds"]:
                trained = GatingModel.load(s, record)
                set_seed(s)
                init = GatedFusionRegressor(cfg["dims"], cfg["hidden"], cfg["dropout"]).eval()
                with torch.no_grad():
                    w1 = trained.net.forward_with_weights(x)[1].numpy().astype(np.float64)
                    w0 = init.forward_with_weights(x)[1].numpy().astype(np.float64)
                g1, g0 = trained.net.gate.weight.detach().numpy(), init.gate.weight.detach().numpy()
                per_seed[str(s)] = {
                    "mean_abs_change": float(np.abs(w1 - w0).mean()),
                    "pearson_trained_vs_init": {m: float(np.corrcoef(w1[:, j], w0[:, j])[0, 1]) for j, m in enumerate(MODALITIES)},
                    "init_mean_weight": {m: float(w0[:, j].mean()) for j, m in enumerate(MODALITIES)},
                    "init_sd_weight": {m: float(w0[:, j].std(ddof=1)) for j, m in enumerate(MODALITIES)},
                    "trained_sd_weight": {m: float(w1[:, j].std(ddof=1)) for j, m in enumerate(MODALITIES)},
                    "init_entropy": float(entropy(w0).mean()), "trained_entropy": float(entropy(w1).mean()),
                    "gate_weight_relative_change": float(np.linalg.norm(g1 - g0) / np.linalg.norm(g0)),
                    "top_same_as_init": float((w1.argmax(1) == w0.argmax(1)).mean()),
                }
            out["splits"][sp] = {"rows": int(mask.sum()), "per_seed": per_seed}
            run.logger.info("%s: %s", sp, {s: (round(v["mean_abs_change"], 4), round(v["top_same_as_init"], 3),
                                                {m: round(c, 3) for m, c in v["pearson_trained_vs_init"].items()})
                                           for s, v in per_seed.items()})
        res_dir = output_dir("results", PROMPT, SLUG)
        write_json(res_dir / "posthoc_gate_init.json", out)
        write_report(res_dir / "posthoc_gate_init.md", out)
    return 0


def write_report(path: Path, out: dict) -> None:
    L = ["# P21 — post-hoc diagnostic: trained gate vs its initialisation", "",
         "**Not pre-registered; descriptive only.** It changes nothing in the model, its selection or the pre-registered "
         "summaries in `report.md`. Each seed model's trained weights are compared with the weights of the same seed's "
         "untrained model (rebuilt with `set_seed(seed)`, as `train_one` builds it).", ""]
    for sp, d in out["splits"].items():
        L += [f"## {'Test' if sp == 'test' else 'Validation'} ({d['rows']} rows)", "",
              "| Seed | Mean abs(w − w_init) | r(w, w_init) T / A / V | Same top modality as init | Entropy init → trained | "
              "Per-row SD init → trained (T / A / V) | Gate ‖ΔW‖/‖W_init‖ |", "|---:|---|---|---|---|---|---|"]
        for s, v in d["per_seed"].items():
            r = " / ".join(f"{v['pearson_trained_vs_init'][m]:.3f}" for m in MODALITIES)
            sd = " / ".join(f"{v['init_sd_weight'][m]:.3f} → {v['trained_sd_weight'][m]:.3f}" for m in MODALITIES)
            L.append(f"| {s} | {v['mean_abs_change']:.4f} | {r} | {v['top_same_as_init']:.3f} | "
                     f"{v['init_entropy']:.3f} → {v['trained_entropy']:.3f} | {sd} | {v['gate_weight_relative_change']:.3f} |")
        L.append("")
    L += [f"Modalities: {', '.join(NAME[m] for m in MODALITIES)}. Run `{out['run_id']}`, commit `{(out['git_commit'] or 'unknown')[:12]}`."]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
