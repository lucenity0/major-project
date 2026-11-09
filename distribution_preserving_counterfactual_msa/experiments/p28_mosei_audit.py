"""P28 step 1: audit CMU-MOSEI exactly as released by MMSA. Read-only: the data is never modified.

Run before the P28 specification is written, so that it rests on the facts of the release. It checks the release's
format, identity and provenance, and it computes nothing that depends on a model, an intervention or any result:
- provenance: the SHA-256 of unaligned_50.pkl against the hash published in the MMSA README
- format: keys, shapes and dtypes per split; sequence lengths; that padding follows the valid steps; [CLS]/[SEP]
- identity: label.csv and the pkl agree on ids, splits, labels and transcripts; every id has a raw clip
- values: non-finite and extreme (|value| > 1e6) entries per modality, split and dimension, in the valid steps only
- training rows only: whether the pinned bert-base-uncased reproduces the stored text features (20 random rows),
  and the audio/visual frame rates per second of clip
- raw clips: Raw.zip is extracted as-is and every id must have its clip (durations: experiments/p28_clip_durations.py)

    .venv/Scripts/python -m experiments.p28_mosei_audit

Writes results/p28_external_mosei/audit.json (counts and checks only: no labels, no transcripts, no features).
"""
from __future__ import annotations

import argparse
import json
import sys
import zipfile
from typing import Any

import numpy as np
import pandas as pd

from common import mosei
from common.ch_sims import ID_SEPARATOR, resolve, sha256_file
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed, numpy_rng

PROMPT, SLUG = "P28", "external_mosei"
EXTREME_ABS = 1e6                    # FEATURE_SPEC section 3
TEXT_ENCODER = {"repo": "google-bert/bert-base-uncased", "revision": "86b5e0934494bd15c9632b12f734a8a67f723594"}
CLS_ID, SEP_ID = 101, 102
CHUNK = 512


def describe(v: Any) -> dict[str, Any]:
    if isinstance(v, np.ndarray):
        return {"type": "ndarray", "dtype": str(v.dtype), "shape": list(v.shape)}
    if isinstance(v, list):
        first = v[0] if v else None
        return {"type": "list", "len": len(v), "item": type(first).__name__,
                "item_shape": list(np.shape(first)) if isinstance(first, np.ndarray) else None}
    return {"type": type(v).__name__}


def stats(x: np.ndarray) -> dict[str, float]:
    x = np.asarray(x, dtype=np.float64)
    return {"n": int(x.size), "min": float(x.min()), "p50": float(np.median(x)), "mean": float(x.mean()), "max": float(x.max())}


def sequence_audit(p: dict[str, Any], key: str, lengths: np.ndarray) -> dict[str, Any]:
    """Valid steps = the first `lengths` steps. Counts non-finite / extreme values inside and non-zero values outside."""
    arr = p[key]
    n, L, d = arr.shape
    nonfinite_dims, extreme_dims = np.zeros(d, dtype=np.int64), np.zeros(d, dtype=np.int64)
    rows_nonfinite = rows_extreme = rows_pad_nonzero = rows_zero_frames = 0
    max_abs_finite = 0.0
    for a in range(0, n, CHUNK):
        x = np.asarray(arr[a:a + CHUNK], dtype=np.float64)
        ln = lengths[a:a + CHUNK]
        valid = np.arange(L)[None, :] < ln[:, None]                         # (b, L)
        nf = ~np.isfinite(x) & valid[:, :, None]
        ex = np.isfinite(x) & (np.abs(x) > EXTREME_ABS) & valid[:, :, None]
        nonfinite_dims += nf.any(axis=1).sum(axis=0)
        extreme_dims += ex.any(axis=1).sum(axis=0)
        rows_nonfinite += int(nf.any(axis=(1, 2)).sum())
        rows_extreme += int(ex.any(axis=(1, 2)).sum())
        pad = ~valid[:, :, None] & (np.nan_to_num(x, nan=1.0) != 0)
        rows_pad_nonzero += int(pad.any(axis=(1, 2)).sum())
        frame_zero = (np.nan_to_num(x, nan=1.0) == 0).all(axis=2) & valid
        rows_zero_frames += int(frame_zero.any(axis=1).sum())
        fin = np.where(np.isfinite(x) & valid[:, :, None], np.abs(x), 0.0)
        max_abs_finite = max(max_abs_finite, float(fin.max()))
    return {"shape": [n, L, d], "rows_with_nonfinite": rows_nonfinite, "rows_with_extreme": rows_extreme,
            "dims_with_nonfinite": np.flatnonzero(nonfinite_dims).tolist(),
            "rows_per_dim_nonfinite": {int(k): int(nonfinite_dims[k]) for k in np.flatnonzero(nonfinite_dims)},
            "dims_with_extreme": np.flatnonzero(extreme_dims).tolist(),
            "rows_per_dim_extreme": {int(k): int(extreme_dims[k]) for k in np.flatnonzero(extreme_dims)},
            "rows_with_nonzero_padding": rows_pad_nonzero, "rows_with_an_all_zero_valid_frame": rows_zero_frames,
            "max_abs_finite_valid": max_abs_finite}


