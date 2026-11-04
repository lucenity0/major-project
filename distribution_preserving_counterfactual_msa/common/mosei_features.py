"""The P03 feature pipeline applied to CMU-MOSEI (P28; analysis/EXTERNAL_MOSEI_SPEC.md section 2): loading,
checksum verification, normalisation and labels. The CH-SIMS counterpart is common.features.

    manifest = load_manifest()          # one row per sample, sorted by id = array row order
    r = load_pooled("raw")              # raw pooled r_m: interventions act here
    z = load_pooled("z")
    y = load_labels(manifest)           # the multimodal label divided by 3, in [-1, 1]

Every load verifies the SHA-256 recorded in features/mosei/feature_spec.json.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from . import mosei
from .ch_sims import sha256_file
from .paths import PROJECT_ROOT

MODALITIES = ("text", "audio", "visual")
KINDS = ("raw", "z")
FEATURE_DIR = PROJECT_ROOT / "features" / "mosei"
SPEC_JSON = FEATURE_DIR / "feature_spec.json"
MANIFEST_CSV = FEATURE_DIR / "manifest.csv"
NORMALIZATION_JSON = FEATURE_DIR / "normalization_train.json"


class ChecksumError(RuntimeError):
    """A MOSEI feature file differs from the one recorded when P28 built it."""


def array_path(modality: str, kind: str) -> Path:
    if modality not in MODALITIES or kind not in KINDS:
        raise ValueError(f"unknown modality/kind {modality!r}/{kind!r}")
    return FEATURE_DIR / f"mosei_{modality}_{kind}.npy"


def load_spec() -> dict[str, Any]:
    return json.loads(SPEC_JSON.read_text(encoding="utf-8"))


def verify(path: Path, expected: str) -> None:
    actual = sha256_file(path)
    if actual != expected:
        raise ChecksumError(f"{path.relative_to(PROJECT_ROOT)}: sha256 {actual} != recorded {expected}")


def load_manifest(verify_checksum: bool = True) -> pd.DataFrame:
    if verify_checksum:
        verify(MANIFEST_CSV, load_spec()["manifest"]["sha256"])
    return pd.read_csv(MANIFEST_CSV, dtype={"id": str, "split": str, "video_id": str, "clip_id": str})


def load_pooled(kind: str = "z", verify_checksum: bool = True) -> dict[str, np.ndarray]:
    spec = load_spec()
    out = {}
    for m in MODALITIES:
        path = array_path(m, kind)
        if verify_checksum:
            verify(path, spec["arrays"][f"{m}_{kind}"]["sha256"])
        out[m] = np.load(path)
    return out


def load_normalization() -> dict[str, tuple[np.ndarray, np.ndarray]]:
    verify(NORMALIZATION_JSON, load_spec()["normalization"]["sha256"])
    stats = json.loads(NORMALIZATION_JSON.read_text(encoding="utf-8"))
    return {m: (np.asarray(stats[m]["mean"], dtype=np.float64), np.asarray(stats[m]["std"], dtype=np.float64)) for m in MODALITIES}


def normalize(modality: str, raw: np.ndarray, stats: dict[str, tuple[np.ndarray, np.ndarray]] | None = None) -> np.ndarray:
    """z = (r - mu_train) / sigma_train with the MOSEI training statistics."""
    mu, sigma = (stats or load_normalization())[modality]
    return ((np.asarray(raw, dtype=np.float64) - mu) / sigma).astype(np.float32)


def load_labels(manifest: pd.DataFrame | None = None) -> pd.Series:
    """The multimodal label divided by 3 (so in [-1, 1]), in manifest order, indexed by id. Read from the release at
    run time; labels are never copied into the repository."""
    manifest = load_manifest() if manifest is None else manifest
    data = mosei.load()
    y = {str(sid): float(v) / mosei.LABEL_SCALE for s in mosei.SPLITS
         for sid, v in zip(data[s]["id"], np.asarray(data[s]["regression_labels"], dtype=np.float64))}
    return pd.Series([y[i] for i in manifest["id"]], index=manifest["id"].to_numpy(), name="M")


def usable(manifest: pd.DataFrame, split: str) -> np.ndarray:
    """Rows of `split`. MOSEI has no committed exclusions (EXTERNAL_MOSEI_SPEC section 1)."""
    return (manifest["split"] == split).to_numpy()
