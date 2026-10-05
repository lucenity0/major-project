"""P02: verify that the text, audio and visual data of every CH-SIMS sample come from the same utterance.

Implements exactly the pre-registered SR1 criteria in analysis/GATE_CRITERIA.md (checks I1-I8 and the gate
rule). Read-only: nothing is repaired, dropped or re-aligned.

    .venv/Scripts/python -m experiments.p02_verify_alignment

Writes results/p02_verify_alignment/{alignment.json, report.md, sample_checks.csv, inspection.csv}.
Decoded audio, ASR text and the frame contact sheets stay in the git-ignored cache directory
(they reproduce dataset content, which the licence does not allow us to redistribute).
"""
from __future__ import annotations

import argparse
import hashlib
import math
import re
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch
from scipy.stats import spearmanr

from common import ch_sims
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed

PROMPT, SLUG, TITLE = "P02", "verify_alignment", "Verify modality alignment"
OK, SUSPECT, ERROR, INCONCLUSIVE = "OK", "SUSPECT", "ERROR", "ASR-INCONCLUSIVE"
SR = 16000
EXTREME_ABS = 1e6  # P01 definition of a degenerate audio/visual array
SPLITS = ch_sims.SPLITS
LABEL_COLS = {"label": "M", "label_T": "T", "label_A": "A", "label_V": "V"}


# --- data ---------------------------------------------------------------------------------------


def load(ds: dict[str, Any]) -> tuple[pd.DataFrame, dict[str, dict[str, Any]]]:
    csv = ch_sims.load_label_csv(ds["label_csv"])
    feats = ch_sims.load_features(ds["features_pkl"])
    manifest = pd.read_csv(PROJECT_ROOT / "results/p01_audit_ch_sims/raw_clip_manifest.csv",
                           dtype={"clip_id": str, "video_id": str}, keep_default_na=False)
    rows = []
    for split in SPLITS:
        p = feats[split]
        for i, sid in enumerate(p["id"]):
            rows.append({"id": sid, "split": split, "index": i, "raw_text": p["raw_text"][i],
                         **{k: float(p[key][i]) for k, key in ch_sims.REGRESSION_KEYS.items()},
                         "audio_len": int(p["audio_lengths"][i]), "vision_len": int(p["vision_lengths"][i])})
    pk = pd.DataFrame(rows)
    s = pk.merge(csv, on="id", how="outer", indicator="presence")
    s = s.merge(manifest[["id", "path", "present", "duration_s", "fps"]], on="id", how="left")
    s["present"] = s["present"].astype(str).str.lower().eq("true")
    s["duration_s"] = pd.to_numeric(s["duration_s"], errors="coerce")
    s["fps"] = pd.to_numeric(s["fps"], errors="coerce")
    s = s.sort_values("id").reset_index(drop=True)
    return s, feats


def arr(feats: dict[str, dict[str, Any]], row: pd.Series, key: str) -> np.ndarray:
    return np.asarray(feats[row["split"]][key][int(row["index"])])


def degenerate(x: np.ndarray, length: int) -> bool:
    """P01 definition: <= 2 distinct frame vectors with length > 2, or any |value| > 1e6."""
    valid = x[: max(length, 1)]
    return bool((length > 2 and len(np.unique(valid, axis=0)) <= 2) or np.abs(x).max() > EXTREME_ABS)


# --- media decoding (ffmpeg, many clips per call: process start-up costs ~5 s on this laptop) -------


def cache_name(sid: str) -> str:
    return sid.replace(ch_sims.ID_SEPARATOR, "_")


def decode_audio(s: pd.DataFrame, cache: Path, batch: int, workers: int, log) -> dict[str, np.ndarray]:
    audio_dir = cache / "audio16k"
    audio_dir.mkdir(parents=True, exist_ok=True)
    todo = [(r.id, r.path) for r in s.itertuples() if not (audio_dir / f"{cache_name(r.id)}.f32").is_file()]
    log.info("decoding audio of %d clips (%d cached)", len(todo), len(s) - len(todo))
    rel_dir = audio_dir.relative_to(PROJECT_ROOT)

    def run(chunk: list[tuple[str, str]]) -> list[str]:
        # relative paths (cwd = project root) keep the command line under the Windows 32,767-character limit
        args: list[str] = ["ffmpeg", "-nostdin", "-v", "error", "-y"]
        for _, path in chunk:
            args += ["-i", path]
        for k, (sid, _) in enumerate(chunk):
            args += ["-map", f"{k}:a:0", "-ac", "1", "-ar", str(SR), "-f", "f32le", str(rel_dir / f"{cache_name(sid)}.f32")]
        proc = subprocess.run(args, capture_output=True, text=True, cwd=PROJECT_ROOT)
        if proc.returncode != 0:
            log.warning("ffmpeg batch failed: %s", proc.stderr.strip()[:300])
        return [] if proc.returncode == 0 else [sid for sid, _ in chunk]

    chunks = [todo[i : i + batch] for i in range(0, len(todo), batch)]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        failed = [sid for f in pool.map(run, chunks) for sid in f]
    if failed:
        log.warning("ffmpeg batch failures for %d clips", len(failed))
    out = {}
    for sid in s["id"]:
        f = audio_dir / f"{cache_name(sid)}.f32"
        if f.is_file() and f.stat().st_size > 0:
            out[sid] = np.fromfile(f, dtype="<f4")
    return out


