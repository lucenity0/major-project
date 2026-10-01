"""P01: audit CH-SIMS v1 exactly as released. Read-only: the data is never modified.

    .venv/Scripts/python -m experiments.p01_audit_ch_sims

Checks provenance (SHA-256), the official splits, all three modalities, the multimodal and unimodal
labels, missing values, duplicates, label ranges, segment durations and the available metadata.
Every file's SHA-256 is computed before and after the audit to show nothing was changed.

Writes results/p01_audit_ch_sims/{audit.json, report.md, raw_clip_manifest.csv} and
figures/p01_audit_ch_sims/{label_distributions.png, segment_durations.png}.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from common import ch_sims
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir

PROMPT, SLUG, TITLE = "P01", "audit_ch_sims", "Audit CH-SIMS"
LABELS = ("M", "T", "A", "V")
LABEL_NAMES = {"M": "multimodal", "T": "text", "A": "audio", "V": "visual"}
# modality -> (feature key, length key) in the official pkl
MODALITIES = {"text": ("text", None), "audio": ("audio", "audio_lengths"), "visual": ("vision", "vision_lengths")}
TOL = 1e-6
EXTREME_ABS = 1e6  # descriptive flag only: normal audio/visual feature values are below ~1e3 in magnitude


def rel(path: Path) -> str:
    return path.resolve().relative_to(PROJECT_ROOT).as_posix()


def describe(values: np.ndarray | pd.Series) -> dict[str, float]:
    v = np.asarray(values, dtype=float)
    return {
        "n": int(v.size),
        "min": float(v.min()),
        "max": float(v.max()),
        "mean": float(v.mean()),
        "std": float(v.std(ddof=1)) if v.size > 1 else 0.0,
        "median": float(np.median(v)),
    }


# --- provenance ---------------------------------------------------------------------------------


def hash_release_files(ds: dict[str, Any]) -> dict[str, dict[str, Any]]:
    files = {"label.csv": ds["label_csv"], "Processed/unaligned_39.pkl": ds["features_pkl"], "Raw.zip": ds["raw_zip"]}
    out = {}
    for name, path in files.items():
        p = ch_sims.resolve(path)
        entry: dict[str, Any] = {"path": path, "present": p.is_file(), "drive_file_id": ds["source"]["file_ids"].get(name)}
        if p.is_file():
            entry.update(bytes=p.stat().st_size, sha256=ch_sims.sha256_file(p))
            published = ds["source"]["published_sha256"].get(name)
            entry["published_sha256"] = published
            entry["matches_published"] = None if published is None else entry["sha256"] == published
        out[name] = entry
    return out


# --- tables -------------------------------------------------------------------------------------


def sample_frame(feats: dict[str, dict[str, Any]]) -> pd.DataFrame:
    rows = []
    for split in ch_sims.SPLITS:
        part = feats[split]
        for i, sid in enumerate(part["id"]):
            row = {"id": sid, "split": split, "index": i, "raw_text": part["raw_text"][i]}
            row.update({k: float(part[key][i]) for k, key in ch_sims.REGRESSION_KEYS.items()})
            row["class"] = int(part["classification_labels"][i])
            row["audio_len"] = int(part["audio_lengths"][i])
            row["vision_len"] = int(part["vision_lengths"][i])
            rows.append(row)
    return pd.DataFrame(rows)


# --- audits -------------------------------------------------------------------------------------


def audit_ids_and_splits(csv: pd.DataFrame, pk: pd.DataFrame) -> dict[str, Any]:
    split_sets = {s: set(pk.loc[pk.split == s, "id"]) for s in ch_sims.SPLITS}
    overlaps = {
        f"{a}&{b}": len(split_sets[a] & split_sets[b])
        for i, a in enumerate(ch_sims.SPLITS)
        for b in ch_sims.SPLITS[i + 1 :]
    }
    merged = csv.merge(pk[["id", "split"]], on="id", how="outer", indicator=True)
    both = merged[merged["_merge"] == "both"]
    videos = csv.groupby("video_id")
    video_splits = videos["mode"].nunique()
    clips_per_video = videos.size()
    return {
        "pkl_counts": {s: int((pk.split == s).sum()) for s in ch_sims.SPLITS},
        "csv_counts": {s: int((csv["mode"] == s).sum()) for s in ch_sims.SPLITS},
        "csv_other_modes": sorted(set(csv["mode"]) - set(ch_sims.SPLITS)),
        "total_pkl": int(len(pk)),
        "total_csv": int(len(csv)),
        "duplicate_ids_pkl": int(pk["id"].duplicated().sum()),
        "duplicate_ids_csv": int(csv["id"].duplicated().sum()),
        "ids_only_in_csv": sorted(merged.loc[merged["_merge"] == "left_only", "id"]),
        "ids_only_in_pkl": sorted(merged.loc[merged["_merge"] == "right_only", "id"]),
        "csv_mode_equals_pkl_split": int((both["mode"] == both["split"]).sum()),
        "csv_mode_differs_from_pkl_split": sorted(both.loc[both["mode"] != both["split"], "id"]),
        "id_overlap_between_splits": overlaps,
        "source_videos": int(csv["video_id"].nunique()),
        "clips_per_video": describe(clips_per_video),
        "videos_in_more_than_one_split": int((video_splits > 1).sum()),
        "videos_in_all_three_splits": int((video_splits == 3).sum()),
    }


def audit_label_columns(csv: pd.DataFrame, pk: pd.DataFrame) -> dict[str, Any]:
    """Verify the inferred meaning of every label.csv column against the labels stored in the pkl."""
    m = csv.merge(pk, on="id", how="inner", suffixes=("_csv", "_pkl"))
    column_map = {"label": "M", "label_T": "T", "label_A": "A", "label_V": "V"}
    checks = {}
    for col, key in column_map.items():
        diff = (m[col].astype(float) - m[key]).abs()
        checks[f"{col} == pkl {ch_sims.REGRESSION_KEYS[key]}"] = {
            "agree": int((diff <= TOL).sum()),
            "disagree": int((diff > TOL).sum()),
        }
    text_equal = m["text"] == m["raw_text"]
    stripped_equal = m["text"].str.strip() == m["raw_text"].str.strip()
    checks["text == pkl raw_text"] = {"agree": int(text_equal.sum()), "disagree": int((~text_equal).sum()),
                                      "agree_after_strip": int(stripped_equal.sum())}
    annotation_from_class = m["class"].map(ch_sims.CLASS_NAMES)
    checks["annotation == CLASS_NAMES[classification_labels]"] = {
        "agree": int((annotation_from_class == m["annotation"]).sum()),
        "disagree": int((annotation_from_class != m["annotation"]).sum()),
    }
    sign_class = np.select([m["M"] < -TOL, m["M"] > TOL], [0, 2], default=1)
    checks["classification_labels == sign(multimodal label)"] = {
        "agree": int((sign_class == m["class"]).sum()),
        "disagree": int((sign_class != m["class"]).sum()),
        "disagreeing_ids": sorted(m.loc[sign_class != m["class"], "id"])[:50],
    }
    return {"columns_assumed": list(ch_sims.LABEL_CSV_COLUMNS), "checks": checks}


def audit_labels(pk: pd.DataFrame) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key in LABELS:
        values = pk[key].round(6) + 0.0  # + 0.0 turns -0.0 into 0.0
        out[key] = {
            "name": LABEL_NAMES[key],
            "range": [float(values.min()), float(values.max())],
            "value_set": sorted(float(v) for v in values.unique()),
            "nan": int(pk[key].isna().sum()),
            "overall": describe(values),
            "per_split": {s: describe(values[pk.split == s]) for s in ch_sims.SPLITS},
            "value_counts_per_split": {
                s: {f"{v:.1f}": int(c) for v, c in values[pk.split == s].value_counts().sort_index().items()}
                for s in ch_sims.SPLITS
            },
        }
    out["class_counts_per_split"] = {
        s: {ch_sims.CLASS_NAMES[c]: int(n) for c, n in sorted(Counter(pk.loc[pk.split == s, "class"]).items())}
        for s in ch_sims.SPLITS
    }
    sign = {k: np.sign(pk[k].round(6)) for k in LABELS}
    out["unimodal_vs_multimodal"] = {
        k: {
            "label_differs_from_M": int((pk[k].round(6) != pk["M"].round(6)).sum()),
            "sign_differs_from_M": int((sign[k] != sign["M"]).sum()),
            "pearson_with_M": float(np.corrcoef(pk[k], pk["M"])[0, 1]),
        }
        for k in ("T", "A", "V")
    }
    return out


def audit_modalities(feats: dict[str, dict[str, Any]], pk: pd.DataFrame) -> tuple[dict[str, Any], dict[str, set[str]]]:
    """Per split and modality: shape, dtype, NaN/Inf, all-zero samples, lengths and padding."""
    report: dict[str, Any] = {}
    missing: dict[str, set[str]] = {m: set() for m in MODALITIES}
    for split in ch_sims.SPLITS:
        part = feats[split]
        ids = np.asarray(part["id"])
        report[split] = {}
        for modality, (key, len_key) in MODALITIES.items():
            arr = np.asarray(part[key])
            flat = arr.reshape(arr.shape[0], -1)
            nan = np.isnan(flat).any(axis=1)
            inf = np.isinf(flat).any(axis=1)
            all_zero = ~np.any(flat != 0, axis=1)
            entry: dict[str, Any] = {
                "shape": list(arr.shape),
                "dtype": str(arr.dtype),
                "samples_with_nan": int(nan.sum()),
                "samples_with_inf": int(inf.sum()),
                "all_zero_samples": int(all_zero.sum()),
                "value_range": [float(np.nanmin(flat)), float(np.nanmax(flat))],
            }
            bad = nan | inf | all_zero
            if len_key is not None:
                lengths = np.asarray(part[len_key])
                nonzero_frames = np.any(arr != 0, axis=2)  # (N, T): frame has any non-zero value
                beyond = np.array([nonzero_frames[i, lengths[i]:].any() for i in range(len(lengths))])
                last_nonzero = np.array([np.flatnonzero(r)[-1] + 1 if r.any() else 0 for r in nonzero_frames])
                # Descriptive only (no sample is excluded): sequences whose valid frames hold at most two distinct
                # vectors, and values far outside the normal feature scale.
                distinct = np.array([len(np.unique(arr[i, : max(lengths[i], 1)], axis=0)) for i in range(len(lengths))])
                absmax = np.abs(flat).max(axis=1)
                degenerate = (distinct <= 2) & (lengths > 2) | (absmax > EXTREME_ABS)
                valid = np.arange(arr.shape[1])[None, :] < lengths[:, None]  # (N, T) frame within length
                extreme = (np.abs(arr) > EXTREME_ABS) & valid[:, :, None]
                extreme_frames = extreme.any(axis=2)
                affected = extreme_frames.any(axis=1)
                entry.update(
                    extreme_dims=np.flatnonzero(extreme.any(axis=(0, 1))).tolist(),
                    extreme_frames=int(extreme_frames.sum()),
                    extreme_frame_share_in_affected_samples=describe(
                        extreme_frames[affected].sum(axis=1) / lengths[affected]) if affected.any() else None,
                    unaffected_samples_abs_max=describe(absmax[~affected]),
                    samples_with_abs_value_over_1e6=int((absmax > EXTREME_ABS).sum()),
                    samples_with_at_most_2_distinct_frames_and_length_over_2=int(((distinct <= 2) & (lengths > 2)).sum()),
                    degenerate_samples=sorted(ids[degenerate].tolist()),
                )
                entry.update(
                    max_frames=int(arr.shape[1]),
                    lengths=describe(lengths),
                    zero_length_samples=int((lengths == 0).sum()),
                    length_exceeds_max_frames=int((lengths > arr.shape[1]).sum()),
                    nonzero_frames_beyond_length=int(beyond.sum()),
                    last_nonzero_frame_equals_length=int((last_nonzero == np.minimum(lengths, arr.shape[1])).sum()),
                )
                bad |= lengths == 0
            else:
                bert = np.asarray(part["text_bert"])
                ids_row, mask_row, segment_row = bert[:, 0, :], bert[:, 1, :], bert[:, 2, :]
                tokens = mask_row.sum(axis=1)
                raw_text = np.asarray(part["raw_text"], dtype=object)
                empty_text = np.array([not str(t).strip() for t in raw_text])
                entry.update(
                    text_bert_shape=list(bert.shape),
                    text_bert_rows="[input_ids, attention_mask, segment_ids] (row 1 is 0/1 and row 0 starts with [CLS]=101)",
                    mask_is_binary=bool(np.isin(mask_row, (0, 1)).all()),
                    segment_ids_all_zero=bool((segment_row == 0).all()),
                    starts_with_cls_101=int((ids_row[:, 0] == 101).sum()),
                    tokens_incl_cls_sep=describe(tokens),
                    truncated_at_max_tokens=int((tokens >= bert.shape[2]).sum()),
                    only_cls_sep=int((tokens <= 2).sum()),
                    empty_raw_text=int(empty_text.sum()),
                )
                bad |= empty_text | (tokens <= 2)
            report[split][modality] = entry
            missing[modality].update(ids[bad].tolist())
    return report, missing


def feature_hashes(feats: dict[str, dict[str, Any]]) -> pd.DataFrame:
    rows = []
    for split in ch_sims.SPLITS:
        part = feats[split]
        arrays = {m: np.ascontiguousarray(part[key]) for m, (key, _) in MODALITIES.items()}
        for i, sid in enumerate(part["id"]):
            row = {"id": sid, "split": split}
            for m, arr in arrays.items():
                row[m] = hashlib.sha256(arr[i].tobytes()).hexdigest()
            rows.append(row)
    return pd.DataFrame(rows)


def duplicate_groups(df: pd.DataFrame, column: str) -> dict[str, Any]:
    groups = df.groupby(column)
    sizes = groups.size()
    dup_keys = sizes[sizes > 1].index
    dups = df[df[column].isin(dup_keys)]
    cross = dups.groupby(column)["split"].nunique()
    examples = sorted([f"{i} ({s})" for i, s in sorted(zip(g["id"], g["split"]))] for _, g in dups.groupby(column))[:20]
    return {
        "groups": int(len(dup_keys)),
        "samples_in_groups": int(len(dups)),
        "groups_spanning_splits": int((cross > 1).sum()),
        "example_groups": examples,
    }


def duplicate_details(pk: pd.DataFrame, hashes: pd.DataFrame, clips: pd.DataFrame | None) -> list[dict[str, Any]]:
    """Every sample that shares its visual or all-three feature arrays with another sample, with what is
    needed to judge it: split, transcript, labels, raw-clip hash."""
    keyed = hashes.assign(all3=hashes["text"] + hashes["audio"] + hashes["visual"])
    info = pk.set_index("id")
    clip_sha = clips.set_index("id")["sha256"] if clips is not None and "sha256" in clips else None
    details = []
    for kind in ("all3", "visual"):
        sizes = keyed.groupby(kind).size()
        for key in sorted(sizes[sizes > 1].index):
            ids = sorted(keyed.loc[keyed[kind] == key, "id"])
            details.append({
                "identical": "text+audio+visual features" if kind == "all3" else "visual features",
                "samples": [{
                    "id": i,
                    "split": info.at[i, "split"],
                    "transcript": info.at[i, "raw_text"],
                    "labels": {k: info.at[i, k] for k in LABELS},
                    "raw_clip_sha256": None if clip_sha is None else clip_sha.get(i),
                } for i in ids],
                "same_raw_clip": None if clip_sha is None else len({clip_sha.get(i) for i in ids}) == 1,
                "raw_clip_byte_comparison": compare_clip_bytes(clips, ids) if clip_sha is not None else None,
            })
    return details


def compare_clip_bytes(clips: pd.DataFrame, ids: list[str]) -> list[dict[str, Any]]:
    """Byte-level comparison of the first clip of a group with each other clip (equal-size files only)."""
    paths = clips.set_index("id")["path"]
    first = (PROJECT_ROOT / paths[ids[0]]).read_bytes()
    out = []
    for other_id in ids[1:]:
        other = (PROJECT_ROOT / paths[other_id]).read_bytes()
        entry: dict[str, Any] = {"pair": [ids[0], other_id], "bytes": [len(first), len(other)]}
        if len(first) == len(other):
            diff = np.flatnonzero(np.frombuffer(first, np.uint8) != np.frombuffer(other, np.uint8))
            entry.update(differing_bytes=int(diff.size),
                         differing_offsets_range=[int(diff.min()), int(diff.max())] if diff.size else None)
        out.append(entry)
    return out


def audit_duplicates(pk: pd.DataFrame, hashes: pd.DataFrame, clips: pd.DataFrame | None) -> dict[str, Any]:
    text = pk[["id", "split"]].assign(raw_text=pk["raw_text"].str.strip())
    out = {
        "duplicate_ids": int(pk["id"].duplicated().sum()),
        "identical_transcripts": duplicate_groups(text, "raw_text"),
        "identical_text_features": duplicate_groups(hashes, "text"),
        "identical_audio_features": duplicate_groups(hashes, "audio"),
        "identical_visual_features": duplicate_groups(hashes, "visual"),
        "identical_all_three_feature_arrays": duplicate_groups(
            hashes.assign(all3=hashes["text"] + hashes["audio"] + hashes["visual"]), "all3"
        ),
    }
    if clips is not None:
        present = clips[clips["present"]]
        out["identical_raw_clips"] = duplicate_groups(present, "sha256")
    out["feature_duplicate_details"] = duplicate_details(pk, hashes, clips)
    return out


# --- raw clips ----------------------------------------------------------------------------------


def ffprobe(path: Path) -> dict[str, Any]:
    cmd = [
        "ffprobe", "-v", "error", "-of", "json",
        "-show_entries", "format=duration:stream=codec_type,codec_name,width,height,avg_frame_rate,sample_rate,channels",
        str(path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if proc.returncode != 0:
        return {"probe_error": proc.stderr.strip()[:200]}
    info = json.loads(proc.stdout)
    streams = info.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), {})
    audio = next((s for s in streams if s.get("codec_type") == "audio"), {})
    fps = video.get("avg_frame_rate", "0/1")
    num, den = (fps.split("/") + ["1"])[:2]
    return {
        "duration_s": float(info.get("format", {}).get("duration", "nan")),
        "has_video": bool(video),
        "has_audio": bool(audio),
        "video_codec": video.get("codec_name"),
        "width": video.get("width"),
        "height": video.get("height"),
        "fps": round(float(num) / float(den), 3) if float(den) else None,
        "audio_codec": audio.get("codec_name"),
        "audio_sample_rate": int(audio["sample_rate"]) if audio.get("sample_rate") else None,
        "audio_channels": audio.get("channels"),
    }


def audit_raw_clips(ds: dict[str, Any], csv: pd.DataFrame, run: Run) -> tuple[dict[str, Any], pd.DataFrame | None]:
    zip_path, raw_dir = ch_sims.resolve(ds["raw_zip"]), ch_sims.resolve(ds["raw_dir"])
    if not zip_path.is_file():
        return {"available": False, "note": "Raw.zip not present"}, None
    with zipfile.ZipFile(zip_path) as zf:
        members = [i for i in zf.infolist() if not i.is_dir()]
        run.logger.info("testing CRCs of %d zip members", len(members))
        first_bad = zf.testzip()
    # zip member path -> size; members are "<video_id>/<clip_id>.mp4" and are extracted into raw_dir as is
    member_sizes = {i.filename: i.file_size for i in members}
    prefix = ""
    clip_members = {name: size for name, size in member_sizes.items() if name.startswith(prefix) and name.endswith(".mp4")}
    other_members = sorted(set(member_sizes) - set(clip_members))

    def one(row: pd.Series) -> dict[str, Any]:
        path = ch_sims.raw_clip_path(ds["raw_dir"], row.video_id, row.clip_id)
        entry: dict[str, Any] = {"id": row.id, "split": row.mode, "video_id": row.video_id, "clip_id": row.clip_id,
                                 "path": rel(path), "present": path.is_file()}
        if entry["present"]:
            member = f"{prefix}{row.video_id}/{row.clip_id}.mp4"
            entry.update(bytes=path.stat().st_size, sha256=ch_sims.sha256_file(path),
                         in_zip=member in clip_members, size_matches_zip=clip_members.get(member) == path.stat().st_size)
            entry.update(ffprobe(path))
        return entry

    run.logger.info("hashing and probing %d clips", len(csv))
    with ThreadPoolExecutor(max_workers=16) as pool:  # ffprobe start-up dominates (~5 s per call on this laptop)
        clips = pd.DataFrame(list(pool.map(one, (r for r in csv.itertuples(index=False)))))
    expected = {f"{prefix}{v}/{c}.mp4" for v, c in zip(csv["video_id"], csv["clip_id"])}
    for flag in ("has_video", "has_audio", "size_matches_zip", "in_zip"):
        if flag in clips:  # a clip ffprobe could not read counts as lacking the stream
            clips[flag] = clips[flag].astype("boolean").fillna(False).astype(bool)
    present = clips[clips["present"]]
    durations = present["duration_s"].astype(float)
    summary = {
        "available": True,
        "zip_members": len(member_sizes),
        "zip_mp4_members": len(clip_members),
        "zip_other_members": other_members[:50],
        "zip_crc_ok": first_bad is None,
        "zip_first_bad_member": first_bad,
        "extracted_dir": rel(raw_dir),
        "clips_expected_from_label_csv": int(len(csv)),
        "clips_present": int(clips["present"].sum()),
        "clips_missing": sorted(clips.loc[~clips["present"], "id"]),
        "zip_mp4_not_in_label_csv_count": len(set(clip_members) - expected),
        "zip_mp4_not_in_label_csv_first_50": sorted(set(clip_members) - expected)[:50],
        "zip_mp4_not_in_label_csv_per_video": dict(sorted(Counter(n.split("/")[0] for n in set(clip_members) - expected).items())),
        "extracted_size_mismatch_vs_zip": int((~present["size_matches_zip"].astype(bool)).sum()),
        "probe_errors": int(present.get("probe_error", pd.Series(dtype=object)).notna().sum()),
        "clips_without_video_stream": sorted(present.loc[~present["has_video"].astype(bool), "id"]),
        "clips_without_audio_stream": sorted(present.loc[~present["has_audio"].astype(bool), "id"]),
        "duration_s": {"all": describe(durations), **{s: describe(durations[present["split"] == s]) for s in ch_sims.SPLITS}},
        "fps": {str(k): int(v) for k, v in present["fps"].value_counts().sort_index().items()},
        "resolution": {f"{w}x{h}": int(n) for (w, h), n in present.groupby(["width", "height"]).size().items()},
        "audio_sample_rate": {str(k): int(v) for k, v in present["audio_sample_rate"].value_counts().sort_index().items()},
        "audio_channels": {str(k): int(v) for k, v in present["audio_channels"].value_counts().sort_index().items()},
    }
    return summary, clips


# --- figures ------------------------------------------------------------------------------------

SPLIT_COLORS = {"train": "#2a78d6", "valid": "#eb6834", "test": "#1baf7a"}  # reference palette slots 1-3
INK, INK_2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"


def _style(ax) -> None:
    ax.set_facecolor(SURFACE)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(colors=MUTED, labelsize=8, length=0)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def plot_label_distributions(labels: dict[str, Any], path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    values = [f"{v + 0.0:.1f}" for v in np.round(np.arange(-1.0, 1.01, 0.2), 1)]  # + 0.0: no "-0.0" key
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.4), sharey=True, facecolor=SURFACE)
    width = 0.27
    x = np.arange(len(values))
    for ax, key in zip(axes.flat, LABELS):
        _style(ax)
        for j, split in enumerate(ch_sims.SPLITS):
            counts = labels[key]["value_counts_per_split"][split]
            n = sum(counts.values())
            share = [100 * counts.get(v, 0) / n for v in values]
            ax.bar(x + (j - 1) * width, share, width=width - 0.03, color=SPLIT_COLORS[split], label=split, linewidth=0)
        ax.set_title(f"{LABEL_NAMES[key].capitalize()} label ({key})", color=INK, fontsize=10, loc="left")
        ax.set_xticks(x, values)
    for ax in axes[:, 0]:
        ax.set_ylabel("% of split", color=INK_2, fontsize=9)
    handles, names = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, [f"{n} (n={sum(labels['M']['value_counts_per_split'][n].values())})" for n in names],
               loc="upper right", ncol=3, frameon=False, fontsize=9, labelcolor=INK_2)
    fig.suptitle("CH-SIMS label distributions by official split", x=0.01, ha="left", color=INK, fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)


def plot_durations(clips: pd.DataFrame, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    durations = clips.loc[clips["present"], "duration_s"].astype(float)
    fig, ax = plt.subplots(figsize=(8, 3.6), facecolor=SURFACE)
    _style(ax)
    ax.hist(durations, bins=np.arange(0, np.ceil(durations.max()) + 0.5, 0.5), color="#2a78d6",
            edgecolor=SURFACE, linewidth=1)
    ax.set_xlabel("Segment duration (s)", color=INK_2, fontsize=9)
    ax.set_ylabel("Clips", color=INK_2, fontsize=9)
    ax.set_title(f"CH-SIMS raw segment durations (n={len(durations)}, median {durations.median():.2f} s)",
                 color=INK, fontsize=11, loc="left")
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)


# --- report -------------------------------------------------------------------------------------


def fmt_range(r: list[float]) -> str:
    return f"[{r[0]:.1f}, {r[1]:.1f}]"


def table1(audit: dict[str, Any]) -> list[tuple[str, str]]:
    s, lab, miss, dup = audit["splits"], audit["labels"], audit["missing"], audit["duplicates"]
    clips = dup.get("identical_raw_clips", {"groups": "n/a"})
    return [
        ("Total samples", f"{s['total_pkl']}"),
        ("Train", f"{s['pkl_counts']['train']}"),
        ("Validation", f"{s['pkl_counts']['valid']}"),
        ("Test", f"{s['pkl_counts']['test']}"),
        ("Text missing", f"{miss['text']['count']}"),
        ("Audio missing", f"{miss['audio']['count']}"),
        ("Visual missing", f"{miss['visual']['count']} (but {len(audit['degenerate_features']['visual'])} samples have extreme values in 3 visual dimensions, see notes)"
         if audit["degenerate_features"]["visual"] else f"{miss['visual']['count']}"),
        ("Duplicates", f"{dup['duplicate_ids']} duplicate IDs; {dup['identical_all_three_feature_arrays']['groups']} samples with identical T+A+V features; "
                       f"{clips['groups']} identical raw clips; {dup['identical_transcripts']['groups']} repeated transcripts "
                       f"({dup['identical_transcripts']['samples_in_groups']} samples)"),
        ("Multimodal label range", f"{fmt_range(lab['M']['range'])}, {len(lab['M']['value_set'])} values in steps of 0.2"),
        ("Text/Audio/Visual label ranges", " / ".join(fmt_range(lab[k]["range"]) for k in ("T", "A", "V"))
         + ", each in steps of 0.2"),
    ]


def write_report(path: Path, audit: dict[str, Any]) -> None:
    s, lab, mod, dup, raw = audit["splits"], audit["labels"], audit["modalities"], audit["duplicates"], audit["raw_clips"]
    prov = audit["provenance"]
    L = [f"# {PROMPT} — {TITLE}: audit report", "",
         f"CH-SIMS v1 as released by MMSA, audited read-only by `experiments/p01_audit_ch_sims.py` "
         f"(run `{audit['run_dir']}`, commit `{(audit['git_commit'] or 'unknown')[:12]}`).", "",
         "## Result table (Experiment 1)", "", "| Property | Result |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in table1(audit)]
    L += ["", "## Provenance", "", "| File | Bytes | SHA-256 | Published SHA-256 matches | Unchanged after audit |", "|---|---:|---|---|---|"]
    for name, e in prov.items():
        if e.get("present"):
            match = "—" if e["matches_published"] is None else ("yes" if e["matches_published"] else "**NO**")
            L.append(f"| `{name}` | {e['bytes']:,} | `{e['sha256']}` | {match} | {'yes' if audit['unchanged_after_audit'][name] else '**NO**'} |")
        else:
            L.append(f"| `{name}` | — | not present | — | — |")
    src = audit["source"]
    L += ["", f"Source: {src['release']} — {src['readme']} → Google Drive folder {src['folder']} · downloaded {src['downloaded']}.", ""]
    L += ["## Splits", "",
          f"- Official splits from the release, used as is: train {s['pkl_counts']['train']}, validation {s['pkl_counts']['valid']}, "
          f"test {s['pkl_counts']['test']} (total {s['total_pkl']}). `label.csv` agrees: {s['csv_counts']} "
          f"and its `mode` column matches the pkl split for {s['csv_mode_equals_pkl_split']}/{s['total_csv']} samples.",
          f"- Sample IDs are unique (duplicates: pkl {s['duplicate_ids_pkl']}, csv {s['duplicate_ids_csv']}); no ID is in two splits "
          f"({s['id_overlap_between_splits']}). IDs only in csv: {len(s['ids_only_in_csv'])}; only in pkl: {len(s['ids_only_in_pkl'])}.",
          f"- {s['source_videos']} source videos, {s['clips_per_video']['min']:.0f}–{s['clips_per_video']['max']:.0f} clips each "
          f"(median {s['clips_per_video']['median']:.0f}). The official split is at clip level: {s['videos_in_more_than_one_split']} videos "
          f"have clips in more than one split ({s['videos_in_all_three_splits']} in all three).", ""]
    L += ["## Label columns of `label.csv` (file has no header row)", "", "| Check | Agree | Disagree |", "|---|---:|---:|"]
    for name, c in audit["label_columns"]["checks"].items():
        L.append(f"| {name} | {c['agree']} | {c['disagree']} |")
    L += ["", f"Inferred columns: `{', '.join(audit['label_columns']['columns_assumed'])}`.", ""]
    L += ["## Labels", "", "| Label | Range | Values | Train mean ± std | Valid mean ± std | Test mean ± std |", "|---|---|---:|---|---|---|"]
    for k in LABELS:
        ps = lab[k]["per_split"]
        L.append(f"| {LABEL_NAMES[k]} ({k}) | {fmt_range(lab[k]['range'])} | {len(lab[k]['value_set'])} | "
                 + " | ".join(f"{ps[x]['mean']:+.3f} ± {ps[x]['std']:.3f}" for x in ch_sims.SPLITS) + " |")
    L += ["", "| Split | " + " | ".join(ch_sims.CLASS_NAMES.values()) + " |", "|---|---:|---:|---:|"]
    for x in ch_sims.SPLITS:
        cc = lab["class_counts_per_split"][x]
        L.append(f"| {x} | " + " | ".join(str(cc.get(n, 0)) for n in ch_sims.CLASS_NAMES.values()) + " |")
    L += ["", "Unimodal vs multimodal label (all splits, descriptive):", "", "| Unimodal | Value differs from M | Sign differs from M | Pearson r with M |", "|---|---:|---:|---:|"]
    for k, u in lab["unimodal_vs_multimodal"].items():
        L.append(f"| {LABEL_NAMES[k]} ({k}) | {u['label_differs_from_M']} | {u['sign_differs_from_M']} | {u['pearson_with_M']:.3f} |")
    L += ["", "## Modalities (official pre-extracted features)", "",
          "| Split | Modality | Shape | NaN / Inf samples | All-zero samples | Lengths (min–max, mean) | Notes |", "|---|---|---|---|---|---|---|"]
    for x in ch_sims.SPLITS:
        for m, e in mod[x].items():
            if m == "text":
                t = e["tokens_incl_cls_sep"]
                lengths = f"{t['min']:.0f}–{t['max']:.0f} tokens, {t['mean']:.1f}"
                notes = f"{e['truncated_at_max_tokens']} at the {e['text_bert_shape'][2]}-token limit; {e['empty_raw_text']} empty transcripts"
            else:
                t = e["lengths"]
                lengths = f"{t['min']:.0f}–{t['max']:.0f} frames, {t['mean']:.1f}"
                notes = (f"{e['zero_length_samples']} zero-length; {e['length_exceeds_max_frames']} longer than {e['max_frames']} frames; "
                         f"{e['nonzero_frames_beyond_length']} with non-zero padding; {len(e['degenerate_samples'])} degenerate "
                         f"({e['samples_with_abs_value_over_1e6']} with |value| > 1e6, "
                         f"{e['samples_with_at_most_2_distinct_frames_and_length_over_2']} with ≤ 2 distinct frames)")
            L.append(f"| {x} | {m} | {tuple(e['shape'])} {e['dtype']} | {e['samples_with_nan']} / {e['samples_with_inf']} | "
                     f"{e['all_zero_samples']} | {lengths} | {notes} |")
    L += ["", "## Missing values", ""]
    for m, e in audit["missing"].items():
        L.append(f"- **{m}**: {e['count']} — {e['definition']}" + (f" IDs: {', '.join(e['ids'][:20])}" if e["ids"] else ""))
    L.append(f"- `label.csv` empty fields: {audit['csv_empty_fields']}.")
    L += ["", "## Duplicates", ""]
    for name, d in dup.items():
        if isinstance(d, dict):
            L.append(f"- {name.replace('_', ' ')}: {d['groups']} groups, {d['samples_in_groups']} samples, "
                     f"{d['groups_spanning_splits']} groups spanning splits"
                     + (f" — {'; '.join(' = '.join(g) for g in d['example_groups'])}" if d["groups"] else ""))
        elif isinstance(d, int):
            L.append(f"- {name.replace('_', ' ')}: {d}")
    L += ["", "Samples sharing feature arrays (nothing was removed; the official splits are kept as released):", "",
          "| Identical | Sample | Split | Transcript | M / T / A / V | Same raw clip |", "|---|---|---|---|---|---|"]
    for g in dup["feature_duplicate_details"]:
        same = "—" if g["same_raw_clip"] is None else ("yes" if g["same_raw_clip"] else "no")
        for s in g["samples"]:
            labels = " / ".join(f"{s['labels'][k]:+.1f}" for k in LABELS)
            L.append(f"| {g['identical']} | `{s['id']}` | {s['split']} | {s['transcript']} | {labels} | {same} |")
    L += ["", "## Raw clips and segment duration", ""]
    if raw.get("available"):
        d = raw["duration_s"]
        L += [f"- `Raw.zip`: {raw['zip_members']} members, {raw['zip_mp4_members']} mp4, CRC check {'OK' if raw['zip_crc_ok'] else 'FAILED at ' + str(raw['zip_first_bad_member'])}. "
              f"Extracted to `{raw['extracted_dir']}/` unchanged ({raw['extracted_size_mismatch_vs_zip']} size mismatches vs the zip).",
              f"- Clips present for {raw['clips_present']}/{raw['clips_expected_from_label_csv']} samples; missing: {len(raw['clips_missing'])}; "
              f"mp4 in the zip but not in label.csv (unlabeled clips, not part of the dataset's 2,281 samples): "
              f"{raw['zip_mp4_not_in_label_csv_count']}. "
              f"No video stream: {len(raw['clips_without_video_stream'])}; no audio stream: {len(raw['clips_without_audio_stream'])}.",
              f"- Container: fps {raw['fps']}; resolution {raw['resolution']}; audio sample rate {raw['audio_sample_rate']}; channels {raw['audio_channels']}.",
              "", "| Split | n | Min (s) | Median (s) | Mean ± std (s) | Max (s) |", "|---|---:|---:|---:|---|---:|"]
        for x in ("all", *ch_sims.SPLITS):
            v = d[x]
            L.append(f"| {x} | {v['n']} | {v['min']:.2f} | {v['median']:.2f} | {v['mean']:.2f} ± {v['std']:.2f} | {v['max']:.2f} |")
    else:
        L.append(f"- {raw.get('note')}")
    L += ["", "## Speaker metadata", "", f"- {audit['speaker_metadata']['note']}", "",
          "## Ambiguities (identified, not guessed)", ""]
    L += [f"{i}. {a}" for i, a in enumerate(audit["ambiguities"], 1)]
    L += ["", "## Files", "", "- `audit.json` — everything above, machine-readable",
          "- `raw_clip_manifest.csv` — per clip: id, split, path, bytes, SHA-256, duration and stream info",
          "- `../../figures/p01_audit_ch_sims/label_distributions.png`, `segment_durations.png`"]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")


# --- main ---------------------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description="P01: audit CH-SIMS as released (read-only)"))
    config = config_from_args(parser.parse_args(argv))
    ds = config["datasets"]["ch_sims"]

    with Run(PROMPT, SLUG, "audit", config) as run:
        log = run.logger
        log.info("hashing release files (before)")
        prov = hash_release_files(ds)
        for name, e in prov.items():
            log.info("%-28s present=%s sha256=%s published_match=%s", name, e["present"], e.get("sha256", "-")[:16], e.get("matches_published"))

        csv = ch_sims.load_label_csv(ds["label_csv"])
        empty_fields = {c: int((csv[c].astype(str).str.strip() == "").sum()) for c in ch_sims.LABEL_CSV_COLUMNS}
        feats = ch_sims.load_features(ds["features_pkl"])
        pk = sample_frame(feats)
        log.info("loaded %d csv rows and %d pkl samples", len(csv), len(pk))

        splits = audit_ids_and_splits(csv, pk)
        label_columns = audit_label_columns(csv, pk)
        labels = audit_labels(pk)
        modalities, missing_sets = audit_modalities(feats, pk)
        hashes = feature_hashes(feats)
        raw, clips = audit_raw_clips(ds, csv, run)
        duplicates = audit_duplicates(pk, hashes, clips)

        if clips is not None:
            no_video = set(raw["clips_without_video_stream"]) | set(raw["clips_missing"])
            no_audio = set(raw["clips_without_audio_stream"]) | set(raw["clips_missing"])
            missing_sets["audio"] |= no_audio
            missing_sets["visual"] |= no_video
        missing = {
            "text": {"definition": "empty transcript, no tokens besides [CLS]/[SEP], or text features NaN/Inf/all-zero."},
            "audio": {"definition": "audio length 0, audio features NaN/Inf/all-zero, or raw clip missing / without an audio stream."},
            "visual": {"definition": "vision length 0, visual features NaN/Inf/all-zero, or raw clip missing / without a video stream."},
        }
        for m in missing:
            missing[m].update(count=len(missing_sets[m]), ids=sorted(missing_sets[m]))

        ambiguities = [
            "label.csv has no header row. Column meanings were inferred and then verified sample by sample against the labels "
            "inside unaligned_39.pkl (see 'Label columns'); they are recorded in common/ch_sims.py.",
            "The release has no explicit missing-modality flags. 'Missing' is defined operationally in the 'Missing values' section.",
            "The release contains no speaker identities. Only the source video id is available, and the official split is at "
            "clip level, so the same source video (and presumably the same speakers) occurs in train, validation and test.",
            "The classification labels are integers 0/1/2. Their meaning (Negative/Neutral/Positive) was inferred from agreement "
            "with the annotation column of label.csv and with the sign of the multimodal label.",
            "The pkl does not say which extractors produced the text (768-d, 39 tokens), audio (33-d, 400 frames) and visual "
            "(709-d, 55 frames) features, nor the frame rates of the audio/visual sequences; P03 must document them from the "
            "CH-SIMS paper / MMSA documentation before freezing the feature pipeline.",
            "Segment duration is measured from the raw mp4 container (ffprobe), not from the feature sequence lengths.",
        ]
        degenerate_visual = sorted({i for s in ch_sims.SPLITS for i in modalities[s]["visual"]["degenerate_samples"]})
        degenerate_audio = sorted({i for s in ch_sims.SPLITS for i in modalities[s]["audio"]["degenerate_samples"]})
        degenerate = {"visual": degenerate_visual, "audio": degenerate_audio,
                      "definition": "valid frames hold at most 2 distinct vectors (length > 2) or any |value| > 1e6"}
        if degenerate_visual or degenerate_audio:
            vis = [modalities[s]["visual"] for s in ch_sims.SPLITS]
            dims = sorted({d for v in vis for d in v["extreme_dims"]})
            few = sum(v["samples_with_at_most_2_distinct_frames_and_length_over_2"] for v in vis)
            ambiguities.append(
                f"{len(degenerate_visual)} samples ({len(degenerate_visual) / len(pk):.1%}) have visual feature values with "
                f"|value| > 1e6, only in visual dimensions {dims} ({sum(v['extreme_frames'] for v in vis)} frames); all other "
                f"samples stay below ~600 in magnitude. {few} of them hold at most 2 distinct frame vectors, and some unrelated "
                "clips share byte-identical visual sequences, which suggests failed face tracking in the official feature "
                f"extraction. Audio: {len(degenerate_audio)} such samples. These samples are NOT counted as missing and nothing "
                "was excluded or changed; how to handle them (e.g. as a documented feature-quality issue, or as missing "
                "visual input) must be decided and pre-registered before any result depends on it (P03/P04)."
            )
        exact = [g for g in duplicates["feature_duplicate_details"] if g["identical"].startswith("text+audio")]
        cross_split = [g for g in exact if len({s["split"] for s in g["samples"]}) > 1]
        if exact:
            byte_notes = []
            for g in exact:
                for c in g["raw_clip_byte_comparison"] or []:
                    if c.get("differing_bytes") is not None:
                        lo, hi = c["differing_offsets_range"] or (0, 0)
                        byte_notes.append(f"{c['pair'][0]} vs {c['pair'][1]}: equal size, {c['differing_bytes']} of "
                                          f"{c['bytes'][0]:,} bytes differ (offsets {lo}–{hi})")
            ambiguities.append(
                f"{len(exact)} pairs of samples are identical in all three feature arrays, transcript and labels "
                f"({', '.join(' = '.join(s['id'] for s in g['samples']) for g in exact)}); {len(cross_split)} of them "
                "spans the official train/test boundary. Their raw clips have different SHA-256 but the same size and "
                f"duration ({'; '.join(byte_notes)}): the differences sit in the mp4 header, consistent with one clip saved "
                "twice under two IDs (P02 compares the decoded media). The official splits are kept as released (the "
                "protocol forbids modifying them); later prompts should report whether results change without the "
                "cross-split duplicate."
            )
        if duplicates["identical_transcripts"]["groups"]:
            text = pk.assign(t=pk["raw_text"].str.strip()).merge(hashes[["id", "audio", "visual"]], on="id")
            groups = [g for _, g in text.groupby("t") if len(g) > 1]
            distinct_av = sum(g["audio"].nunique() == len(g) for g in groups)
            ambiguities.append(
                f"{len(groups)} transcripts occur in more than one sample "
                f"({duplicates['identical_transcripts']['samples_in_groups']} samples). In {distinct_av} of these groups every "
                "sample has different audio features, i.e. different clips that happen to share the same words; the "
                f"remaining {len(groups) - distinct_av} are the full duplicates listed above. Nothing was removed."
            )
        audit: dict[str, Any] = {
            "prompt": PROMPT,
            "title": TITLE,
            "run_id": run.run_id,
            "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
            "git_commit": run.meta["environment"]["git"]["commit"],
            "dataset": "CH-SIMS v1",
            "source": ds["source"],
            "provenance": prov,
            "splits": splits,
            "label_columns": label_columns,
            "labels": labels,
            "modalities": modalities,
            "missing": missing,
            "csv_empty_fields": empty_fields,
            "degenerate_features": degenerate,
            "duplicates": duplicates,
            "raw_clips": raw,
            "speaker_metadata": {
                "available": False,
                "note": "No speaker identity, gender or age fields exist in label.csv or unaligned_39.pkl. Available metadata: "
                        f"source video id ({splits['source_videos']} videos), clip id, transcript, labels and split.",
            },
            "ambiguities": ambiguities,
        }

        log.info("hashing release files (after)")
        after = hash_release_files(ds)
        audit["unchanged_after_audit"] = {n: prov[n].get("sha256") == after[n].get("sha256") for n in prov}
        audit["table_1"] = dict(table1(audit))

        results_dir = output_dir("results", PROMPT, SLUG)
        figures_dir = output_dir("figures", PROMPT, SLUG)
        write_json(results_dir / "audit.json", audit)
        write_report(results_dir / "report.md", audit)
        plot_label_distributions(labels, figures_dir / "label_distributions.png")
        if clips is not None:
            clips.to_csv(results_dir / "raw_clip_manifest.csv", index=False, lineterminator="\n", encoding="utf-8")
            plot_durations(clips, figures_dir / "segment_durations.png")
        for k, v in audit["table_1"].items():
            log.info("%-32s %s", k, v)
        run.log_metrics(**{f"n_{s}": n for s, n in splits["pkl_counts"].items()},
                        missing_text=missing["text"]["count"], missing_audio=missing["audio"]["count"],
                        missing_visual=missing["visual"]["count"])
        problems = [n for n, ok in audit["unchanged_after_audit"].items() if prov[n].get("present") and not ok]
        if problems:
            run.finish("failed", error=f"release files changed during the audit: {problems}")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
