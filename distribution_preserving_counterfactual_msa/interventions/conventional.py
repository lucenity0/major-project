"""Conventional modality interventions, exactly as defined in interventions/CONVENTIONAL_SPEC.md (P10-P12).

Every function returns a NEW dict of raw pooled representations in which only `modality` is replaced.
"""
from __future__ import annotations

import numpy as np

from common.seed import derive_seed

NOISE_SEVERITY = {"mild": 0.5, "medium": 1.0, "severe": 2.0}


def _replace(r: dict[str, np.ndarray], modality: str, new: np.ndarray) -> dict[str, np.ndarray]:
    if modality not in r:
        raise KeyError(modality)
    out = dict(r)
    out[modality] = np.asarray(new, dtype=np.float32)
    return out


def zero_mask(r: dict[str, np.ndarray], modality: str) -> dict[str, np.ndarray]:
    return _replace(r, modality, np.zeros_like(r[modality]))


def mean_replace(r: dict[str, np.ndarray], modality: str, train_mean: np.ndarray) -> dict[str, np.ndarray]:
    return _replace(r, modality, np.broadcast_to(np.asarray(train_mean, dtype=np.float32), r[modality].shape).copy())


def noise_rng(modality: str, severity: str) -> np.random.Generator:
    return np.random.default_rng(derive_seed(0, "P12", modality, severity))


def gaussian_noise(r: dict[str, np.ndarray], modality: str, train_std: np.ndarray, severity: str,
                   rng: np.random.Generator | None = None) -> dict[str, np.ndarray]:
    scale = NOISE_SEVERITY[severity] * np.asarray(train_std, dtype=np.float64)
    rng = noise_rng(modality, severity) if rng is None else rng
    noise = rng.normal(0.0, 1.0, size=r[modality].shape) * scale
    return _replace(r, modality, r[modality].astype(np.float64) + noise)