def video_md5(path: Path) -> str | None:
    proc = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-map", "0:v:0", "-f", "md5", "-"],
                          capture_output=True, text=True)
    return proc.stdout.strip() if proc.returncode == 0 else None


# --- similarity helpers -------------------------------------------------------------------------


def norm_text(t: str) -> str:
    return re.sub(r"\s+", "", str(t)).lower()


def levenshtein_sim(a: str, b: str) -> float:
    if not a and not b:
        return 1.0
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return 1.0 - prev[-1] / max(len(a), len(b))


def chars(t: str) -> Counter:
    return Counter(re.findall(r"[^\W_]", str(t).lower()))


def recall(t: Counter, asr: Counter) -> float:
    n = sum(t.values())
    return float("nan") if n == 0 else sum(min(c, asr.get(ch, 0)) for ch, c in t.items()) / n


def log_energy(x: np.ndarray, win: int, hop: int) -> np.ndarray:
    if len(x) < win:
        x = np.pad(x, (0, win - len(x)))
    n = 1 + (len(x) - win) // hop
    frames = np.lib.stride_tricks.as_strided(x, shape=(n, win), strides=(x.strides[0] * hop, x.strides[0]))
    return np.log(np.sqrt((frames.astype(np.float64) ** 2).mean(axis=1)) + 1e-6)


def stretch(e: np.ndarray, length: int) -> np.ndarray:
    return np.interp(np.linspace(0.0, 1.0, length), np.linspace(0.0, 1.0, len(e)), e)