def text_audit(p: dict[str, Any]) -> dict[str, Any]:
    bert = np.asarray(p["text_bert"])
    ids, mask = bert[:, 0].astype(np.int64), bert[:, 1].astype(np.int64)
    n_tok = mask.sum(axis=1)
    prefix = all((mask[i, :n_tok[i]] == 1).all() and (mask[i, n_tok[i]:] == 0).all() for i in range(len(mask)))
    first_cls = bool((ids[:, 0] == CLS_ID).all())
    last_sep = bool((ids[np.arange(len(ids)), np.maximum(n_tok - 1, 0)] == SEP_ID).all())
    out = {"tokens": stats(n_tok), "mask_is_prefix": prefix, "first_token_cls": first_cls, "last_valid_token_sep": last_sep,
           "rows_with_tokens_le_2": int((n_tok <= 2).sum()), "rows_at_token_limit": int((n_tok >= bert.shape[2]).sum()),
           "segment_ids_all_zero": bool((bert[:, 2] == 0).all()) if bert.shape[1] > 2 else None}
    out.update(sequence_audit(p, "text", n_tok))
    return out


def load_labels(path) -> tuple[pd.DataFrame, dict[str, Any]]:
    head = resolve(path).read_text(encoding="utf-8").splitlines()[0]
    info = {"header_row": head}
    df = mosei.load_label_csv(path)
    info["columns"] = list(df.columns)
    return df, info


def identity(data: dict[str, Any], labels: pd.DataFrame) -> dict[str, Any]:
    rows = []
    for split in mosei.SPLITS:
        p = data[split]
        for i, sid in enumerate(p["id"]):
            rows.append({"id": str(sid), "split": split, "label": float(p["regression_labels"][i]),
                         "raw_text": str(p["raw_text"][i]).strip()})
    pk = pd.DataFrame(rows)
    out: dict[str, Any] = {"pkl_rows": len(pk), "csv_rows": len(labels), "pkl_unique_ids": int(pk["id"].nunique()),
                           "csv_unique_ids": int(labels["id"].nunique()),
                           "pkl_ids_well_formed": bool(pk["id"].str.count(r"\$_\$").eq(1).all())}
    m = pk.merge(labels, on="id", how="outer", indicator=True, suffixes=("", "_csv"))
    out["only_in_pkl"] = int((m["_merge"] == "left_only").sum())
    out["only_in_csv"] = int((m["_merge"] == "right_only").sum())
    both = m[m["_merge"] == "both"]
    split_col = "mode" if "mode" in both else None
    out["split_mismatch"] = int((both["split"] != both[split_col]).sum()) if split_col else None
    lab = pd.to_numeric(both["label_csv" if "label_csv" in both else "label"], errors="coerce") if "label" in labels else None
    out["label_mismatch"] = int((np.abs(lab.to_numpy() - both["label"].to_numpy()) > 1e-6).sum()) if lab is not None else None
    if "text" in both:
        norm = lambda s: " ".join(str(s).split()).lower()  # noqa: E731
        out["transcript_mismatch"] = int((both["raw_text"].map(norm) != both["text"].map(norm)).sum())
        out["transcript_mismatch_examples"] = both.loc[both["raw_text"].map(norm) != both["text"].map(norm), "id"].head(5).tolist()
    out["split_sizes"] = pk["split"].value_counts().reindex(list(mosei.SPLITS)).astype(int).to_dict()
    out["videos"] = {s: int(pk.loc[pk["split"] == s, "id"].str.split(ID_SEPARATOR, regex=False).str[0].nunique()) for s in mosei.SPLITS}
    vids = {s: set(pk.loc[pk["split"] == s, "id"].str.split(ID_SEPARATOR, regex=False).str[0]) for s in mosei.SPLITS}
    out["videos_shared_between_splits"] = {f"{a}-{b}": len(vids[a] & vids[b]) for a, b in (("train", "valid"), ("train", "test"), ("valid", "test"))}
    out["label_range"] = {s: stats(pk.loc[pk["split"] == s, "label"]) for s in mosei.SPLITS}
    out["label_zero_share"] = {s: float((pk.loc[pk["split"] == s, "label"] == 0).mean()) for s in mosei.SPLITS}
    return out


