"""P28: the duration of every CMU-MOSEI clip, read by ffprobe exactly as P01 read CH-SIMS (format=duration).

The duration is the nuisance of the frozen candidate rule for audio and visual (CANDIDATE_SPEC H3: clip-duration ratio
in [0.5, 2]). On this laptop one ffprobe call costs about 2 s of process start-up, so the 22,856 clips take about
5 hours; the run checkpoints every 200 clips (data/processed/p28_mosei/durations_partial.csv) and resumes.
No model, label or result is involved.

    .venv/Scripts/python -m experiments.p28_clip_durations

Writes results/p28_external_mosei/{clip_manifest.csv, clip_durations.json} (ids and durations only).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import numpy as np
import pandas as pd

from common import mosei
from common.ch_sims import ID_SEPARATOR, resolve, sha256_file
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir

PROMPT, SLUG = "P28", "external_mosei"
PARTIAL = "data/processed/p28_mosei/durations_partial.csv"
BATCH = 200


def ffprobe(path) -> dict[str, Any]:
    """P01's call (experiments/p01_audit_ch_sims.ffprobe): format duration plus the stream summary."""
    cmd = ["ffprobe", "-v", "error", "-of", "json", "-show_entries",
           "format=duration:stream=codec_type,codec_name,width,height,avg_frame_rate,sample_rate,channels", str(path)]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        return {"probe_error": proc.stderr.strip()[:200]}
    info = json.loads(proc.stdout)
    streams = info.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), {})
    num, den = (video.get("avg_frame_rate", "0/1").split("/") + ["1"])[:2]
    return {"duration_s": float(info.get("format", {}).get("duration", "nan")), "has_video": bool(video),
            "has_audio": any(s.get("codec_type") == "audio" for s in streams),
            "fps": float(num) / float(den) if float(den) else float("nan")}


def stats(x) -> dict[str, float]:
    x = np.asarray(x, dtype=np.float64)
    return {"n": int(x.size), "min": float(x.min()), "p50": float(np.median(x)), "mean": float(x.mean()), "max": float(x.max())}


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: MOSEI clip durations (ffprobe)"))
    config = config_from_args(parser.parse_args(argv))
    raw_dir = resolve(config["datasets"]["cmu_mosei"]["raw_dir"])
    with Run(PROMPT, SLUG, "clip_durations", config) as run:
        log = run.logger
        data = mosei.load()
        ids = [str(i) for s in mosei.SPLITS for i in data[s]["id"]]
        splits = {i: s for s in mosei.SPLITS for i in map(str, data[s]["id"])}
        partial = resolve(PARTIAL)
        done = pd.read_csv(partial, dtype={"id": str}) if partial.exists() else pd.DataFrame(columns=["id"])
        todo = [i for i in ids if i not in set(done["id"])]
        log.info("%d clips, %d already probed, %d to go", len(ids), len(done), len(todo))
        with ThreadPoolExecutor(max_workers=8) as ex:
            for a in range(0, len(todo), BATCH):
                chunk = todo[a:a + BATCH]
                paths = [raw_dir / f"{i.replace(ID_SEPARATOR, '/')}.mp4" for i in chunk]
                probed = ex.map(lambda q: ffprobe(q) if q.exists() else {"probe_error": "missing"}, paths)
                rows = [{"id": i, **r} for i, r in zip(chunk, probed)]
                pd.DataFrame(rows).to_csv(partial, mode="a", header=not partial.exists(), index=False, lineterminator="\n")
                log.info("probed %d / %d", len(done) + a + len(chunk), len(ids))
        allp = pd.read_csv(partial, dtype={"id": str}).drop_duplicates("id", keep="last").set_index("id").loc[ids].reset_index()
        allp.insert(1, "split", allp["id"].map(splits))
        out_dir = output_dir("results", PROMPT, SLUG)
        man = allp.sort_values("id")
        man.to_csv(out_dir / "clip_manifest.csv", index=False, lineterminator="\n")
        ok = man["duration_s"].notna()
        res: dict[str, Any] = {"prompt": PROMPT, "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
                               "git_commit": run.meta["environment"]["git"]["commit"], "tool": "ffprobe format=duration (P01's call)",
                               "clips": len(man), "probe_errors": int((~ok).sum()),
                               "duration_s": {s: stats(man.loc[ok & (man["split"] == s), "duration_s"]) for s in mosei.SPLITS},
                               "artifacts": {"clip_manifest.csv": {"path": f"results/{PROMPT.lower()}_{SLUG}/clip_manifest.csv",
                                                                   "sha256": sha256_file(out_dir / "clip_manifest.csv")}}}
        # descriptive, training rows only: steps per second of clip, and how many sequences hit the 500-step cap
        p = data["train"]
        dur = man.set_index("id")["duration_s"].reindex([str(i) for i in p["id"]]).to_numpy()
        rates = {}
        for m, lk, key in (("audio", "audio_lengths", "audio"), ("visual", "vision_lengths", "vision")):
            ln = np.asarray(p[lk], dtype=np.float64)
            cap = p[key].shape[1]
            under = (ln < cap) & np.isfinite(dur) & (dur > 0)
            rates[m] = {"steps_per_second_median_uncapped": float(np.median(ln[under] / dur[under])),
                        "rows_at_cap": int((ln >= cap).sum()), "cap": int(cap)}
        res["frame_rates_train"] = rates
        write_json(out_dir / "clip_durations.json", res)
        log.info("durations: %s; probe errors %d; training frame rates %s", res["duration_s"], res["probe_errors"], rates)
    return 0


if __name__ == "__main__":
    sys.exit(main())