def zscore_cols(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    sd = x.std(axis=0)
    keep = sd > 1e-12
    return (x[:, keep] - x[:, keep].mean(axis=0)) / sd[keep], keep


def s_stat(xz: np.ndarray, energies: np.ndarray) -> np.ndarray:
    """max over feature dims of |Pearson r| between each energy curve (rows) and the z-scored features."""
    e = energies - energies.mean(axis=1, keepdims=True)
    sd = e.std(axis=1, keepdims=True)
    e = np.divide(e, sd, out=np.zeros_like(e), where=sd > 1e-12)
    return np.abs(e @ xz / xz.shape[0]).max(axis=1)


# --- checks -------------------------------------------------------------------------------------


def check_i1(s: pd.DataFrame) -> pd.Series:
    ok = (s["presence"] == "both") & s["present"]
    ok &= s["text"] == s["raw_text"]
    ok &= s["mode"] == s["split"]
    for col, key in LABEL_COLS.items():
        ok &= (s[col].astype(float) - s[key]).abs() <= 1e-6
    return ok.map({True: OK, False: ERROR})


def check_i2(s: pd.DataFrame, feats, cfg: dict[str, Any], log) -> pd.DataFrame:
    from transformers import BertTokenizer

    tok = BertTokenizer.from_pretrained(cfg["tokenizer"]["repo"], revision=cfg["tokenizer"]["revision"])
    max_len = cfg["tokenizer"]["max_length"]
    enc = tok(list(s["raw_text"]), max_length=max_len, truncation=True, padding="max_length")
    norm_all = [norm_text(t) for t in s["raw_text"]]
    out = []
    for k, row in s.iterrows():
        bert = arr(feats, row, "text_bert")
        exact = bool(np.array_equal(bert[0], enc["input_ids"][k]) and np.array_equal(bert[1], enc["attention_mask"][k]))
        rec = {"i2": OK, "i2_exact": exact, "i2_sim_own": 1.0 if exact else None, "i2_best_other": None}
        if not exact:
            ids = [int(t) for t, m in zip(bert[0], bert[1]) if m]
            decoded = norm_text(tok.decode(ids, skip_special_tokens=True))
            at_limit = int(bert[1].sum()) >= max_len

            def cut(t: str) -> str:
                return t[: len(decoded)] if at_limit else t

            sim_own = levenshtein_sim(decoded, cut(norm_all[k]))
            rec["i2_sim_own"] = sim_own
            if sim_own < cfg["i2_similarity"]:
                # cheap pre-filter by shared characters, then exact similarity on the best candidates
                dc = chars(decoded)
                overlap = [(sum((chars(cut(t)) & dc).values()), j) for j, t in enumerate(norm_all) if j != k]
                best = max((levenshtein_sim(decoded, cut(norm_all[j])) for _, j in sorted(overlap)[-20:]), default=0.0)
                rec["i2_best_other"] = best
                rec["i2"] = ERROR if (best > sim_own and best >= cfg["i2_similarity"]) else SUSPECT
        out.append(rec)
    df = pd.DataFrame(out, index=s.index)
    log.info("I2: %d exact, %d tokenizer differences, %d suspect, %d error", df["i2_exact"].sum(),
             ((~df["i2_exact"]) & (df["i2"] == OK)).sum(), (df["i2"] == SUSPECT).sum(), (df["i2"] == ERROR).sum())
    return df


def check_i3(s: pd.DataFrame, feats, cfg: dict[str, Any], device: torch.device, log) -> pd.DataFrame:
    from transformers import BertModel

    model = BertModel.from_pretrained(cfg["text_encoder"]["repo"], revision=cfg["text_encoder"]["revision"]).to(device).eval()
    bert = np.stack([arr(feats, r, "text_bert") for _, r in s.iterrows()])  # (N, 3, 39)
    stored = np.stack([arr(feats, r, "text") for _, r in s.iterrows()]).astype(np.float32)  # (N, 39, 768)
    rec = np.zeros_like(stored)
    bs = cfg["text_encoder"]["batch_size"]
    with torch.no_grad():
        for i in range(0, len(s), bs):
            b = torch.as_tensor(bert[i : i + bs], device=device)
            h = model(input_ids=b[:, 0], attention_mask=b[:, 1], token_type_ids=b[:, 2]).last_hidden_state
            rec[i : i + bs] = h.float().cpu().numpy()
    mask = bert[:, 1].astype(bool)

    def unit(x: np.ndarray) -> np.ndarray:
        return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12)

    ru, su = unit(rec), unit(stored)
    cos_own = np.array([(ru[i][mask[i]] * su[i][mask[i]]).sum(-1).mean() for i in range(len(s))])
    rng = np.random.default_rng(derive_seed(0, "I3"))
    n = len(s)
    max_ctrl = np.empty(n)
    for i in range(n):
        others = rng.choice(np.delete(np.arange(n), i), size=cfg["n_controls"], replace=False)
        vals = []
        for j in others:
            m = mask[i] & mask[j]
            vals.append((ru[i][m] * su[j][m]).sum(-1).mean() if m.any() else -1.0)
        max_ctrl[i] = max(vals)
    df = pd.DataFrame({"i3_cos_own": cos_own, "i3_max_control": max_ctrl}, index=s.index)
    df["i3"] = np.where(cos_own > max_ctrl, OK, SUSPECT)
    log.info("I3: cos_own median %.4f (min %.4f); max control median %.4f; %d suspect",
             np.median(cos_own), cos_own.min(), np.median(max_ctrl), (df["i3"] == SUSPECT).sum())
    del model
    torch.cuda.empty_cache()
    return df


def check_i4(s: pd.DataFrame, cfg: dict[str, Any]) -> tuple[pd.DataFrame, float]:
    cap = cfg["i4_cap_frames"]
    rate = s["audio_len"] / s["duration_s"]
    ref = float(rate[(s["split"] == "train") & (s["audio_len"] < cap)].median())
    ok_uncapped = (s["audio_len"] < cap) & ((rate / ref - 1).abs() <= cfg["i4_rate_tolerance"])
    ok_capped = (s["audio_len"] >= cap) & (s["duration_s"] * ref >= cfg["i4_cap_min_frames"])
    df = pd.DataFrame({"i4_rate": rate, "i4_rel_dev": rate / ref - 1}, index=s.index)
    df["i4"] = np.where(ok_uncapped | ok_capped, OK, SUSPECT)
    df.loc[s["duration_s"].isna(), "i4"] = SUSPECT
    return df, ref


