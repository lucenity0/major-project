"""P15: prepare the manual inspection exactly as in interventions/INSPECTION_PROTOCOL.md. Claude never rates a pair.

    .venv/Scripts/python -m experiments.p15_prepare_inspection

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
from common import features as F
from common.config import add_config_args, config_from_args
from common.experiment import Run
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed

PROMPT, SLUG = "P15", "manual_inspection"
PACKET = PROJECT_ROOT / "data" / "processed" / "p15_inspection"
N_PER_MODALITY = 100
GUIDE = {
    "text": "Compare the two TRANSCRIPTS (play the clips only for context).",
    "audio": "LISTEN to both clips and compare the two VOICES (ignore the picture).",
    "visual": "WATCH both clips (you may mute them) and compare the two FACES.",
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

        csv = ch_sims.load_label_csv("data/raw/CH-SIMS/label.csv").set_index("id")
        raw_dir = config["datasets"]["ch_sims"]["raw_dir"]
        records = []
        for _, p in pairs.iterrows():
            rec = {"pair_id": p["pair_id"], "modality": p["modality"], "original_id": p["original_id"], "candidate_id": p["candidate_id"]}
            for role, sid in (("original", p["original_id"]), ("candidate", p["candidate_id"])):
                video, clip = sid.split(ch_sims.ID_SEPARATOR)
                rel = f"clips/{p['modality']}/{p['pair_id']}_{role}.mp4"
                link(ch_sims.raw_clip_path(raw_dir, video, clip), PACKET / rel)
                rec[f"{role}_clip"] = rel
                rec[f"{role}_transcript"] = csv.at[sid, "text"]
            records.append(rec)
        sheet = pd.DataFrame(records)
        for c in ("c1_target_changes", "c2_unrelated_minimal", "c3_nuisance_minimal", "c4_no_crossmodal_inconsistency", "notes"):
            sheet[c] = ""
        sheet.to_csv(PACKET / "inspection_sheet.csv", index=False, encoding="utf-8-sig")
        (PACKET / "inspection.html").write_text(render_html(records), encoding="utf-8")
        (PACKET / "README.txt").write_text(README, encoding="utf-8")
        run.logger.info("prepared %d pairs (%s) in %s", len(pairs), pairs["modality"].value_counts().to_dict(),
                        PACKET.relative_to(PROJECT_ROOT).as_posix())
    return 0


README = """P15 manual inspection (CH-SIMS counterfactual pairs). Licensed dataset content: do not share or upload.

1. Open inspection.html in Chrome or Edge (double-click it).
2. Type your name at the top.
3. For each of the 300 pairs (100 text, 100 audio, 100 visual), play the ORIGINAL and the CANDIDATE clip and rate
   C1-C4 as yes / partly / no. The page tells you what to compare for each modality. Ratings are saved in the browser
   as you go, so you can stop and continue later on this laptop.
4. When all 300 are rated, click "Export ratings (CSV)". Save the file as
   inspection_ratings.csv in this folder.
5. Tell Claude: "P15 inspection done". Claude computes the outcome from your ratings.

The criteria (from interventions/INSPECTION_PROTOCOL.md):
 C1 Target sentiment changes: the candidate's words / voice tone / facial expression (depending on the modality)
    express a clearly different sentiment from the original's.
 C2 Unrelated content minimally changed: apart from sentiment, the content is comparable.
 C3 Nuisance/context minimized: similar speaker, recording conditions, scene/framing.
 C4 No cross-modal inconsistency: the candidate's modality would not be obviously incoherent with the ORIGINAL's
    other two modalities (e.g. a voice of a different gender than the person on screen).
 "partly" = only partly met, or unsure.

You do not see labels or scores on purpose (blinded). Judge only what you see, hear and read.
If the page does not work, fill inspection_sheet.csv (Excel) with yes / partly / no instead.
"""


def render_html(records: list[dict]) -> str:
    data = json.dumps(records, ensure_ascii=False)
    guide = json.dumps(GUIDE)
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
 .tx { font-size:18px; margin:8px 0 0; line-height:1.5; }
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
<p class="muted">Blinded on purpose: no labels or scores. Ratings are saved in this browser automatically.
Criteria: <code>interventions/INSPECTION_PROTOCOL.md</code>.</p></main>
<script>
const PAIRS = """ + data + """;
const GUIDE = """ + guide + """;
const Q = [
 ["c1_target_changes", "C1 — The target modality's sentiment clearly changes between original and candidate"],
 ["c2_unrelated_minimal", "C2 — Apart from sentiment, the content is comparable (minimal unrelated change)"],
 ["c3_nuisance_minimal", "C3 — Speaker / recording conditions / scene are similar (nuisance minimized)"],
 ["c4_no_crossmodal_inconsistency", "C4 — The candidate's modality would fit the ORIGINAL's other two modalities (no obvious inconsistency)"]];
const KEY = "p15-ratings-v1";
let store = {}; try { store = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) {}
let i = 0;
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(store)); } catch (e) {} };
const complete = p => { const r = store[p.pair_id]; return r && Q.every(([k]) => r[k]); };
function render() {
  const p = PAIRS[i]; const r = store[p.pair_id] || {};
  const box = document.getElementById("pair");
  const mute = p.modality === "visual" ? " muted" : "";
  box.innerHTML = `<p class="role">Pair ${p.pair_id} · target modality: <strong>${p.modality.toUpperCase()}</strong> ${complete(p) ? '<span class="done">✓ rated</span>' : ''}</p>
   <p class="guide">${GUIDE[p.modality]}</p>
   <div class="clips">
    <div><p class="role">Original</p><video controls preload="metadata" src="${p.original_clip}"${mute}></video><p class="tx">${p.original_transcript}</p></div>
    <div><p class="role">Candidate</p><video controls preload="metadata" src="${p.candidate_clip}"${mute}></video><p class="tx">${p.candidate_transcript}</p></div>
   </div>
   <table>${Q.map(([k, q]) => `<tr><td class="q">${q}</td><td>${["yes","partly","no"].map(v =>
     `<label><input type="radio" name="${k}" value="${v}" ${r[k] === v ? "checked" : ""}> ${v}</label>`).join("")}</td></tr>`).join("")}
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
