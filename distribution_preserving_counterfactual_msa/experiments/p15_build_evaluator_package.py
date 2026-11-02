"""P15: build the private zip for the Mandarin-fluent evaluator (interventions/INSPECTION_PROTOCOL.md, Amendment 2).
Claude never rates a pair.

    .venv/Scripts/python -m experiments.p15_build_evaluator_package

All 300 pairs of results/p15_manual_inspection/inspection_pairs.csv on the original criteria, with both transcripts.
The zip holds licensed dataset content: it is written under data/processed/ (git-ignored), sent privately to one
evaluator only (decision by @lucenity0 on #16), and deleted by the evaluator after rating.

Zip layout (one top-level folder):
    P15_evaluator/inspection.html        the rating page (each rater name has its own answers; exports one CSV)
    P15_evaluator/clips/<sample>.mp4     the 430 distinct clips of the sample, each stored once
    P15_evaluator/inspection_sheet.csv   the same pairs as a spreadsheet (fallback)
    P15_evaluator/README.txt
Committed: results/p15_manual_inspection/evaluator_package.json (zip checksum, counts and sample ids, no content).
"""
from __future__ import annotations

import argparse
import hashlib
import io
import sys
import zipfile

import pandas as pd

from common import ch_sims
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from experiments import p15_viewer as viewer
from experiments.p15_prepare_inspection import GUIDE as AMENDMENT1_GUIDE
from experiments.p15_prepare_inspection import QUESTIONS as AMENDMENT1_QUESTIONS

PROMPT, SLUG = "P15", "manual_inspection"
PACKET = "amendment2-evaluator"
OUT_ZIP = PROJECT_ROOT / "data" / "processed" / "p15_evaluator" / "P15_evaluator_package.zip"
ROOT = "P15_evaluator"
ORDER = ("text", "audio", "visual")
# Wording fixed in Amendment 2. Visual is identical to the page Saanvi used, so the two visual ratings are comparable.
QUESTIONS = {
    "text": [
        "C1 — The candidate's WORDS express a clearly different sentiment from the original's (e.g. negative → positive)",
        "C2 — Apart from the sentiment, the content is comparable: a similar kind of utterance, topic or situation",
        "C3 — The speaker, recording conditions or scene are similar",
        "C4 — The candidate's words would not be obviously incoherent with the ORIGINAL clip's voice and scene (e.g. words that could not belong to that scene)"],
    "audio": [
        "C1 — The candidate's TONE OF VOICE expresses a clearly different sentiment from the original's",
        "C2 — Apart from the sentiment, a similar kind of speech (not, say, speech against shouting or singing)",
        "C3 — Same or similar speaker, similar audio quality or background",
        "C4 — The candidate's voice would not be obviously incoherent with the ORIGINAL clip's words and on-screen speaker (e.g. a voice of a different gender). Lip sync is not judged."],
    "visual": AMENDMENT1_QUESTIONS["visual"],
}
GUIDE = {
    "text": "READ the two TRANSCRIPTS and compare the WORDS. Play the clips for context (speaker, voice, scene).",
    "audio": "LISTEN to both clips and compare the two VOICES. For C4, watch and listen to the ORIGINAL clip.",
    "visual": AMENDMENT1_GUIDE["visual"],
}
NOTE = ("Blinded on purpose: no labels or scores. Ratings are saved in this browser under your name. "
        "Private copy: do not share it, and delete it after sending back your ratings.")


def clip_name(sample_id: str) -> str:
    return "clips/" + sample_id.replace(ch_sims.ID_SEPARATOR, "_") + ".mp4"


def build_records(pairs: pd.DataFrame, transcripts: pd.Series) -> list[dict]:
    pairs = pd.concat([pairs[pairs["modality"] == m] for m in ORDER], ignore_index=True)
    return [{"pair_id": p["pair_id"], "modality": p["modality"], "original_id": p["original_id"],
             "candidate_id": p["candidate_id"], "original_clip": clip_name(p["original_id"]),
             "candidate_clip": clip_name(p["candidate_id"]), "original_transcript": transcripts[p["original_id"]],
             "candidate_transcript": transcripts[p["candidate_id"]]} for _, p in pairs.iterrows()]