def check_i5(s: pd.DataFrame, feats, audio: dict[str, np.ndarray], cfg: dict[str, Any], log) -> pd.DataFrame:
    win, hop = int(cfg["energy_window_s"] * SR), int(cfg["energy_hop_s"] * SR)
    energy = {sid: log_energy(x, win, hop) for sid, x in audio.items()}
    rng = np.random.default_rng(derive_seed(0, "I5"))
    ids = list(s["id"])
    by_video = s.groupby("video_id")["id"].apply(list).to_dict()
    recs = []
    for k, row in s.iterrows():
        sid = row["id"]
        others = rng.choice(np.delete(np.arange(len(ids)), k), size=cfg["n_controls"], replace=False)
        if sid not in energy:
            recs.append({"i5": SUSPECT, "i5_s_own": None, "i5_max_control": None, "i5_best_same_video": None, "i5_best_same_video_id": None})
            continue
        length = int(row["audio_len"])
        xz, keep = zscore_cols(arr(feats, row, "audio")[:length].astype(np.float64))
        s_own = float(s_stat(xz, stretch(energy[sid], length)[None])[0])
        ctrl = [ids[j] for j in others if ids[j] in energy]
        max_ctrl = float(s_stat(xz, np.stack([stretch(energy[c], length) for c in ctrl])).max())
        same = [c for c in by_video[row["video_id"]] if c != sid and c in energy]
        sv = s_stat(xz, np.stack([stretch(energy[c], length) for c in same])) if same else np.array([])
        best_sv = float(sv.max()) if sv.size else None
        best_sv_id = same[int(sv.argmax())] if sv.size else None
        status = OK if s_own > max_ctrl else SUSPECT
        if best_sv is not None and best_sv >= max(s_own + cfg["i5_margin"], cfg["i5_min_better"]):
            status = ERROR
        recs.append({"i5": status, "i5_s_own": s_own, "i5_max_control": max_ctrl,
                     "i5_best_same_video": best_sv, "i5_best_same_video_id": best_sv_id})
    df = pd.DataFrame(recs, index=s.index)
    log.info("I5: s_own median %.3f; max control median %.3f; %d suspect, %d error",
             df["i5_s_own"].median(), df["i5_max_control"].median(), (df["i5"] == SUSPECT).sum(), (df["i5"] == ERROR).sum())
    return df


def run_asr(s: pd.DataFrame, audio: dict[str, np.ndarray], cfg: dict[str, Any], cache: Path, log) -> dict[str, str]:
    asr_file = cache / "asr_whisper_small.json"
    if asr_file.is_file():
        import json

        cached = json.loads(asr_file.read_text(encoding="utf-8"))
        if cached.get("revision") == cfg["asr"]["revision"] and set(cached["text"]) >= set(audio):
            log.info("ASR: using cached transcriptions")
            return cached["text"]
    from transformers import pipeline

    asr = pipeline("automatic-speech-recognition", model=cfg["asr"]["repo"], revision=cfg["asr"]["revision"],
                   device=0, dtype=torch.float16)
    ids = [sid for sid in s["id"] if sid in audio]
    inputs = [{"raw": audio[sid], "sampling_rate": SR} for sid in ids]
    log.info("ASR: transcribing %d clips", len(ids))
    outs = asr(inputs, batch_size=cfg["asr"]["batch_size"],
               generate_kwargs={"language": cfg["asr"]["language"], "task": "transcribe"})
    text = {sid: o["text"] for sid, o in zip(ids, outs)}
    write_json(asr_file, {"repo": cfg["asr"]["repo"], "revision": cfg["asr"]["revision"], "text": text})
    del asr
    torch.cuda.empty_cache()
    return text


def check_i6(s: pd.DataFrame, asr_text: dict[str, str], cfg: dict[str, Any], log) -> pd.DataFrame:
    tchars = [chars(t) for t in s["raw_text"]]
    tlen = np.array([sum(c.values()) for c in tchars])
    tnorm = [norm_text(t) for t in s["raw_text"]]
    vocab = sorted({ch for c in tchars for ch in c})
    col = {ch: k for k, ch in enumerate(vocab)}
    counts = np.zeros((len(s), len(vocab)), dtype=np.int16)
    for i, c in enumerate(tchars):
        for ch, n in c.items():
            counts[i, col[ch]] = n
    recs = []
    for i, sid in enumerate(s["id"]):
        if sid not in asr_text:
            recs.append({"i6": INCONCLUSIVE, "i6_recall_own": None, "i6_best_other": None, "i6_best_other_id": None})
            continue
        a = chars(asr_text[sid])
        r_own = recall(tchars[i], a)
        shared = [(col[ch], n) for ch, n in a.items() if ch in col]
        if shared:
            cols, vals = zip(*shared)
            hits = np.minimum(counts[:, list(cols)], np.array(vals)).sum(axis=1)
            r_all = np.divide(hits, tlen, out=np.zeros(len(s)), where=tlen > 0)
        else:
            r_all = np.zeros(len(s))
        eligible = (tlen >= cfg["i6_min_chars"]) & (np.array(tnorm) != tnorm[i])
        eligible[i] = False
        r_masked = np.where(eligible, r_all, -1.0)
        j = int(r_masked.argmax())
        best = float(r_masked[j])
        if not math.isnan(r_own) and r_own >= cfg["i6_min_recall"]:
            status = OK
        else:
            status = INCONCLUSIVE
        base = 0.0 if math.isnan(r_own) else r_own
        if best >= max(base + cfg["i6_margin"], cfg["i6_min_better"]):
            status = ERROR
        recs.append({"i6": status, "i6_recall_own": None if math.isnan(r_own) else r_own,
                     "i6_best_other": best, "i6_best_other_id": s["id"].iloc[j]})
    df = pd.DataFrame(recs, index=s.index)
    log.info("I6: recall_own median %.3f; %d OK, %d inconclusive, %d error", df["i6_recall_own"].median(),
             (df["i6"] == OK).sum(), (df["i6"] == INCONCLUSIVE).sum(), (df["i6"] == ERROR).sum())
    return df


