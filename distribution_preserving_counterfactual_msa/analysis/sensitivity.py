"""Corruption sensitivity (CS) under the P24 temporal occlusion (corruption/CORRUPTION_SPEC.md section 4).

For a row x, a target modality m and a severity s (mild, medium, severe):
- CS_m(x) = L(y, yhat_corr,m) - L(y, yhat), with the study's loss L of analysis.cmc (> 0: the corruption increased
  the error). Its mean over rows is the MAE change.

P24 stores per-sample predictions only (results/p24_controlled_corruption/predictions.csv); labels are never stored,
so P25 recomputes CS with `load`. CS is a behavioral sensitivity measure, not a causal effect (SR4).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from analysis.cmc import cmc
from common.paths import PROJECT_ROOT

MODALITIES = ("text", "audio", "visual")
SEVERITIES = ("mild", "medium", "severe")
PREDICTIONS = PROJECT_ROOT / "results/p24_controlled_corruption/predictions.csv"


def per_sample(pred: pd.DataFrame, y: pd.Series, seed: int, split: str = "test") -> tuple[np.ndarray, dict[str, dict[str, np.ndarray]]]:
    """Per-row CS of frozen model `seed` on `split` from a predictions table (P24 layout: id, split, model_seed,
    modality, severity, pred). y holds the multimodal labels indexed by id. Returns the ids (file order) and a dict
    severity -> modality -> array, in that id order."""
    p = pred[(pred["model_seed"] == seed) & (pred["split"] == split)]
    orig = p[p["severity"] == "none"].set_index("id")["pred"]
    ids = orig.index.to_numpy()
    yv = y.loc[ids].to_numpy(dtype=np.float64)
    out: dict[str, dict[str, np.ndarray]] = {}
    for s in SEVERITIES:
        sel = p[p["severity"] == s]
        out[s] = {m: cmc(sel[sel["modality"] == m].set_index("id")["pred"].loc[ids].to_numpy(), orig.to_numpy(), yv)
                  for m in MODALITIES}
    return ids, out


def load(seed: int = 0, split: str = "test", path: Path = PREDICTIONS) -> tuple[np.ndarray, dict[str, dict[str, np.ndarray]]]:
    """Per-row CS for frozen model `seed`, recomputed from P24's predictions and the released labels."""
    from common import features as F

    manifest = F.load_manifest()
    y = pd.Series(F.load_labels(manifest)["M"].to_numpy(), index=manifest["id"])
    pred = pd.read_csv(path, dtype={"id": str})
    return per_sample(pred, y, seed, split)
