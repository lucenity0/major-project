"""The simple attention model of P22 (models/ATTENTION_SPEC.md): per-sample softmax modality weights over T, A, V.

    h_m   = tanh(W_m z_m + b_m)              one linear encoder per modality (as in the gating model)
    e_m   = q^T tanh(W_a h_m + b_a)          one additive-attention scorer shared by the three modalities
    alpha = softmax(e_T, e_A, e_V)           alpha_T + alpha_A + alpha_V = 1
    yhat  = Linear(Dropout(sum_m alpha_m h_m))

Each modality's score depends only on its own representation h_m (the gating model's weights come from one linear map
of the concatenated input). The model takes the same concatenated input [z_T ; z_A ; z_V] as the frozen baseline and
splits it into modality blocks. There is no reliability, uncertainty, trust, auxiliary loss, temperature, multi-head or
cross-modal attention, GNN or other adaptive module (SR6).

    model = AttentionModel.load()              # primary model (seed 0); asserts every checksum in attention_record.json
    yhat, w = model.predict_raw(r)             # r = {"text": (n, 768), "audio": (n, 33), "visual": (n, 706)}: raw pooled r_m
    models = AttentionModel.load_all()         # the 5 seed models

Like models.frozen and models.gating, inference is on CPU in float32 and applies the frozen training-split
normalisation first. The attention model is never retrained after P22.
"""
from __future__ import annotations

import json
from collections.abc import Sequence
from typing import Any

import numpy as np
import torch
from torch import nn

from common import ch_sims
from common import features as F
from common.paths import PROJECT_ROOT
from models.frozen import DEVICE, FrozenArtifactError

ATTENTION_JSON = PROJECT_ROOT / "results" / "p22_attention_model" / "attention_record.json"


class AttentionFusionRegressor(nn.Module):
    def __init__(self, dims: Sequence[int], hidden: int, dropout: float) -> None:
        super().__init__()
        self.dims = tuple(int(d) for d in dims)
        self.encoders = nn.ModuleList(nn.Linear(d, hidden) for d in self.dims)
        self.proj = nn.Linear(hidden, hidden)            # W_a, b_a: shared by every modality
        self.query = nn.Linear(hidden, 1, bias=False)    # q: the learned context vector
        self.dropout = nn.Dropout(dropout)
        self.head = nn.Linear(hidden, 1)
        self.config = {"dims": list(self.dims), "hidden": hidden, "dropout": dropout}

    def encode(self, x: torch.Tensor) -> torch.Tensor:
        """x: (n, sum(dims)) concatenated z. Returns h: (n, n_modalities, hidden)."""
        parts = torch.split(x, self.dims, dim=1)
        return torch.stack([torch.tanh(enc(p)) for enc, p in zip(self.encoders, parts)], dim=1)

    def scores(self, h: torch.Tensor) -> torch.Tensor:
        """h: (n, M, hidden) -> e: (n, M); e_m depends on h_m only."""
        return self.query(torch.tanh(self.proj(h))).squeeze(-1)

    def forward_with_weights(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """x: (n, sum(dims)) concatenated z. Returns the prediction (n,) and the modality weights (n, n_modalities)."""
        h = self.encode(x)
        w = torch.softmax(self.scores(h), dim=1)                                                # (n, M)
        fused = (w.unsqueeze(-1) * h).sum(dim=1)
        return self.head(self.dropout(fused)).squeeze(-1), w

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.forward_with_weights(x)[0]


def _check(entry: dict[str, Any]) -> None:
    actual = ch_sims.sha256_file(PROJECT_ROOT / entry["path"])
    if actual != entry["sha256"]:
        raise FrozenArtifactError(f"{entry['path']}: sha256 {actual} != recorded {entry['sha256']}")


def load_record(verify: bool = True) -> dict[str, Any]:
    record = json.loads(ATTENTION_JSON.read_text(encoding="utf-8"))
    if verify:
        for entry in [*record["preprocessing"].values(), *record["checkpoints"].values()]:
            _check(entry)
    return record


class AttentionModel:
    def __init__(self, state_dict: dict[str, torch.Tensor], record: dict[str, Any], seed: int) -> None:
        cfg = record["model"]
        self.seed = seed
        self.modalities = tuple(cfg["modalities"])
        self.net = AttentionFusionRegressor(cfg["dims"], cfg["hidden"], cfg["dropout"]).to(DEVICE)
        self.net.load_state_dict(state_dict)
        self.net.eval()
        for p in self.net.parameters():
            p.requires_grad_(False)  # never trained again after P22
        self.stats = F.load_normalization()

    @classmethod
    def load(cls, seed: int | None = None, record: dict[str, Any] | None = None) -> AttentionModel:
        """`record` must come from load_record() (checksums asserted); None loads and verifies it."""
        record = load_record() if record is None else record
        seed = record["primary_seed"] if seed is None else seed
        path = PROJECT_ROOT / record["checkpoints"][f"seed{seed}"]["path"]  # checksum asserted by load_record
        ckpt = torch.load(path, map_location=DEVICE, weights_only=True)
        return cls(ckpt["state_dict"], record, seed)

    @classmethod
    def load_all(cls) -> list[AttentionModel]:
        record = load_record()
        return [cls.load(int(k.removeprefix("seed")), record) for k in record["checkpoints"]]

    def _x(self, z: dict[str, np.ndarray]) -> torch.Tensor:
        return torch.as_tensor(np.concatenate([np.asarray(z[m], dtype=np.float32) for m in self.modalities], axis=1), device=DEVICE)

    def predict_z(self, z: dict[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
        with torch.no_grad():
            yhat, w = self.net.forward_with_weights(self._x(z))
        return yhat.numpy(), w.numpy()

    def predict_raw(self, r: dict[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
        return self.predict_z({m: F.normalize(m, r[m], self.stats) for m in self.modalities})

    def scores_z(self, z: dict[str, np.ndarray]) -> np.ndarray:
        """The unnormalised attention scores e_m (n, n_modalities), for the own-representation check."""
        with torch.no_grad():
            return self.net.scores(self.net.encode(self._x(z))).numpy()