def check_i7(s: pd.DataFrame, cfg: dict[str, Any]) -> tuple[pd.DataFrame, float]:
    limit = np.ceil(s["duration_s"] * s["fps"])
    df = pd.DataFrame({"i7_max_frames": limit}, index=s.index)
    df["i7"] = np.where(s["vision_len"] <= limit, OK, SUSPECT)
    rho = float(spearmanr(s["vision_len"], s["duration_s"], nan_policy="omit").statistic)
    return df, rho


def check_i8(s: pd.DataFrame, feats, audio: dict[str, np.ndarray], log) -> tuple[pd.Series, list[dict[str, Any]]]:
    status = pd.Series(OK, index=s.index)
    pos = {sid: k for k, sid in enumerate(s["id"])}
    groups: list[dict[str, Any]] = []
    specs = {"text": ("text", None), "audio": ("audio", "audio_len"), "visual": ("vision", "vision_len")}
    for modality, (key, len_col) in specs.items():
        digests: dict[str, list[str]] = {}
        for _, row in s.iterrows():
            digests.setdefault(hashlib.sha256(np.ascontiguousarray(arr(feats, row, key)).tobytes()).hexdigest(), []).append(row["id"])
        for members in (m for m in digests.values() if len(m) > 1):
            members = sorted(members)
            first = s.loc[pos[members[0]]]
            is_deg = len_col is not None and degenerate(arr(feats, first, key), int(first[len_col]))
            entry: dict[str, Any] = {"modality": modality, "samples": members,
                                     "splits": [s.loc[pos[m], "split"] for m in members]}
            if is_deg:
                entry["classification"] = "feature-extraction failure (degenerate array; P03/P04)"
            else:
                if modality == "text":
                    same = len({norm_text(s.loc[pos[m], "raw_text"]) for m in members}) == 1
                    entry["media_check"] = "transcripts equal" if same else "transcripts differ"
                elif modality == "audio":
                    same = all(m in audio for m in members) and all(np.array_equal(audio[members[0]], audio[m]) for m in members[1:])
                    entry["media_check"] = "decoded PCM equal" if same else "decoded PCM differs"
                else:
                    md5s = [video_md5(PROJECT_ROOT / s.loc[pos[m], "path"]) for m in members]
                    same = md5s[0] is not None and len(set(md5s)) == 1
                    entry["media_check"] = f"decoded video MD5 {'equal' if same else 'differs'}"
                if not same:
                    entry["classification"] = "ERROR: identical features, different media"
                elif modality == "text":
                    entry["classification"] = "same transcript (OK; may be different clips with the same words)"
                else:
                    entry["classification"] = "duplicate clip (OK)"
                if not same:
                    for m in members:
                        status[pos[m]] = ERROR
            groups.append(entry)
    log.info("I8: %d groups of shared feature arrays, %d samples in ERROR", len(groups), (status == ERROR).sum())
    return status, groups


# --- inspection ---------------------------------------------------------------------------------


def pick_inspection(s: pd.DataFrame, per_split: int) -> list[str]:
    rng = np.random.default_rng(0)
    picked = []
    for split in SPLITS:
        ids = sorted(s.loc[s["split"] == split, "id"])
        picked += sorted(rng.choice(ids, size=per_split, replace=False).tolist())
    return picked


def contact_sheets(s: pd.DataFrame, picked: list[str], cache: Path, log) -> list[Path]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.image as mpimg
    import matplotlib.pyplot as plt

    frame_dir = cache / "inspection_frames"
    frame_dir.mkdir(parents=True, exist_ok=True)
    rows = s.set_index("id").loc[picked]
    for split in SPLITS:  # one ffmpeg call per split keeps the command line under the Windows limit
        part = rows[rows["split"] == split]
        args: list[str] = ["ffmpeg", "-nostdin", "-v", "error", "-y"]
        for _, row in part.iterrows():
            for q in (0.25, 0.5, 0.75):
                args += ["-ss", f"{row['duration_s'] * q:.3f}", "-i", row["path"]]
        k = 0
        for sid, _ in part.iterrows():
            for q in (25, 50, 75):
                out = frame_dir / f"{cache_name(sid)}_{q}.jpg"
                args += ["-map", f"{k}:v:0", "-frames:v", "1", "-vf", "scale=320:-2", str(out.relative_to(PROJECT_ROOT))]
                k += 1
        proc = subprocess.run(args, capture_output=True, text=True, cwd=PROJECT_ROOT)
        if proc.returncode != 0:
            log.warning("frame extraction for %s failed: %s", split, proc.stderr.strip()[:300])
    sheets = []
    for split in SPLITS:
        ids = [sid for sid in picked if rows.loc[sid, "split"] == split]
        fig, axes = plt.subplots(len(ids), 3, figsize=(9, 2.1 * len(ids)))
        for r, sid in enumerate(ids):
            for c, q in enumerate((25, 50, 75)):
                ax = axes[r, c]
                f = frame_dir / f"{cache_name(sid)}_{q}.jpg"
                if f.is_file():
                    ax.imshow(mpimg.imread(f))
                ax.set_xticks([])
                ax.set_yticks([])
                if c == 0:
                    ax.set_ylabel(sid.replace("$_$", "\n"), fontsize=7, rotation=0, ha="right", va="center")
        fig.suptitle(f"P02 inspection, {split}: frames at 25/50/75% (not for redistribution)", fontsize=9)
        fig.tight_layout()
        path = cache / f"contact_sheet_{split}.png"
        fig.savefig(path, dpi=110)
        plt.close(fig)
        sheets.append(path)
    log.info("contact sheets written to %s", cache.relative_to(PROJECT_ROOT).as_posix())
    return sheets


