"""Temporal occlusion, the controlled modality corruption of P24 (corruption/CORRUPTION_SPEC.md).

A contiguous block covering a fraction p of a modality's valid time steps is missing, and the pooled representation
is recomputed from the steps that remain:
- text:   the block is removed from the content token IDs, and [CLS] + kept + [SEP] is re-encoded by the pinned
          bert-base-chinese (mean of the last hidden state over all positions)
- audio:  mean over the remaining LibROSA frames (33 dims)
- visual: mean over the remaining OpenFace frames of the 706 kept dims

It acts on the time steps before pooling and uses only the sample's own sequence. It is deliberately separate from
the interventions: nothing here imports from interventions/, uses another sample, or uses a statistic of any split.

    k = min(T - 1, floor(p * T + 0.5))      steps removed (at least one valid step always remains)
    s = floor(u * (T - k + 1))              block start; one u in [0, 1) per sample and modality, shared by severities
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from common import ch_sims
from common.seed import derive_seed

MODALITIES = ("text", "audio", "visual")
SEVERITY = {"mild": 0.25, "medium": 0.50, "severe": 0.75}
TEXT_ENCODER = {"repo": "google-bert/bert-base-chinese", "revision": "8f23c25b06e129b6c986331a13d8d025a92cf0ea"}
CLS_ID, SEP_ID = 101, 102


def removed_steps(T: int, p: float) -> int:
    """k = min(T - 1, floor(p * T + 0.5)); 0 when T <= 1, so at least one valid step always remains."""
    if T < 1:
        raise ValueError(f"a sequence needs at least one valid step, got T = {T}")
    return min(T - 1, math.floor(p * T + 0.5))


def block(T: int, p: float, u: float) -> tuple[int, int]:
    """(start, k) of the occluded block [start, start + k) for T valid steps, severity p and uniform draw u."""
    if not 0.0 <= u < 1.0:
        raise ValueError(f"u must be in [0, 1), got {u}")
    k = removed_steps(T, p)
    return math.floor(u * (T - k + 1)), k


def draws(modality: str, n: int) -> np.ndarray:
    """One u per manifest row (manifest order, all splits) from the modality's own stream."""
    if modality not in MODALITIES:
        raise KeyError(modality)
    return np.random.default_rng(derive_seed(0, "P24", "occlusion", modality)).random(n)


def keep_mask(T: int, start: int, k: int) -> np.ndarray:
    """Boolean mask of the T valid steps that remain after removing [start, start + k)."""
    if not (0 <= k < max(T, 1) and 0 <= start <= T - k):
        raise ValueError(f"invalid block start={start}, k={k} for T={T}")
    keep = np.ones(T, dtype=bool)
    keep[start:start + k] = False
    return keep


def pooled_frames(frames: np.ndarray, start: int, k: int) -> np.ndarray:
    """Audio/visual: mean over the frames that remain, in float64 (FEATURE_SPEC section 2)."""
    frames = np.asarray(frames, dtype=np.float64)
    return frames[keep_mask(len(frames), start, k)].mean(axis=0)


def text_ids(ids: np.ndarray, start: int, k: int) -> np.ndarray:
    """[CLS] + content tokens without the block + [SEP]. `ids` are the n mask-1 input IDs; content = positions 1..n-2,
    and start/k index the content tokens."""
    ids = np.asarray(ids, dtype=np.int64)
    if len(ids) < 3 or ids[0] != CLS_ID or ids[-1] != SEP_ID:
        raise ValueError("expected [CLS] + at least one content token + [SEP]")
    content = ids[1:-1]
    return np.concatenate([ids[:1], content[keep_mask(len(content), start, k)], ids[-1:]])


def sequences(feats: dict[str, dict[str, Any]], sample_ids: list[str], dropped_visual: list[int]) -> dict[str, list[np.ndarray]]:
    """The valid sequences of each sample, in the given order: text input IDs (mask-1 tokens, [CLS]/[SEP] included),
    audio frames (first audio_lengths) and visual frames (first vision_lengths, the 706 kept dims)."""
    where = {sid: (split, i) for split in ch_sims.SPLITS for i, sid in enumerate(feats[split]["id"])}
    out: dict[str, list[np.ndarray]] = {m: [] for m in MODALITIES}
    keep_v = None
    for sid in sample_ids:
        split, i = where[sid]
        p = feats[split]
        bert = np.asarray(p["text_bert"][i])
        mask = bert[1].astype(bool)
        out["text"].append(bert[0][mask].astype(np.int64))
        out["audio"].append(np.asarray(p["audio"][i], dtype=np.float64)[: int(p["audio_lengths"][i])])
        vis = np.asarray(p["vision"][i], dtype=np.float64)[: int(p["vision_lengths"][i])]
        if keep_v is None:
            keep_v = np.setdiff1d(np.arange(vis.shape[1]), dropped_visual)
        out["visual"].append(vis[:, keep_v])
    return out


def steps(modality: str, seq: np.ndarray) -> int:
    """T, the number of valid steps that can be occluded (text: content tokens only)."""
    return len(seq) - 2 if modality == "text" else len(seq)


class TextEncoder:
    """The pinned release text encoder on CPU in float32, one sequence at a time (no padding)."""

    def __init__(self) -> None:
        import torch
        from transformers import BertModel

        self._torch = torch
        self.model = BertModel.from_pretrained(TEXT_ENCODER["repo"], revision=TEXT_ENCODER["revision"]).to("cpu").eval()
        for q in self.model.parameters():
            q.requires_grad_(False)

    def pooled(self, ids: np.ndarray) -> np.ndarray:
        """Mean over all positions of the last hidden state, pooled in float64."""
        torch = self._torch
        x = torch.as_tensor(np.asarray(ids, dtype=np.int64)[None])
        with torch.no_grad():
            h = self.model(input_ids=x, attention_mask=torch.ones_like(x), token_type_ids=torch.zeros_like(x)).last_hidden_state
        return h[0].to(torch.float64).numpy().mean(axis=0)
