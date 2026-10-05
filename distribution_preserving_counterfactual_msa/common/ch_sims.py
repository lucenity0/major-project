"""Read-only access to CH-SIMS v1 as released by MMSA (paths in config.yaml -> datasets.ch_sims).

Nothing here modifies, filters or re-splits the data; the official train/valid/test splits are used as is.

Release format (audited in P01):
- label.csv has NO header row. Its columns, verified against the labels inside unaligned_39.pkl for all
  2,281 samples, are LABEL_CSV_COLUMNS.
- unaligned_39.pkl is a dict split -> dict of per-sample arrays/lists (SPLITS, PKL_KEYS).
- A sample id is "<video_id>$_$<clip_id>", e.g. "video_0001$_$0003".
"""
from __future__ import annotations

import hashlib
import pickle
from pathlib import Path
from typing import Any

import pandas as pd

from .paths import PROJECT_ROOT

LABEL_CSV_COLUMNS = ("video_id", "clip_id", "text", "label", "label_T", "label_A", "label_V", "annotation", "mode")
SPLITS = ("train", "valid", "test")
ID_SEPARATOR = "$_$"
REGRESSION_KEYS = {
    "M": "regression_labels",
    "T": "regression_labels_T",
    "A": "regression_labels_A",
    "V": "regression_labels_V",
}
# classification_labels encode the 3-class annotation of the multimodal label (verified in P01).
CLASS_NAMES = {0: "Negative", 1: "Neutral", 2: "Positive"}

# Supervisor-decided exclusions (P02, issue #3). The data files are never changed; analyses drop these IDs.
EXCLUSIONS_FILE = "data/splits/exclusions.csv"
EXCLUSION_SCOPES = {
    # excluded from every use: training, train-only statistics, model selection, evaluation, all analyses
    "all": {"train", "eval"},
    # excluded wherever training-split data is used: model fitting, train-only statistics
    # (means, normalisation, noise scales), and the P14 counterfactual candidate pool
    "train_and_candidate_pool": {"train"},
}
EXCLUSION_USES = ("train", "eval")


def resolve(path: str | Path) -> Path:
    path = Path(path)
    return path if path.is_absolute() else PROJECT_ROOT / path


def sample_id(video_id: str, clip_id: str) -> str:
    return f"{video_id}{ID_SEPARATOR}{clip_id}"


def load_label_csv(path: str | Path) -> pd.DataFrame:
    """label.csv with the verified column names; ids kept as strings (clip_id keeps its leading zeros)."""
    df = pd.read_csv(
        resolve(path),
        header=None,
        names=list(LABEL_CSV_COLUMNS),
        dtype={"video_id": str, "clip_id": str, "text": str, "annotation": str, "mode": str},
        keep_default_na=False,
        encoding="utf-8",
    )
    df.insert(0, "id", [sample_id(v, c) for v, c in zip(df["video_id"], df["clip_id"])])
    return df


def load_exclusions(path: str | Path = EXCLUSIONS_FILE) -> pd.DataFrame:
    df = pd.read_csv(resolve(path), dtype=str, keep_default_na=False, encoding="utf-8")
    unknown = set(df["scope"]) - set(EXCLUSION_SCOPES)
    if unknown:
        raise ValueError(f"{path}: unknown exclusion scope(s) {sorted(unknown)}")
    return df


def excluded_ids(use: str, path: str | Path = EXCLUSIONS_FILE) -> set[str]:
    """IDs to drop for a use: "train" (fitting, train-only statistics, P14 candidate pool) or
    "eval" (validation/test evaluation and analyses). Every experiment must apply this."""
    if use not in EXCLUSION_USES:
        raise ValueError(f"use must be one of {EXCLUSION_USES}, got {use!r}")
    df = load_exclusions(path)
    return {sid for sid, scope in zip(df["id"], df["scope"]) if use in EXCLUSION_SCOPES[scope]}


def load_features(path: str | Path) -> dict[str, dict[str, Any]]:
    """The official feature file. It is a pickle: only ever load the released file whose SHA-256 matches
    the hash published in the MMSA README (checked in P01)."""
    with open(resolve(path), "rb") as f:
        return pickle.load(f)


def raw_clip_path(raw_dir: str | Path, video_id: str, clip_id: str) -> Path:
    return resolve(raw_dir) / video_id / f"{clip_id}.mp4"


def sha256_file(path: str | Path, chunk_size: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()