# --- report -------------------------------------------------------------------------------------


def write_report(path: Path, res: dict[str, Any], inspection: pd.DataFrame) -> None:
    c = res["counts"]
    L = [f"# {PROMPT} — {TITLE}: alignment report", "",
         f"Pre-registered criteria: `analysis/GATE_CRITERIA.md` (SR1, commit `{res['criteria_commit']}`). "
         f"Run `{res['run_dir']}`, code commit `{(res['git_commit'] or 'unknown')[:12]}`.", "",
         f"## Gate outcome (SR1): **{res['outcome']}**", "", res["outcome_reason"], "",
         "## Dataset-wide checks (all 2,281 samples)", "",
         "| Check | OK | SUSPECT | ERROR | ASR-INCONCLUSIVE | Key statistic |", "|---|---:|---:|---:|---:|---|"]
    for check, label in res["check_labels"].items():
        cc = c[check]
        L.append(f"| {label} | {cc.get(OK, 0)} | {cc.get(SUSPECT, 0)} | {cc.get(ERROR, 0)} | {cc.get(INCONCLUSIVE, 0)} | {res['key_stats'][check]} |")
    L += ["", f"Samples SUSPECT in at least one of I2–I7: **{res['suspect_samples']}** "
          f"({res['suspect_share']:.2%}; NEEDS-JUDGEMENT above {res['suspect_share_max']:.0%}). "
          f"Spearman ρ(vision_len, duration) = **{res['visual_spearman']:.3f}** (minimum {res['visual_spearman_min']}).", ""]
    L += ["## Shared feature arrays (I8)", "", "| Modality | Samples (split) | Media check | Classification |", "|---|---|---|---|"]
    for g in res["i8_groups"]:
        members = ", ".join(f"`{m}` ({sp})" for m, sp in zip(g["samples"], g["splits"]))
        L.append(f"| {g['modality']} | {members} | {g.get('media_check', '—')} | {g['classification']} |")
    if res["suspects"]:
        L += ["", "## SUSPECT samples", "", "| Sample | Split | Checks | Detail |", "|---|---|---|---|"]
        for x in res["suspects"]:
            L.append(f"| `{x['id']}` | {x['split']} | {', '.join(x['checks'])} | {x['detail']} |")
    if res["errors"]:
        L += ["", "## ERROR samples", "", "| Sample | Split | Checks | Detail |", "|---|---|---|---|"]
        for x in res["errors"]:
            L.append(f"| `{x['id']}` | {x['split']} | {', '.join(x['checks'])} | {x['detail']} |")
    L += ["", "## Random inspection (30 samples, 10 per split, `default_rng(0)`)", "",
          "| Sample | Split | T / A / V | I1 | I2 | I3 | I4 | I5 | I6 | I7 | I8 | ASR recall | Alignment |",
          "|---|---|---|---|---|---|---|---|---|---|---|---:|---|"]
    for _, r in inspection.iterrows():
        rec = "—" if pd.isna(r["i6_recall_own"]) else f"{r['i6_recall_own']:.2f}"
        L.append(f"| `{r['id']}` | {r['split']} | {r['availability']} | {r['i1']} | {r['i2']} | {r['i3']} | {r['i4']} | "
                 f"{r['i5']} | {r['i6']} | {r['i7']} | {r['i8']} | {rec} | {r['alignment']} |")
    L += ["", "Transcripts, ASR output and frame contact sheets for these samples are in the git-ignored cache "
          f"`{res['cache_dir']}/` (dataset content, not redistributed); see `inspection.csv` for the IDs.",
          "", "## Files", "", "- `alignment.json` — outcome, counts, statistics, I8 groups, SUSPECT/ERROR lists",
          "- `sample_checks.csv` — per sample: every check status and statistic (no transcript or ASR text)",
          "- `inspection.csv` — the 30 inspected samples"]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")


