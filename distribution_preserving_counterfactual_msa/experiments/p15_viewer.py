"""P15: the self-contained rating page shared by the inspection packets (interventions/INSPECTION_PROTOCOL.md).

Each rater must enter a name and press Start before rating. Every name has its own, initially empty, set of answers in
the browser (Amendment 2: answers never carry over to another rater), and every pair records when it was first and
last rated. The export is one CSV per rater.
"""
from __future__ import annotations

import json

CRIT = ["c1_target_changes", "c2_unrelated_minimal", "c3_nuisance_minimal", "c4_no_crossmodal_inconsistency"]
EXPORT_COLUMNS = ["pair_id", "modality", "original_id", "candidate_id", *CRIT, "notes", "inspector",
                  "first_rated_at", "last_rated_at", "packet"]


def render_html(records: list[dict], *, packet: str, questions: dict[str, list[str]], guide: dict[str, str],
                note: str, show_transcripts: bool, extra_rows: dict[str, tuple[str, str]] | None = None,
                mute: tuple[str, ...] = ("visual",)) -> str:
    """records: pair_id, modality, original_id, candidate_id, original_clip, candidate_clip
    (+ original_transcript, candidate_transcript when show_transcripts)."""
    cfg = {"packet": packet, "questions": questions, "guide": guide, "transcripts": show_transcripts,
           "extra": extra_rows or {}, "mute": list(mute), "cols": CRIT, "export": EXPORT_COLUMNS}
    data = json.dumps(records, ensure_ascii=False)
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
 .na { color:var(--ink2); font-style:italic; }
 .role { font-size:12px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); margin:0 0 6px; }
 .guide { background:#eef4fc; border-radius:6px; padding:8px 12px; margin:0 0 14px; color:var(--ink2); }
 .gate { background:#fff7e6; border:1px solid #f0d9a8; border-radius:6px; padding:10px 12px; margin:0 0 14px; }
 table { border-collapse:collapse; width:100%; margin-top:16px; }
 td { padding:8px 6px; border-top:1px solid var(--line); vertical-align:top; }
 td.q { width:62%; } label { margin-right:14px; cursor:pointer; white-space:nowrap; }
 textarea { width:100%; min-height:44px; font:inherit; }
 button { font:inherit; padding:7px 14px; border-radius:6px; border:1px solid var(--line); background:#fff; cursor:pointer; }
 button.primary { background:var(--accent); color:#fff; border-color:var(--accent); }
 button:disabled, input:disabled { opacity:.45; cursor:not-allowed; }
 .muted { color:var(--muted); } .done { color:#0ca30c; font-weight:600; }
 input[type=text] { font:inherit; padding:6px 8px; border:1px solid var(--line); border-radius:6px; }
 select { font:inherit; padding:6px; }
</style></head><body>
<header>
 <strong>P15 inspection</strong>
 <input id="who" type="text" placeholder="Your name" aria-label="Your name">
 <button id="start">Start</button>
 <span id="as" class="muted"></span>
 <select id="jump" aria-label="Go to pair"></select>
 <button id="prev">◀ Previous</button><button id="next">Next ▶</button>
 <span id="progress" class="muted"></span>
 <button id="export" class="primary">Export ratings (CSV)</button>
</header>
<main><div id="pair" class="pair"></div>
<p class="muted">""" + note + """</p></main>
<script>
const PAIRS = """ + data + """;
const CFG = """ + json.dumps(cfg, ensure_ascii=False) + """;
const NS = "p15::" + CFG.packet + "::";
let rater = null, store = {}, i = 0;
const save = () => { if (!rater) return; try { localStorage.setItem(NS + rater, JSON.stringify(store)); } catch (e) {} };
const h = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
const complete = p => { const r = store[p.pair_id]; return r && CFG.cols.every(k => r[k]); };
function start() {
  const name = document.getElementById("who").value.trim();
  if (!name) { alert("Please type your name first."); return; }
  rater = name; store = {};
  try { store = JSON.parse(localStorage.getItem(NS + rater) || "{}"); } catch (e) { store = {}; }
  document.getElementById("as").textContent = "Rating as: " + rater;
  render();
}
function render() {
  const p = PAIRS[i]; const r = store[p.pair_id] || {}; const off = rater ? "" : " disabled";
  const mute = CFG.mute.includes(p.modality) ? " muted" : "";
  const tx = t => CFG.transcripts ? `<p class="tx">${h(t)}</p>` : "";
  const extra = CFG.extra[p.modality];
  document.getElementById("pair").innerHTML =
   (rater ? "" : `<p class="gate">Type your name at the top and press <strong>Start</strong>. Each name has its own ratings;
     to continue later, type the same name again.</p>`) +
   `<p class="role">Pair ${p.pair_id} · target modality: <strong>${p.modality.toUpperCase()}</strong> ${complete(p) ? '<span class="done">✓ rated</span>' : ''}</p>
   <p class="guide">${CFG.guide[p.modality]}</p>
   <div class="clips">
    <div><p class="role">Original</p><video controls preload="metadata" src="${p.original_clip}"${mute}></video>${tx(p.original_transcript)}</div>
    <div><p class="role">Candidate</p><video controls preload="metadata" src="${p.candidate_clip}"${mute}></video>${tx(p.candidate_transcript)}</div>
   </div>
   <table>${CFG.cols.map((k, n) => `<tr><td class="q">${CFG.questions[p.modality][n]}</td><td>${["yes","partly","no"].map(v =>
     `<label><input type="radio" name="${k}" value="${v}" ${r[k] === v ? "checked" : ""}${off}> ${v}</label>`).join("")}</td></tr>`).join("")}
   ${extra ? `<tr><td class="q">${extra[0]}</td><td class="na">${extra[1]}</td></tr>` : ""}
   <tr><td class="q">Notes (optional)</td><td><textarea id="notes"${off}>${h(r.notes)}</textarea></td></tr></table>`;
  document.querySelectorAll("#pair input[type=radio]").forEach(el => el.addEventListener("change", () => {
    const now = new Date().toISOString(); const rec = {...(store[p.pair_id] || {}), [el.name]: el.value};
    rec.first_rated_at = rec.first_rated_at || now; rec.last_rated_at = now;
    store[p.pair_id] = rec; save(); progress(); }));
  document.getElementById("notes").addEventListener("input", e => {
    store[p.pair_id] = {...(store[p.pair_id] || {}), notes: e.target.value}; save(); });
  document.getElementById("jump").value = i; progress();
}
function progress() { const n = rater ? PAIRS.filter(complete).length : 0;
  document.getElementById("progress").textContent = `${n} / ${PAIRS.length} rated`;
  document.getElementById("export").disabled = !rater; }
const jump = document.getElementById("jump");
PAIRS.forEach((p, k) => { const o = document.createElement("option"); o.value = k; o.textContent = p.pair_id; jump.appendChild(o); });
jump.addEventListener("change", () => { i = +jump.value; render(); });
document.getElementById("prev").onclick = () => { i = Math.max(0, i - 1); render(); };
document.getElementById("next").onclick = () => { i = Math.min(PAIRS.length - 1, i + 1); render(); };
document.getElementById("start").onclick = start;
document.getElementById("who").addEventListener("keydown", e => { if (e.key === "Enter") start(); });
document.getElementById("export").onclick = () => {
  if (!rater) return;
  const esc = v => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const lines = [CFG.export.join(",")].concat(PAIRS.map(p => { const r = store[p.pair_id] || {};
    const row = {...p, ...r, inspector: rater, packet: CFG.packet};
    return CFG.export.map(c => esc(row[c])).join(","); }));
  const blob = new Blob(["\\ufeff" + lines.join("\\n") + "\\n"], {type: "text/csv"});
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob);
  a.download = "inspection_ratings_" + rater.replace(/[^A-Za-z0-9_-]+/g, "_") + ".csv"; a.click();
};
document.getElementById("as").textContent = "Not started";
render();
</script></body></html>
"""
