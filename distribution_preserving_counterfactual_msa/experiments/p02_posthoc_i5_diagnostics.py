"""P02 POST-HOC diagnostics for check I5 (audio features <-> clip audio).

NOT part of the pre-registered SR1 gate and cannot change its outcome. Written after the gate run produced
I5 ERRORs, to help the supervisor judge whether they are real misalignments or false alarms of the test.

D1  Null calibration of the I5 ERROR rule: replace each sample's same-video clips by the same number of clips
    from OTHER videos (which cannot be where the sample's features came from, unless a misalignment crosses
    videos) and count how many samples the unchanged rule flags. Repeated with 5 seeds.
D2  Profile of every I5 ERROR sample: the "better" clip (adjacent or not), both durations, s_own vs s_better,
    the energy correlation between the two raw clips, and the sample's I4 / I6 results from the gate run.

    .venv/Scripts/python -m experiments.p02_posthoc_i5_diagnostics
"""
from __future__ import annotations

import argparse
import sys
from typing import Any

import numpy as np
import pandas as pd

from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed
from experiments.p02_verify_alignment import SR, arr, decode_audio, load, log_energy, s_stat, stretch, zscore_cols


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=__doc__.splitlines()[0]),
                             default_config="configs/p02_verify_alignment.yaml")
    config = config_from_args(parser.parse_args(argv))
    cfg = config["alignment"]
    results_dir = output_dir("results", "P02", "verify_alignment")
    gate = pd.read_csv(results_dir / "sample_checks.csv", keep_default_na=False, na_values=[""])

    with Run("P02", "verify_alignment", "posthoc_i5", config) as run:
        log = run.logger
        s, feats = load(config["datasets"]["ch_sims"])
        audio = decode_audio(s, PROJECT_ROOT / cfg["cache_dir"], cfg["ffmpeg_batch"], cfg["ffmpeg_workers"], log)
        win, hop = int(cfg["energy_window_s"] * SR), int(cfg["energy_hop_s"] * SR)
        energy = {sid: log_energy(x, win, hop) for sid, x in audio.items()}
        ids = list(s["id"])
        video = dict(zip(s["id"], s["video_id"]))
        same_count = s.groupby("video_id")["id"].transform("size").to_numpy() - 1
        xz_cache = {}
        s_own = np.empty(len(s))
        for k, row in s.iterrows():
            length = int(row["audio_len"])
            xz, _ = zscore_cols(arr(feats, row, "audio")[:length].astype(np.float64))
            xz_cache[k] = xz
            s_own[k] = s_stat(xz, stretch(energy[row["id"]], length)[None])[0]

        # D1: null calibration
        null_counts = []
        for rep in range(5):
            rng = np.random.default_rng(derive_seed(0, "posthoc-i5-null", rep))
            flagged = 0
            for k, row in s.iterrows():
                pool = [j for j, sid in enumerate(ids) if video[sid] != row["video_id"]]
                chosen = rng.choice(pool, size=min(int(same_count[k]), len(pool)), replace=False)
                length = int(row["audio_len"])
                vals = s_stat(xz_cache[k], np.stack([stretch(energy[ids[j]], length) for j in chosen]))
                if vals.max() >= max(s_own[k] + cfg["i5_margin"], cfg["i5_min_better"]):
                    flagged += 1
            null_counts.append(flagged)
            log.info("D1 null replicate %d: %d samples flagged by the I5 ERROR rule using other-video clips", rep, flagged)

        # D2: profile of the gate's I5 ERROR samples
        errors = gate[gate["i5"] == "ERROR"]
        pos = {sid: k for k, sid in enumerate(ids)}
        clip = dict(zip(s["id"], s["clip_id"]))
        dur = dict(zip(s["id"], s["duration_s"]))
        profile = []
        for _, g in errors.iterrows():
            i, j = g["id"], g["i5_best_same_video_id"]
            ei, ej = energy[i], energy[j]
            n = min(len(ei), len(ej))
            raw_corr = float(np.corrcoef(stretch(ei, n), stretch(ej, n))[0, 1])
            profile.append({
                "id": i, "split": g["split"], "better_clip": j,
                "clip_distance": abs(int(clip[i]) - int(clip[j])),
                "duration_s": [dur[i], dur[j]],
                "s_own": float(g["i5_s_own"]), "s_better": float(g["i5_best_same_video"]),
                "i5_max_control": float(g["i5_max_control"]),
                "raw_clip_energy_corr": raw_corr,
                "i4_rate_deviation": float(g["i4_rel_dev"]),
                "i4": g["i4"], "i6": g["i6"],
                "i6_recall_own": None if pd.isna(g["i6_recall_own"]) else float(g["i6_recall_own"]),
                "audio_len": int(s.loc[pos[i], "audio_len"]),
            })
        prof = pd.DataFrame(profile)
        out: dict[str, Any] = {
            "note": "POST-HOC diagnostics written after the gate run; not pre-registered; do not change the SR1 outcome.",
            "gate_i5_errors": int(len(errors)),
            "d1_null_flagged_per_replicate": null_counts,
            "d1_null_flagged_mean": float(np.mean(null_counts)),
            "d2_error_profile": profile,
            "d2_summary": {} if prof.empty else {
                "adjacent_better_clip (distance 1)": int((prof["clip_distance"] == 1).sum()),
                "median_audio_len_errors": float(prof["audio_len"].median()),
                "median_audio_len_all": float(s["audio_len"].median()),
                "i4_ok": int((prof["i4"] == "OK").sum()),
                "i6_ok": int((prof["i6"] == "OK").sum()),
            },
        }
        write_json(results_dir / "posthoc_i5_diagnostics.json", out)
        log.info("D1: null flags per replicate %s (mean %.1f) vs %d gate ERRORs", null_counts, np.mean(null_counts), len(errors))
        if not prof.empty:
            log.info("D2: %s", out["d2_summary"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