# --- main ---------------------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description="P02: verify modality alignment (SR1)"),
                             default_config="configs/p02_verify_alignment.yaml")
    config = config_from_args(parser.parse_args(argv))
    ds, cfg = config["datasets"]["ch_sims"], config["alignment"]
    cache = PROJECT_ROOT / cfg["cache_dir"]
    cache.mkdir(parents=True, exist_ok=True)

    with Run(PROMPT, SLUG, "alignment", config) as run:
        log = run.logger
        s, feats = load(ds)
        log.info("loaded %d samples", len(s))
        checks = pd.DataFrame({"id": s["id"], "split": s["split"], "video_id": s["video_id"]})
        checks["i1"] = check_i1(s)
        checks = checks.join(check_i2(s, feats, cfg, log))
        checks = checks.join(check_i3(s, feats, cfg, run.device, log))
        audio = decode_audio(s, cache, cfg["ffmpeg_batch"], cfg["ffmpeg_workers"], log)
        log.info("decoded audio for %d / %d clips", len(audio), len(s))
        i4, ref_rate = check_i4(s, cfg)
        checks = checks.join(i4)
        checks = checks.join(check_i5(s, feats, audio, cfg, log))
        asr_text = run_asr(s, audio, cfg, cache, log)
        checks = checks.join(check_i6(s, asr_text, cfg, log))
        i7, rho = check_i7(s, cfg)
        checks = checks.join(i7)
        checks["i8"], i8_groups = check_i8(s, feats, audio, log)

        status_cols = ["i1", "i2", "i3", "i4", "i5", "i6", "i7", "i8"]
        counts = {c: {k: int(v) for k, v in checks[c].value_counts().items()} for c in status_cols}
        suspect_mask = (checks[["i2", "i3", "i4", "i5", "i6", "i7"]] == SUSPECT).any(axis=1)
        error_mask = (checks[status_cols] == ERROR).any(axis=1)
        not_computed = {
            "i3": int(checks["i3_cos_own"].isna().sum()),
            "i5": int(checks["i5_s_own"].isna().sum()),
            "i6": int(len(s) - len(asr_text)),
            "i4_i7_duration": int(s["duration_s"].isna().sum()),
        }
        n = len(s)
        suspect_share = float(suspect_mask.sum() / n)
        if error_mask.any():
            outcome, reason = "FAIL", f"{int(error_mask.sum())} sample(s) have an alignment ERROR (see 'ERROR samples')."
        elif suspect_share > cfg["suspect_share_max"] or rho < cfg["visual_spearman_min"] \
                or max(not_computed.values()) > cfg["suspect_share_max"] * n:
            outcome = "NEEDS-JUDGEMENT"
            reason = (f"No ERROR, but: suspect share {suspect_share:.2%} (max {cfg['suspect_share_max']:.0%}), "
                      f"visual Spearman {rho:.3f} (min {cfg['visual_spearman_min']}), not computed {not_computed}.")
        else:
            outcome = "PASS"
            reason = (f"No ERROR in any of I1–I8; {int(suspect_mask.sum())} SUSPECT sample(s) ({suspect_share:.2%}, "
                      f"limit {cfg['suspect_share_max']:.0%}); visual Spearman {rho:.3f} ≥ {cfg['visual_spearman_min']}.")

        def detail(r: pd.Series) -> str:
            parts = []
            if r["i2"] != OK: parts.append(f"I2 sim_own={r['i2_sim_own']:.2f} best_other={r['i2_best_other']}")
            if r["i3"] != OK: parts.append(f"I3 cos_own={r['i3_cos_own']:.3f} max_ctrl={r['i3_max_control']:.3f}")
            if r["i4"] != OK: parts.append(f"I4 rate deviation {r['i4_rel_dev']:+.1%}")
            if r["i5"] != OK and r["i5_s_own"] is not None and not pd.isna(r["i5_s_own"]):
                parts.append(f"I5 s_own={r['i5_s_own']:.2f} max_ctrl={r['i5_max_control']:.2f} best_same_video={r['i5_best_same_video']}")
            if r["i6"] == ERROR: parts.append(f"I6 recall_own={r['i6_recall_own']} best_other={r['i6_best_other']:.2f} ({r['i6_best_other_id']})")
            if r["i7"] != OK: parts.append(f"I7 vision_len > {r['i7_max_frames']}")
            if r["i8"] != OK: parts.append("I8 identical features, different media")
            return "; ".join(parts)

        def listing(mask: pd.Series, kind: str) -> list[dict[str, Any]]:
            return [{"id": r["id"], "split": r["split"],
                     "checks": [c.upper() for c in status_cols if r[c] == kind], "detail": detail(r)}
                    for _, r in checks[mask].iterrows()]

        picked = pick_inspection(s, cfg["inspect_per_split"])
        sheets = contact_sheets(s, picked, cache, log)
        idx = checks.set_index("id")
        srow = s.set_index("id")

        def availability(sid: str) -> str:
            r = srow.loc[sid]
            a = "degenerate" if degenerate(arr(feats, r, "audio"), int(r["audio_len"])) else "present"
            v = "degenerate" if degenerate(arr(feats, r, "vision"), int(r["vision_len"])) else "present"
            return f"present / {a} / {v}"

        inspection = idx.loc[picked].reset_index()
        inspection["availability"] = [availability(sid) for sid in picked]
        inspection["alignment"] = ["ERROR" if (inspection.loc[k, status_cols] == ERROR).any()
                                   else "SUSPECT" if (inspection.loc[k, ["i2", "i3", "i4", "i5", "i6", "i7"]] == SUSPECT).any()
                                   else "aligned" for k in range(len(inspection))]
        write_json(cache / "inspection_text.json", {sid: {"transcript": srow.loc[sid, "raw_text"], "asr": asr_text.get(sid)} for sid in picked})

        criteria_commit = subprocess.run(["git", "log", "-1", "--format=%h", "--", "distribution_preserving_counterfactual_msa/analysis/GATE_CRITERIA.md"],
                                         capture_output=True, text=True, cwd=PROJECT_ROOT.parent).stdout.strip()
        res: dict[str, Any] = {
            "prompt": PROMPT, "title": TITLE, "run_id": run.run_id,
            "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
            "git_commit": run.meta["environment"]["git"]["commit"], "criteria_commit": criteria_commit,
            "outcome": outcome, "outcome_reason": reason,
            "counts": counts, "not_computed": not_computed,
            "suspect_samples": int(suspect_mask.sum()), "suspect_share": suspect_share,
            "suspect_share_max": cfg["suspect_share_max"], "error_samples": int(error_mask.sum()),
            "visual_spearman": rho, "visual_spearman_min": cfg["visual_spearman_min"],
            "audio_reference_rate_frames_per_s": ref_rate,
            "check_labels": {
                "i1": "I1 identity (csv, pkl, raw clip)", "i2": "I2 tokens ↔ transcript", "i3": "I3 text features ↔ tokens",
                "i4": "I4 audio length ↔ duration", "i5": "I5 audio features ↔ clip audio", "i6": "I6 speech ↔ transcript (ASR)",
                "i7": "I7 visual length ↔ clip", "i8": "I8 shared feature arrays"},
            "key_stats": {
                "i1": "exact",
                "i2": f"{int(checks['i2_exact'].sum())} exact token matches",
                "i3": f"median cos_own {checks['i3_cos_own'].median():.4f} vs median max control {checks['i3_max_control'].median():.4f}",
                "i4": f"reference rate {ref_rate:.2f} frames/s (train); median |deviation| {checks['i4_rel_dev'].abs().median():.1%}",
                "i5": f"median s_own {checks['i5_s_own'].median():.3f} vs median max control {checks['i5_max_control'].median():.3f}",
                "i6": f"median recall_own {checks['i6_recall_own'].median():.3f}",
                "i7": f"Spearman ρ(vision_len, duration) {rho:.3f}",
                "i8": f"{len(i8_groups)} groups"},
            "statistics": {
                "i3_cos_own": {"min": float(checks["i3_cos_own"].min()), "median": float(checks["i3_cos_own"].median())},
                "i5_s_own": {"min": float(checks["i5_s_own"].min()), "median": float(checks["i5_s_own"].median())},
                "i6_recall_own": {"median": float(checks["i6_recall_own"].median()),
                                  "share_ge_min": float((checks["i6_recall_own"] >= cfg["i6_min_recall"]).mean())},
            },
            "i8_groups": i8_groups,
            "suspects": listing(suspect_mask & ~error_mask, SUSPECT),
            "errors": listing(error_mask, ERROR),
            "inspection_ids": picked,
            "cache_dir": cfg["cache_dir"],
            "contact_sheets": [p.relative_to(PROJECT_ROOT).as_posix() for p in sheets],
            "tools": {"tokenizer": cfg["tokenizer"], "text_encoder": cfg["text_encoder"], "asr": cfg["asr"]},
        }
        results_dir = output_dir("results", PROMPT, SLUG)
        write_json(results_dir / "alignment.json", res)
        checks.drop(columns=["video_id"]).to_csv(results_dir / "sample_checks.csv", index=False, lineterminator="\n", float_format="%.6g")
        inspection[["id", "split", "availability", *status_cols, "i6_recall_own", "alignment"]].to_csv(
            results_dir / "inspection.csv", index=False, lineterminator="\n", float_format="%.4g")
        write_report(results_dir / "report.md", res, inspection)
        log.info("SR1 outcome: %s — %s", outcome, reason)
        run.log_metrics(outcome=outcome, suspect_samples=res["suspect_samples"], error_samples=res["error_samples"],
                        visual_spearman=rho)
    return 0


if __name__ == "__main__":
    sys.exit(main())
