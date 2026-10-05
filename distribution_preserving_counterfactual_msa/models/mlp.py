"""The baseline prediction head: one hidden layer, Linear -> ReLU -> Dropout -> Linear (P05-P08).

The multimodal baseline (P08) applies the same head to the plain concatenation [z_T, z_A, z_V]; there is no
attention, gating, reliability or auxiliary mechanism (protocol Prompt 8, SR6).
"""
from __future__ import annotations

import torch
from torch import nn


class MLPRegressor(nn.Module):
    def __init__(self, in_dim: int, hidden: int, dropout: float) -> None:
        super().__init__()
        self.net = nn.Sequential(nn.Linear(in_dim, hidden), nn.ReLU(), nn.Dropout(dropout), nn.Linear(hidden, 1))
        self.config = {"in_dim": in_dim, "hidden": hidden, "dropout": dropout}

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x).squeeze(-1)