README = """P15 inspection: CH-SIMS counterfactual pairs. PRIVATE COPY FOR ONE EVALUATOR.
Do not share this folder or the zip. Delete both after you have sent back your ratings.

Thank you for helping. You will compare 300 pairs of short clips from Chinese films and TV series.

1. Unzip everything, keeping the folder structure. Open P15_evaluator/inspection.html in Chrome or Edge.
2. Type your name at the top and press Start. Your progress is saved in this browser under your name. To continue
   later, open the page again, type the same name and press Start.
3. Pairs T001-T100 (text), A001-A100 (audio), V001-V100 (visual). Each pair shows an ORIGINAL clip and a CANDIDATE
   clip, with both transcripts. Judge ONLY the target modality named at the top of the pair:
     TEXT    compare the words (the transcripts)
     AUDIO   compare the voices
     VISUAL  compare the faces (you may mute the sound)
   For each pair, answer C1-C4 with yes / partly / no. "partly" = only partly met, or you are unsure.
4. Please work on your own and do not discuss the pairs with anyone else who rates them.
5. When all 300 are rated, click "Export ratings (CSV)". Send the downloaded file
   inspection_ratings_<your name>.csv back to the team.
6. Then delete the P15_evaluator folder and the zip.

What the questions mean (for the target modality):
 C1 The candidate expresses a clearly different sentiment from the original (e.g. negative -> positive), as conveyed
    by that modality alone: the words (text), the tone of voice (audio), the facial expression (visual).
 C2 Apart from the sentiment, the content is comparable. Text: a similar kind of utterance, topic or situation.
    Audio: a similar kind of speech (not, say, speech against shouting or singing). Visual: a comparable face shot.
 C3 The speaker, recording conditions or scene are similar: same or similar speaker, similar audio quality or
    background, similar framing, lighting and face size.
 C4 Putting the candidate's target modality together with the ORIGINAL clip's other two modalities would not be
    obviously incoherent: e.g. words that could not belong to that scene, a voice of a different gender than the
    speaker on screen, a face that cannot be the person speaking. For audio, lip sync is not judged (a different
    utterance never matches the lips).

You do not see labels or scores on purpose. If the page does not work, fill inspection_sheet.csv (Excel) instead.
"""


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description="P15: build the evaluator package (Amendment 2)"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "evaluator_package", config) as run:
        out = output_dir("results", PROMPT, SLUG)
        pairs = pd.read_csv(out / "inspection_pairs.csv", dtype=str)
        transcripts = ch_sims.load_label_csv("data/raw/CH-SIMS/label.csv").set_index("id")["text"]
        records = build_records(pairs, transcripts)
        raw_dir = config["datasets"]["ch_sims"]["raw_dir"]
        samples = sorted({r[k] for r in records for k in ("original_id", "candidate_id")})
        sheet = pd.DataFrame(records)
        for c in viewer.CRIT + ["notes"]:
            sheet[c] = ""
        OUT_ZIP.parent.mkdir(parents=True, exist_ok=True)
        tmp = OUT_ZIP.with_suffix(".zip.part")
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr(f"{ROOT}/inspection.html", viewer.render_html(
                records, packet=PACKET, questions=QUESTIONS, guide=GUIDE, note=NOTE, show_transcripts=True))
            z.writestr(f"{ROOT}/README.txt", README.replace("\n", "\r\n"))
            buf = io.StringIO()
            sheet.to_csv(buf, index=False)
            z.writestr(f"{ROOT}/inspection_sheet.csv", "﻿" + buf.getvalue())
            for sid in samples:  # mp4 is already compressed: store
                video, clip = sid.split(ch_sims.ID_SEPARATOR)
                z.write(ch_sims.raw_clip_path(raw_dir, video, clip), f"{ROOT}/{clip_name(sid)}", compress_type=zipfile.ZIP_STORED)
        with zipfile.ZipFile(tmp) as z:
            assert z.testzip() is None
            names = set(z.namelist())
        assert all(f"{ROOT}/{r[k]}" in names for r in records for k in ("original_clip", "candidate_clip"))
        tmp.replace(OUT_ZIP)
        h = hashlib.sha256()
        with open(OUT_ZIP, "rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                h.update(block)
        info = {"run_id": run.run_id, "protocol": "interventions/INSPECTION_PROTOCOL.md (Amendment 2)", "packet": PACKET,
                "zip": OUT_ZIP.relative_to(PROJECT_ROOT).as_posix(), "zip_sha256": h.hexdigest(),
                "zip_bytes": OUT_ZIP.stat().st_size, "pairs": {m: int((pairs["modality"] == m).sum()) for m in ORDER},
                "distinct_clips": len(samples), "samples": samples}
        write_json(out / "evaluator_package.json", info)
        run.logger.info("evaluator package: %d pairs, %d clips, %.2f GB, sha256 %s", len(records), len(samples),
                        info["zip_bytes"] / 1e9, info["zip_sha256"][:16])
    return 0


if __name__ == "__main__":
    sys.exit(main())
