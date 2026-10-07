"""P15: prepare the manual inspection exactly as in interventions/INSPECTION_PROTOCOL.md (with Amendment 1).
Claude never rates a pair.

    .venv/Scripts/python -m experiments.p15_prepare_inspection

The sample of 100 pairs per modality is drawn as pre-registered (the text pairs too, so the committed sample is
unchanged). Amendment 1 (supervisor decision): only the visual and audio pairs are rated, the audio pairs only on
non-semantic aspects, and the viewer shows no transcripts.

Committed:  results/p15_manual_inspection/inspection_pairs.csv (pair ids and sample ids only).
Git-ignored packet for the human inspector (dataset content, not redistributed):
    data/processed/p15_inspection/
        inspection.html          open in Chrome/Edge: plays original | candidate side by side, records C1-C4,
                                 saves progress in the browser, exports the ratings as a CSV
        clips/<modality>/NNN_original.mp4, NNN_candidate.mp4   (hard links to the raw clips: no extra disk space)
        inspection_sheet.csv     the same pairs as a spreadsheet (alternative to the page)
        README.txt
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys

import numpy as np
import pandas as pd

from common import ch_sims
from common.config import add_config_args, config_from_args
from common.experiment import Run
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed

PROMPT, SLUG = "P15", "manual_inspection"
PACKET = PROJECT_ROOT / "data" / "processed" / "p15_inspection"
N_PER_MODALITY = 100
INSPECTED = ("visual", "audio")  # Amendment 1: text is not inspected manually
NOT_ASSESSED = "not assessed — requires a fluent Mandarin evaluator"
GUIDE = {
    "audio": "LISTEN to both clips and compare the two VOICES: emotion, speaking style, voice and recording. "
             "Do not try to understand the words. For C4, look at the person on screen in the ORIGINAL clip.",
    "visual": "WATCH both clips (you may mute them) and compare the two FACES. "
              "For C4, ask whether the candidate face could be the person speaking in the ORIGINAL clip.",
}
# Criterion wording per modality, from interventions/INSPECTION_PROTOCOL.md (visual: C1-C4; audio: Amendment 1).
QUESTIONS = {
    "visual": [
        "C1 — The facial expression shows a clearly different sentiment in the candidate than in the original (e.g. negative → positive)",
        "C2 — Apart from the expression, it is a comparable kind of face shot",
        "C3 — Same or similar person, with similar framing, lighting and face size",
        "C4 — The candidate face could be the person speaking in the ORIGINAL clip (no obvious inconsistency)"],
    "audio": [
        "C1 — The emotional tone / arousal of the voice is clearly different (e.g. calm vs angry, cheerful vs sad, flat vs excited)",
        "C2 — Apart from the emotion, a comparable kind of speech: similar pace, rhythm and intonation style (not speech vs shouting, singing or whispering)",
        "C3 — Similar speaker voice (gender, approximate age, timbre) and similar recording conditions / background noise",
        "C4 — The candidate voice could belong to the person on screen in the ORIGINAL clip (gender, age, fits the face). Ignore lip sync."],
}


def sample_pairs(cand: pd.DataFrame) -> pd.DataFrame:
    parts = []
    for m in ("text", "audio", "visual"):
        pool = cand[(cand["modality"] == m) & cand["split"].isin(["train", "valid"]) & cand["candidate_id"].notna()]
        pool = pool.sort_values("id").reset_index(drop=True)
        pick = np.random.default_rng(derive_seed(0, "P15", m)).choice(len(pool), size=N_PER_MODALITY, replace=False)
        chosen = pool.iloc[np.sort(pick)].reset_index(drop=True)
        order = np.random.default_rng(derive_seed(0, "P15-order", m)).permutation(N_PER_MODALITY)
        chosen = chosen.iloc[order].reset_index(drop=True)
        chosen.insert(0, "pair_id", [f"{m[0].upper()}{k + 1:03d}" for k in range(N_PER_MODALITY)])
        parts.append(chosen[["pair_id", "modality", "id", "split", "candidate_id"]].rename(columns={"id": "original_id", "split": "original_split"}))
    return pd.concat(parts, ignore_index=True)


def link(src, dst) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        dst.unlink()
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description="P15: prepare the manual inspection packet"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "prepare", config) as run:
        cand = pd.read_csv(PROJECT_ROOT / "results/p14_candidate_replacements/candidates.csv", dtype=str)
        pairs = sample_pairs(cand)
        assert not pairs["original_split"].eq("test").any()
        out = output_dir("results", PROMPT, SLUG)
        pairs.to_csv(out / "inspection_pairs.csv", index=False, lineterminator="\n")

        raw_dir = config["datasets"]["ch_sims"]["raw_dir"]
        if (PACKET / "clips").exists():  # links from an earlier packet (e.g. the uninspected text pairs)
            shutil.rmtree(PACKET / "clips")
        rated = pd.concat([pairs[pairs["modality"] == m] for m in INSPECTED], ignore_index=True)
        records = []
        for _, p in rated.iterrows():
            rec = {"pair_id": p["pair_id"], "modality": p["modality"], "original_id": p["original_id"], "candidate_id": p["candidate_id"]}
            for role, sid in (("original", p["original_id"]), ("candidate", p["candidate_id"])):
                video, clip = sid.split(ch_sims.ID_SEPARATOR)
                rel = f"clips/{p['modality']}/{p['pair_id']}_{role}.mp4"
                link(ch_sims.raw_clip_path(raw_dir, video, clip), PACKET / rel)
                rec[f"{role}_clip"] = rel
            records.append(rec)
        sheet = pd.DataFrame(records)
        for c in ("c1_target_changes", "c2_unrelated_minimal", "c3_nuisance_minimal", "c4_no_crossmodal_inconsistency", "notes"):
            sheet[c] = ""
        sheet["semantic_content"] = [NOT_ASSESSED if m == "audio" else "" for m in sheet["modality"]]
        sheet.to_csv(PACKET / "inspection_sheet.csv", index=False, encoding="utf-8-sig")
        (PACKET / "inspection.html").write_text(render_html(records), encoding="utf-8")
        (PACKET / "README.txt").write_text(README, encoding="utf-8")
        run.logger.info("prepared %d pairs for rating (%s; text not inspected, Amendment 1) in %s", len(records),
                        rated["modality"].value_counts().to_dict(), PACKET.relative_to(PROJECT_ROOT).as_posix())
    return 0


README = """P15 manual inspection (CH-SIMS counterfactual pairs). Licensed dataset content: do not share or upload.
Protocol: interventions/INSPECTION_PROTOCOL.md, with Amendment 1 (supervisor decision): 100 VISUAL pairs and
100 AUDIO pairs are rated; the text pairs are not inspected. The rater is not a Mandarin speaker.