def clips(config: dict[str, Any], ids: list[str], splits: list[str], log) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Raw.zip is extracted as-is (once); every id must have its clip Raw/<video_id>/<clip_id>.mp4. Durations are
    read by experiments/p28_clip_durations.py (ffprobe, about 5 hours on this laptop)."""
    ds = config["datasets"]["cmu_mosei"]
    raw_dir = resolve(ds["raw_dir"])
    zpath = resolve(ds["raw_zip"])
    info: dict[str, Any] = {"raw_zip_present": zpath.exists(), "raw_zip_sha256": sha256_file(zpath) if zpath.exists() else None}
    if zpath.exists():
        with zipfile.ZipFile(zpath) as z:
            names = [n for n in z.namelist() if not n.endswith("/")]
            info["zip_members"] = len(names)
            info["zip_member_examples"] = names[:5]
            if not raw_dir.exists():
                log.info("extracting %s (%d members) to %s", zpath.name, len(names), raw_dir.parent)
                z.extractall(raw_dir.parent)
    files = {p.relative_to(raw_dir).with_suffix("").as_posix() for p in raw_dir.rglob("*.mp4")} if raw_dir.exists() else set()
    info["mp4_files"] = len(files)
    keys = [sid.replace(ID_SEPARATOR, "/") for sid in ids]
    df = pd.DataFrame({"id": ids, "split": splits, "present": [k in files for k in keys]})
    info["missing_clips"] = int((~df["present"]).sum())
    info["unmatched_mp4_files"] = len(files - set(keys))
    log.info("raw clips: %s", info)
    return df, info


def text_encoder_check(p: dict[str, Any], log) -> dict[str, Any]:
    """Training rows only: does the pinned bert-base-uncased reproduce the stored token features?"""
    import torch
    from transformers import BertModel

    model = BertModel.from_pretrained(TEXT_ENCODER["repo"], revision=TEXT_ENCODER["revision"]).to("cpu").eval()
    rows = np.sort(numpy_rng(derive_seed(0, "P28", "text-encoder-check")).choice(len(p["id"]), size=20, replace=False))
    out = []
    for i in rows:
        bert = np.asarray(p["text_bert"][i]).astype(np.int64)
        mask = bert[1].astype(bool)
        stored = np.asarray(p["text"][i], dtype=np.float64)[mask]
        x = torch.as_tensor(bert[0][mask][None])
        with torch.no_grad():
            h = model(input_ids=x, attention_mask=torch.ones_like(x), token_type_ids=torch.zeros_like(x)).last_hidden_state[0].double().numpy()
        cos = (h * stored).sum(1) / (np.linalg.norm(h, axis=1) * np.linalg.norm(stored, axis=1) + 1e-12)
        out.append({"row": int(i), "tokens": int(mask.sum()), "token_max_abs_diff": float(np.abs(h - stored).max()),
                    "pooled_max_abs_diff": float(np.abs(h.mean(0) - stored.mean(0)).max()), "mean_cosine": float(cos.mean())})
    res = {"encoder": TEXT_ENCODER, "rows": out, "max_token_abs_diff": max(r["token_max_abs_diff"] for r in out),
           "max_pooled_abs_diff": max(r["pooled_max_abs_diff"] for r in out), "min_mean_cosine": min(r["mean_cosine"] for r in out)}
    log.info("text encoder check (20 training rows): max token |diff| %.2e, max pooled |diff| %.2e, min cosine %.6f",
             res["max_token_abs_diff"], res["max_pooled_abs_diff"], res["min_mean_cosine"])
    return res


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: audit CMU-MOSEI as released"))
    parser.add_argument("--skip-sha", action="store_true", help="skip re-hashing the pkl when audit.json already recorded it")
    args = parser.parse_args(argv)
    config = config_from_args(args)
    ds = config["datasets"]["cmu_mosei"]
    with Run(PROMPT, SLUG, "audit", config) as run:
        log = run.logger
        out_dir = output_dir("results", PROMPT, SLUG)
        pkl = resolve(ds["features_pkl"])
        published = ds["source"]["published_sha256"]["Processed/unaligned_50.pkl"]
        sha = published if args.skip_sha else sha256_file(pkl)
        log.info("unaligned_50.pkl sha256 %s (%s)", sha, "matches" if sha == published else "DIFFERS FROM")
        if sha != published:
            raise RuntimeError("unaligned_50.pkl differs from the published MMSA hash; stop (do not use it)")
        cache = resolve(mosei.CACHE_DIR)
        if not (cache / mosei.INDEX_FILE).exists():
            log.info("unpacking the pkl to %s (low-memory unpickler)", cache)
            mosei.unpack(pkl)
        data = mosei.load()
        res: dict[str, Any] = {"prompt": PROMPT, "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
                               "git_commit": run.meta["environment"]["git"]["commit"], "pkl_sha256": sha,
                               "label_csv_sha256": sha256_file(resolve(ds["label_csv"])),
                               "format": {s: {k: describe(v) for k, v in data[s].items()} for s in mosei.SPLITS}}
        labels, res["label_csv"] = load_labels(ds["label_csv"])
        res["identity"] = identity(data, labels)
        log.info("identity: %s", {k: v for k, v in res["identity"].items() if not isinstance(v, (dict, list))})

        res["sequences"] = {}
        for s in mosei.SPLITS:
            p = data[s]
            q = {"text": text_audit(p)}
            for m, key, lk in (("audio", "audio", "audio_lengths"), ("visual", "vision", "vision_lengths")):
                ln = np.asarray(p[lk], dtype=np.int64)
                q[m] = {"lengths": stats(ln), "rows_length_zero": int((ln == 0).sum()),
                        "rows_length_over_max": int((ln > p[key].shape[1]).sum()), **sequence_audit(p, key, np.minimum(ln, p[key].shape[1]))}
                if m == "visual":
                    deg, first_zero, beyond, kept_share, len1_more = 0, 0, 0, [], 0
                    for a in range(0, len(ln), CHUNK):
                        x = np.asarray(p[key][a:a + CHUNK])
                        zero = (x == 0).all(axis=2)                                  # all-zero (failed-tracking) frames
                        fz = np.where(zero.any(axis=1), zero.argmax(axis=1), x.shape[1])
                        nzc = (~zero).sum(axis=1)
                        last = np.where((~zero).any(axis=1), x.shape[1] - np.argmax(~zero[:, ::-1], axis=1), 0)
                        lb = ln[a:a + CHUNK]
                        first_zero += int((lb == fz).sum())
                        b = last > lb
                        beyond += int(b.sum())
                        kept_share += (np.minimum(lb, nzc)[b] / nzc[b]).tolist()
                        len1_more += int(((lb == 1) & (nzc > 1)).sum())
                        for j, L in enumerate(lb):
                            deg += int(L > 2 and len(np.unique(x[j, :L], axis=0)) <= 2)
                    q[m]["visual_degenerate"] = deg
                    # the released vision_lengths stops at the first all-zero frame (EXTERNAL_MOSEI_SPEC section 2)
                    q[m]["vision_lengths_vs_frames"] = {
                        "share_length_equals_first_all_zero_frame": first_zero / len(ln),
                        "rows_with_nonzero_frames_after_length": beyond, "share_rows_with_nonzero_frames_after_length": beyond / len(ln),
                        "median_share_of_nonzero_frames_within_length_in_those_rows": float(np.median(kept_share)) if kept_share else None,
                        "rows_length_1_with_more_nonzero_frames": len1_more}
            res["sequences"][s] = q
            log.info("%s: text tokens %s | audio len %s | visual len %s | non-finite rows T/A/V %d/%d/%d | extreme rows %d/%d/%d",
                     s, q["text"]["tokens"], q["audio"]["lengths"], q["visual"]["lengths"],
                     *(q[m]["rows_with_nonfinite"] for m in ("text", "audio", "visual")),
                     *(q[m]["rows_with_extreme"] for m in ("text", "audio", "visual")))

        res["text_encoder_check_train"] = text_encoder_check(data["train"], log)

        ids = [str(i) for s in mosei.SPLITS for i in data[s]["id"]]
        splits = [s for s in mosei.SPLITS for _ in data[s]["id"]]
        _, res["raw_clips"] = clips(config, ids, splits, log)
        write_json(out_dir / "audit.json", res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
