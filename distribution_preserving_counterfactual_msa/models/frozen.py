"""The frozen multimodal baseline (P09). It is never retrained after P09 (protocol Prompt 9).

    model = FrozenBaseline.load()            # primary model (seed 0); asserts every checksum in frozen_baseline.json
    yhat = model.predict_raw(r)              # r = {"text": (n, 768), "audio": (n, 33), "visual": (n, 706)}: raw pooled r_m
    models = FrozenBaseline.load_all()       # the 5 seed models, for seed-stability analyses (P20)

Interventions act on the raw pooled representation r_m (features/FEATURE_SPEC.md, section 6); predict_raw applies
the frozen training-split normalisation, concatenates [z_T, z_A, z_V] and runs the head. Inference is on CPU in
float32, so every later prediction is bit-reproducible on this machine.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import torch

from common import ch_sims
from common import features as F
from common.paths import PROJECT_ROOT
from models.mlp import MLPRegressor

FROZEN_JSON = PROJECT_ROOT / "frozen_baseline.json"
DEVICE = torch.device("cpu")


class FrozenArtifactError(RuntimeError):
    """A frozen artifact differs from the one recorded in frozen_baseline.json."""


def _check(entry: dict[str, Any]) -> Path:
    path = PROJECT_ROOT / entry["path"]
    actual = ch_sims.sha256_file(path)
    if actual != entry["sha256"]:
        raise FrozenArtifactError(f"{entry['path']}: sha256 {actual} != frozen {entry['sha256']}")
    return path


def load_record(verify: bool = True) -> dict[str, Any]:
    record = json.loads(FROZEN_JSON.read_text(encoding="utf-8"))
    if verify:
        for entry in record["preprocessing"].values():
            _check(entry)
        for entry in record["checkpoints"].values():
            _check(entry)
    return record


class FrozenBaseline:
    def __init__(self, state_dict: dict[str, torch.Tensor], record: dict[str, Any], seed: int) -> None:
        cfg = record["model"]
        self.seed = seed
        self.modalities = tuple(cfg["modalities"])
        self.net = MLPRegressor(cfg["in_dim"], cfg["hidden"], cfg["dropout"]).to(DEVICE)
        self.net.load_state_dict(state_dict)
        self.net.eval()
        for p in self.net.parameters():
            p.requires_grad_(False)  # frozen: never trained again
        self.stats = F.load_normalization()

    @classmethod
    def load(cls, seed: int | None = None) -> FrozenBaseline:
        record = load_record()
        seed = record["primary_seed"] if seed is None else seed
        ckpt = torch.load(_check(record["checkpoints"][f"seed{seed}"]), map_location=DEVICE, weights_only=True)
        return cls(ckpt["state_dict"], record, seed)

    @classmethod
    def load_all(cls) -> list[FrozenBaseline]:
        record = load_record()
        return [cls.load(int(k.removeprefix("seed"))) for k in record["checkpoints"]]

    def predict_z(self, z: dict[str, np.ndarray]) -> np.ndarray:
        x = np.concatenate([np.asarray(z[m], dtype=np.float32) for m in self.modalities], axis=1)
        with torch.no_grad():
            return self.net(torch.as_tensor(x, device=DEVICE)).numpy()

    def predict_raw(self, r: dict[str, np.ndarray]) -> np.ndarray:
        return self.predict_z({m: F.normalize(m, r[m], self.stats) for m in self.modalities})