1. Open inspection.html in Chrome or Edge (double-click it).
2. Type your name at the top.
3. For each of the 200 pairs (V001-V100, then A001-A100), play the ORIGINAL and the CANDIDATE clip and rate
   C1-C4 as yes / partly / no. The page shows the exact wording for each modality. Ratings are saved in the
   browser as you go, so you can stop and continue later on this laptop.
4. When all 200 are rated, click "Export ratings (CSV)". Save the file as
   inspection_ratings.csv in this folder.
5. Tell Claude: "P15 inspection done". Claude computes the outcome from your ratings.

VISUAL (compare the two FACES; the sound can be muted)
 C1 The facial expression shows a clearly different sentiment (e.g. negative -> positive).
 C2 Apart from the expression, it is a comparable kind of face shot.
 C3 Same or similar person, similar framing, lighting and face size.
 C4 The candidate face could be the person speaking in the ORIGINAL clip.

AUDIO (compare the two VOICES; do not try to understand the words)
 C1 The emotional tone / arousal of the voice is clearly different (calm vs angry, cheerful vs sad, flat vs excited).
 C2 Apart from the emotion, a comparable kind of speech: similar pace, rhythm, intonation style
    (not speech vs shouting, singing or whispering).
 C3 Similar speaker voice (gender, approximate age, timbre) and similar recording conditions / background noise.
 C4 The candidate voice could belong to the person on screen in the ORIGINAL clip. Ignore lip sync.
 Not assessed: what is said (semantic speech content) - requires a fluent Mandarin evaluator.

