"""Seed management.

Call set_seed() once at the start of every run, before any data or model object is created
(common.experiment.Run does this for you). It seeds Python, NumPy and PyTorch (CPU and every GPU)
and switches PyTorch to deterministic kernels.

Prefer the explicit generators below over global random state, and use derive_seed() when one run
needs several independent streams (for example one noise stream per modality).
"""
from __future__ import annotations

import hashlib
import os
import random
from typing import Any

import numpy as np
import torch

# cuBLAS is only deterministic on CUDA >= 10.2 if this is set before its first call.
_CUBLAS_WORKSPACE_CONFIG = ":4096:8"


def set_seed(seed: int, deterministic: bool = True) -> dict[str, Any]:
    """Seed every RNG and, if `deterministic`, force deterministic PyTorch kernels.

    Returns a record of what was set, which Run stores in meta.json.
    """
    seed = int(seed)
    if not 0 <= seed < 2**32:
        raise ValueError(f"seed must be in [0, 2**32), got {seed}")
    if deterministic:
        os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", _CUBLAS_WORKSPACE_CONFIG)
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)  # also seeds every CUDA device
    torch.use_deterministic_algorithms(deterministic)
    torch.backends.cudnn.deterministic = deterministic
    torch.backends.cudnn.benchmark = False
    return {
        "seed": seed,
        "deterministic": deterministic,
        "cublas_workspace_config": os.environ.get("CUBLAS_WORKSPACE_CONFIG"),
        # Hash randomisation is fixed when the interpreter starts and cannot be changed here,
        # so never depend on the iteration order of a set of strings: sort it first.
        "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
    }


def derive_seed(base_seed: int, *keys: object) -> int:
    """Stable child seed for an independent stream, e.g. derive_seed(seed, "noise", "audio").

    Uses SHA-256 rather than hash(), so it gives the same value in every process and Python version.
    """
    material = "|".join([str(int(base_seed)), *map(str, keys)]).encode("utf-8")
    return int.from_bytes(hashlib.sha256(material).digest()[:4], "big")


def numpy_rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(int(seed))


def torch_generator(seed: int, device: str | torch.device = "cpu") -> torch.Generator:
    generator = torch.Generator(device=device)
    generator.manual_seed(int(seed))
    return generator


def seed_worker(worker_id: int) -> None:
    """DataLoader worker_init_fn: seeds each worker's Python and NumPy streams from the loader's
    generator, so results stay reproducible with num_workers > 0."""
    worker_seed = torch.initial_seed() % 2**32
    np.random.seed(worker_seed)
    random.seed(worker_seed)
