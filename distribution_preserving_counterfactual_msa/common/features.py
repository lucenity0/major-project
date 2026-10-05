"""The frozen P03 feature pipeline (features/FEATURE_SPEC.md): loading, checksum verification, normalisation.

    manifest = load_manifest()          # one row per sample, sorted by id = array row order
    z = load_pooled("z")                # {"text": (2281, 768), "audio": (2281, 33), "visual": (2281, 706)}
    r = load_pooled("raw")              # raw pooled representation r_m: interventions act here (spec section 6)
    z_text = normalize("text", r["text"])

Every load verifies each array's SHA-256 against features/feature_spec.json, so a later prompt can never
silently use different features.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from . import ch_sims
from .paths import PROJECT_ROOT

MODALITIES = ("text", "audio", "visual")
KINDS = ("raw", "z")
FEATURE_DIR = PROJECT_ROOT / "features"
SPEC_JSON = FEATURE_DIR / "feature_spec.json"
MANIFEST_CSV = FEATURE_DIR / "manifest.csv"
NORMALIZATION_JSON = FEATURE_DIR / "normalization_train.json"


class ChecksumError(RuntimeError):
    """A feature file differs from the one recorded when the pipeline was frozen."""


def array_path(modality: str, kind: str) -> Path:
    if modality not in MODALITIES or kind not in KINDS:
        raise ValueError(f"unknown modality/kind {modality!r}/{kind!r}")
    return FEATURE_DIR / modality / f"ch_sims_{modality}_{kind}.npy"


def load_spec() -> dict[str, Any]:
    return json.loads(SPEC_JSON.read_text(encoding="utf-8"))


def verify(path: Path, expected_sha256: str) -> None:
    actual = ch_sims.sha256_file(path)
    if actual != expected_sha256:
        shown = path.relative_to(PROJECT_ROOT) if path.is_relative_to(PROJECT_ROOT) else path
        raise ChecksumError(f"{shown}: sha256 {actual} != frozen {expected_sha256}")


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
    """z = (r - mu_train) / sigma_train, the frozen models' fixed first layer (spec section 5)."""
    mu, sigma = (stats or load_normalization())[modality]
    return ((np.asarray(raw, dtype=np.float64) - mu) / sigma).astype(np.float32)


def load_labels(manifest: pd.DataFrame | None = None) -> pd.DataFrame:
    """Multimodal and unimodal labels (M, T, A, V) and the 3-class label, in manifest order. Read from the
    release at run time; labels are never copied into the repository."""
    manifest = load_manifest() if manifest is None else manifest
    feats = ch_sims.load_features(ch_sims.resolve("data/raw/CH-SIMS/Processed/unaligned_39.pkl"))
    rows = {}
    for split in ch_sims.SPLITS:
        p = feats[split]
        for i, sid in enumerate(p["id"]):
            rows[sid] = {**{k: float(p[key][i]) for k, key in ch_sims.REGRESSION_KEYS.items()},
                         "class": int(p["classification_labels"][i])}
    return pd.DataFrame([rows[sid] for sid in manifest["id"]], index=manifest.index)


def usable(manifest: pd.DataFrame, split: str) -> np.ndarray:
    """Boolean mask of the rows of `split` to use, after the supervisor-decided exclusions (issue #3)."""
    use = "train" if split == "train" else "eval"
    excluded = ch_sims.excluded_ids(use)
    return (manifest["split"] == split).to_numpy() & ~manifest["id"].isin(excluded).to_numpy()