"partly" = only partly met, or unsure.
No transcripts, labels or scores are shown on purpose. Do not use translation tools.
If the page does not work, fill inspection_sheet.csv (Excel) with yes / partly / no instead.
"""


def render_html(records: list[dict]) -> str:
    data = json.dumps(records, ensure_ascii=False)
    guide = json.dumps(GUIDE)
    questions = json.dumps(QUESTIONS, ensure_ascii=False)
    not_assessed = json.dumps(NOT_ASSESSED, ensure_ascii=False)
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>P15 inspection</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
 :root { --ink:#0b0b0b; --ink2:#52514e; --muted:#898781; --line:#e1e0d9; --bg:#fcfcfb; --accent:#2a78d6; }
 body { font-family: system-ui, -apple-system, "Segoe UI", sans-serif; margin:0; background:#f9f9f7; color:var(--ink); }
 header { position:sticky; top:0; background:var(--bg); border-bottom:1px solid var(--line); padding:12px 20px; display:flex; flex-wrap:wrap; gap:12px; align-items:center; z-index:1; }
 main { max-width:1200px; margin:0 auto; padding:16px 20px 60px; }
 .pair { background:var(--bg); border:1px solid var(--line); border-radius:10px; padding:16px; }
 .clips { display:grid; grid-template-columns:1fr 1fr; gap:16px; }
 @media (max-width:800px) { .clips { grid-template-columns:1fr; } }
 video { width:100%; background:#000; border-radius:6px; max-height:360px; }
 .na { color:var(--ink2); font-style:italic; }
 .role { font-size:12px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); margin:0 0 6px; }
 .guide { background:#eef4fc; border-radius:6px; padding:8px 12px; margin:0 0 14px; color:var(--ink2); }
 table { border-collapse:collapse; width:100%; margin-top:16px; }
 td { padding:8px 6px; border-top:1px solid var(--line); vertical-align:top; }
 td.q { width:62%; } label { margin-right:14px; cursor:pointer; white-space:nowrap; }
 textarea { width:100%; min-height:44px; font:inherit; }
 button { font:inherit; padding:7px 14px; border-radius:6px; border:1px solid var(--line); background:#fff; cursor:pointer; }
 button.primary { background:var(--accent); color:#fff; border-color:var(--accent); }
 .muted { color:var(--muted); } .done { color:#0ca30c; font-weight:600; }
 input[type=text] { font:inherit; padding:6px 8px; border:1px solid var(--line); border-radius:6px; }
 select { font:inherit; padding:6px; }
</style></head><body>
<header>
 <strong>P15 inspection</strong>
 <input id="who" type="text" placeholder="Inspector name" aria-label="Inspector name">
 <select id="jump" aria-label="Go to pair"></select>
 <button id="prev">◀ Previous</button><button id="next">Next ▶</button>
 <span id="progress" class="muted"></span>
 <button id="export" class="primary">Export ratings (CSV)</button>
</header>
<main><div id="pair" class="pair"></div>
<p class="muted">Blinded on purpose: no transcripts, labels or scores. Do not use translation tools. Ratings are saved
in this browser automatically. Criteria: <code>interventions/INSPECTION_PROTOCOL.md</code> (Amendment 1).</p></main>
<script>
const PAIRS = """ + data + """;
const GUIDE = """ + guide + """;
const QUESTIONS = """ + questions + """;
const NOT_ASSESSED = """ + not_assessed + """;
const COLS = ["c1_target_changes", "c2_unrelated_minimal", "c3_nuisance_minimal", "c4_no_crossmodal_inconsistency"];
const KEY = "p15-ratings-amendment1";
let store = {}; try { store = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) {}
let i = 0;
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(store)); } catch (e) {} };
const complete = p => { const r = store[p.pair_id]; return r && COLS.every(k => r[k]); };
function render() {
  const p = PAIRS[i]; const r = store[p.pair_id] || {};
  const box = document.getElementById("pair");
  const mute = p.modality === "visual" ? " muted" : "";
  box.innerHTML = `<p class="role">Pair ${p.pair_id} · target modality: <strong>${p.modality.toUpperCase()}</strong> ${complete(p) ? '<span class="done">✓ rated</span>' : ''}</p>
   <p class="guide">${GUIDE[p.modality]}</p>
   <div class="clips">
    <div><p class="role">Original</p><video controls preload="metadata" src="${p.original_clip}"${mute}></video></div>
    <div><p class="role">Candidate</p><video controls preload="metadata" src="${p.candidate_clip}"${mute}></video></div>
   </div>
   <table>${COLS.map((k, n) => `<tr><td class="q">${QUESTIONS[p.modality][n]}</td><td>${["yes","partly","no"].map(v =>
     `<label><input type="radio" name="${k}" value="${v}" ${r[k] === v ? "checked" : ""}> ${v}</label>`).join("")}</td></tr>`).join("")}
   ${p.modality === "audio" ? `<tr><td class="q">Semantic speech content (what is said)</td><td class="na">${NOT_ASSESSED}</td></tr>` : ""}
   <tr><td class="q">Notes (optional)</td><td><textarea id="notes">${r.notes || ""}</textarea></td></tr></table>`;
  box.querySelectorAll("input[type=radio]").forEach(el => el.addEventListener("change", () => {
    store[p.pair_id] = {...(store[p.pair_id] || {}), [el.name]: el.value}; save(); progress(); }));
  document.getElementById("notes").addEventListener("input", e => { store[p.pair_id] = {...(store[p.pair_id] || {}), notes: e.target.value}; save(); });
  document.getElementById("jump").value = i; progress();
}
function progress() { const n = PAIRS.filter(complete).length;
  document.getElementById("progress").textContent = `${n} / ${PAIRS.length} rated`; }
const jump = document.getElementById("jump");
PAIRS.forEach((p, k) => { const o = document.createElement("option"); o.value = k; o.textContent = p.pair_id; jump.appendChild(o); });
jump.addEventListener("change", () => { i = +jump.value; render(); });
document.getElementById("prev").onclick = () => { i = Math.max(0, i - 1); render(); };
document.getElementById("next").onclick = () => { i = Math.min(PAIRS.length - 1, i + 1); render(); };
const who = document.getElementById("who"); who.value = store.__inspector || "";
who.addEventListener("input", () => { store.__inspector = who.value; save(); });
document.getElementById("export").onclick = () => {
  const cols = ["pair_id","modality","original_id","candidate_id","c1_target_changes","c2_unrelated_minimal","c3_nuisance_minimal","c4_no_crossmodal_inconsistency","notes","inspector"];
  const esc = v => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const lines = [cols.join(",")].concat(PAIRS.map(p => { const r = store[p.pair_id] || {};
    return [p.pair_id, p.modality, p.original_id, p.candidate_id, r.c1_target_changes, r.c2_unrelated_minimal, r.c3_nuisance_minimal,
            r.c4_no_crossmodal_inconsistency, r.notes, store.__inspector].map(esc).join(","); }));
  const blob = new Blob(["\\ufeff" + lines.join("\\n") + "\\n"], {type: "text/csv"});
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "inspection_ratings.csv"; a.click();
};
render();
</script></body></html>
"""


if __name__ == "__main__":
    sys.exit(main())
