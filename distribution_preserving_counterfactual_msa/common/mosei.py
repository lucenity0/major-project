"""Read-only access to CMU-MOSEI as released by MMSA (P28; paths in config.yaml -> datasets.cmu_mosei).

Nothing here modifies, filters or re-splits the data; the official MMSA train/valid/test splits are used as is.

Release format (MMSA README section 2; checked by experiments/p28_mosei_audit.py):
- Processed/unaligned_50.pkl is a dict split -> dict of per-sample arrays/lists (the same keys as CH-SIMS'
  unaligned_39.pkl: raw_text, audio, vision, id, text, text_bert, audio_lengths, vision_lengths, annotations,
  classification_labels, regression_labels). "text" holds BERT features (MMSA README note).
- A sample id is "<video_id>$_$<clip_id>".

The pkl is 12.7 GB and the study laptop has 16 GB of RAM, so `unpack` reads it once with a low-memory unpickler that
writes every large array to its own .npy file under data/processed/ (git-ignored) as soon as it is read. `load`
then opens those files memory-mapped. The values are byte-for-byte the released arrays.
"""
from __future__ import annotations

import json
import pickle
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .ch_sims import ID_SEPARATOR, resolve, sha256_file

SPLITS = ("train", "valid", "test")
MODALITY_KEYS = {"text": "text", "audio": "audio", "visual": "vision"}
LABEL_SCALE = 3.0            # MOSEI labels lie in [-3, 3]; the study divides them by 3 (P28 spec section 2)
CACHE_DIR = "data/processed/p28_mosei/unpacked"
INDEX_FILE = "index.json"
_LARGE = 1 << 20             # arrays of at least 1 MiB go to disk while unpickling


class _Array:
    """Stands in for a numpy array while unpickling: numpy's reduce (_reconstruct + BUILD) lands here, and the
    array data is written to disk at once instead of being kept in memory."""

    sink: Path | None = None
    counter = 0

    def __init__(self, *args: Any) -> None:
        self.path: Path | None = None
        self.value: np.ndarray | None = None

    def __setstate__(self, state: tuple) -> None:
        _version, shape, dtype, fortran, raw = state if len(state) == 5 else (1, *state)
        if isinstance(raw, (bytes, bytearray, memoryview)):
            arr = np.frombuffer(raw, dtype=dtype).reshape(shape, order="F" if fortran else "C")
        else:  # object arrays carry a list
            arr = np.array(raw, dtype=dtype).reshape(shape, order="F" if fortran else "C")
        self._keep(arr)

    def _keep(self, arr: np.ndarray) -> None:
        if arr.nbytes >= _LARGE and arr.dtype != object and _Array.sink is not None:
            self.path = _Array.sink / f"array_{_Array.counter:04d}.npy"
            _Array.counter += 1
            np.save(self.path, arr)
        else:
            self.value = np.array(arr)


def _frombuffer(buf: Any, dtype: Any, shape: Any, order: str) -> _Array:
    """numpy's protocol-5 reduce path (numpy.core.numeric._frombuffer)."""
    out = _Array()
    out._keep(np.frombuffer(buf, dtype=dtype).reshape(shape, order=order))
    return out


def _big(obj: Any) -> bool:
    if isinstance(obj, (bytes, bytearray)):
        return len(obj) >= _LARGE
    return isinstance(obj, tuple) and any(isinstance(o, (bytes, bytearray)) and len(o) >= _LARGE for o in obj)


class _LowMemoryUnpickler(pickle._Unpickler):  # the pure-Python unpickler, whose memo can be controlled
    """Does not memoize large byte strings (or tuples holding them), so each array's data is freed once written."""

    dispatch = dict(pickle._Unpickler.dispatch)

    def find_class(self, module: str, name: str) -> Any:
        if module.startswith("numpy") and name == "_reconstruct":
            return _Array
        if module.startswith("numpy") and name == "_frombuffer":
            return _frombuffer
        return super().find_class(module, name)

    def _store(self, i: int) -> None:
        obj = self.stack[-1]
        self.memo[i] = None if _big(obj) else obj

    def load_memoize(self) -> None:
        self._store(len(self.memo))

    def load_binput(self) -> None:
        self._store(self.read(1)[0])

    def load_long_binput(self) -> None:
        self._store(int.from_bytes(self.read(4), "little"))

    def load_put(self) -> None:
        self._store(int(self.readline()[:-1]))

    dispatch[pickle.MEMOIZE[0]] = load_memoize
    dispatch[pickle.BINPUT[0]] = load_binput
    dispatch[pickle.LONG_BINPUT[0]] = load_long_binput
    dispatch[pickle.PUT[0]] = load_put


def _materialise(obj: Any, out_dir: Path, key: str, index: dict[str, Any]) -> Any:
    """Replace placeholders by index entries (large arrays, renamed to their key) or plain values."""
    if isinstance(obj, _Array):
        if obj.path is None:
            return obj.value
        target = out_dir / f"{key}.npy"
        obj.path.replace(target)
        index[key] = target.name
        return None
    if isinstance(obj, dict):
        return {k: _materialise(v, out_dir, f"{key}.{k}" if key else str(k), index) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_materialise(v, out_dir, f"{key}.{i}", index) for i, v in enumerate(obj)]
    return obj


def unpack(pkl: str | Path, out_dir: str | Path = CACHE_DIR) -> Path:
    """Read the released pkl once and write every large array to out_dir/<split>.<key>.npy; small values (ids, labels,
    lengths, transcripts) go to out_dir/small.pkl. Returns out_dir. The pkl must be the released file (SHA-256)."""
    out_dir = resolve(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    _Array.sink, _Array.counter = out_dir, 0
    try:
        with open(resolve(pkl), "rb") as f:
            data = _LowMemoryUnpickler(f).load()
    finally:
        _Array.sink = None
    index: dict[str, Any] = {}
    small = _materialise(data, out_dir, "", index)
    with open(out_dir / "small.pkl", "wb") as f:
        pickle.dump(small, f, protocol=4)
    (out_dir / INDEX_FILE).write_text(json.dumps({"arrays": index}, indent=1) + "\n", encoding="utf-8")
    return out_dir


def load(out_dir: str | Path = CACHE_DIR) -> dict[str, dict[str, Any]]:
    """The unpacked release: split -> key -> value, large arrays memory-mapped read-only."""
    out_dir = resolve(out_dir)
    index = json.loads((out_dir / INDEX_FILE).read_text(encoding="utf-8"))["arrays"]
    with open(out_dir / "small.pkl", "rb") as f:
        data = pickle.load(f)
    for key, name in index.items():
        split, field = key.split(".", 1)
        data[split][field] = np.load(out_dir / name, mmap_mode="r")
    return data


def load_label_csv(path: str | Path) -> pd.DataFrame:
    """label.csv as released (header row checked by the P28 audit); ids kept as strings."""
    df = pd.read_csv(resolve(path), dtype=str, keep_default_na=False, encoding="utf-8")
    df.insert(0, "id", [f"{v}{ID_SEPARATOR}{c}" for v, c in zip(df["video_id"], df["clip_id"])])
    return df


__all__ = ["SPLITS", "MODALITY_KEYS", "LABEL_SCALE", "CACHE_DIR", "unpack", "load", "load_label_csv", "sha256_file"]
