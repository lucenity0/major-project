#!/usr/bin/env python3
"""Build the supervisor's Word export: one .docx per executed prompt, grouped into per-RQ folders.

The supervisor reads the study from a folder copied to a pen drive, not from git (decision of
2026-10-27, Phase 2 Review 2). This script turns the experiment logs into Word files and copies each
prompt's figures next to them. Git stays the source of truth: the export is regenerated after every
prompt and is git-ignored, so never edit the Word files by hand.

Usage (from the repo root, any machine, standard library only):
    python3 scripts/export_supervisor.py            # writes paper/supervisor_export/
    python3 scripts/export_supervisor.py --out D:/  # e.g. straight onto the pen drive
    python3 scripts/export_supervisor.py --github   # also the GitHub discussion history (needs gh, logged in)
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import zipfile
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "distribution_preserving_counterfactual_msa"

# Folder per research question. P14 is the method itself (used by RQ1, RQ2 and RQ3), so it gets its own folder.
GROUPS = [
    ("00_Foundation_P00-P09", "Dataset, features and the frozen baseline that every research question uses.", range(0, 10)),
    ("01_RQ1_Distribution_Shift", "RQ1 / H1: do zero, mean and noise interventions create distribution artifacts, and does the proposed intervention create less?", [10, 11, 12, 13, 16]),
    ("02_Method_P14_Counterfactual_Candidates", "The proposed distribution-preserving replacement (used by RQ1, RQ2 and RQ3).", [14]),
    ("03_RQ2_Minimality_and_Leakage_all-RQ_version_only", "RQ2 / H2: excluded from the main paper by the supervisor (2026-10-27); kept for the all-RQ version.", [15, 17, 18]),
    ("04_RQ3_Attribution_Stability", "RQ3 / H3: counterfactual contribution, its stability, and learned weight against contribution.", [19, 20, 21, 22, 23]),
    ("05_RQ4_Behavioral_Validity", "RQ4 / H4: does the contribution estimate track controlled corruption sensitivity?", [24, 25]),
    ("06_Paper_P26-P30", "Integrated table, statistics, CMU-MOSEI validation, qualitative analysis and reproducibility audit.", range(26, 31)),
]
RQ_SUMMARY = {"01_RQ1_Distribution_Shift": "RQ1", "03_RQ2_Minimality_and_Leakage_all-RQ_version_only": "RQ2",
              "04_RQ3_Attribution_Stability": "RQ3", "05_RQ4_Behavioral_Validity": "RQ4"}

# ---------------------------------------------------------------------------------------------- docx writer

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
INLINE = re.compile(r"(\*\*.+?\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\)|(?<![\w*])\*[^*\s][^*]*?\*(?![\w*]))")


def runs(text: str, bold: bool = False, italic: bool = False, mono: bool = False) -> str:
    out = []
    for part in INLINE.split(text):
        if not part:
            continue
        b, i, m, t = bold, italic, mono, part
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            out.append(runs(part[2:-2], True, italic, mono))
            continue
        if part.startswith("`") and part.endswith("`") and len(part) > 2:
            m, t = True, part[1:-1]
        elif part.startswith("[") and "](" in part and part.endswith(")"):
            t = part[1:part.index("](")]
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            out.append(runs(part[1:-1], bold, True, mono))
            continue
        props = ("<w:b/>" if b else "") + ("<w:i/>" if i else "")
        if m:
            props += '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:eastAsia="Consolas"/><w:sz w:val="19"/>'
        rpr = f"<w:rPr>{props}</w:rPr>" if props else ""
        out.append(f'<w:r>{rpr}<w:t xml:space="preserve">{escape(t)}</w:t></w:r>')
    return "".join(out)


def para(text: str, style: str | None = None, indent: int = 0, hanging: int = 0, italic: bool = False,
         mono: bool = False, shade: bool = False) -> str:
    ppr = f'<w:pStyle w:val="{style}"/>' if style else ""
    if indent:
        ppr += f'<w:ind w:left="{indent}" w:hanging="{hanging}"/>'
    if shade:
        ppr += '<w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/><w:spacing w:after="0"/>'
    return f"<w:p><w:pPr>{ppr}</w:pPr>{runs(text, italic=italic, mono=mono)}</w:p>"


def table(rows: list[list[str]]) -> str:
    ncol = max(len(r) for r in rows)
    border = "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="999999"/>'
                     for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
    xml = [f'<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/><w:tblBorders>{border}</w:tblBorders>'
           '<w:tblCellMar><w:left w:w="80" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr>']
    for k, row in enumerate(rows):
        row = row + [""] * (ncol - len(row))
        cells = []
        for c in row:
            shd = '<w:shd w:val="clear" w:color="auto" w:fill="E7EEF6"/>' if k == 0 else ""
            cells.append(f"<w:tc><w:tcPr>{shd}</w:tcPr><w:p><w:pPr><w:spacing w:after=\"0\"/></w:pPr>"
                         f"{runs(c, bold=(k == 0))}</w:p></w:tc>")
        hdr = "<w:trPr><w:tblHeader/></w:trPr>" if k == 0 else ""
        xml.append(f"<w:tr>{hdr}{''.join(cells)}</w:tr>")
    xml.append("</w:tbl>")
    return "".join(xml) + '<w:p><w:pPr><w:spacing w:after="0"/></w:pPr></w:p>'


LIST = re.compile(r"^(\s*)([-*]|\d+\.)\s+(.*)$")


def markdown_to_body(md: str) -> str:
    """Enough Markdown for the experiment logs: headings, paragraphs, nested lists, tables, quotes, code."""
    out: list[str] = []
    block: dict | None = None  # the open paragraph or list item, so wrapped lines join it

    def flush():
        nonlocal block
        if block:
            if block["kind"] == "item":
                level, marker = block["level"], block["marker"]
                bullet = "•" if marker in "-*" else marker
                left = 360 + 360 * level
                out.append(para(f"{bullet}\u00a0\u00a0{block['text']}", indent=left, hanging=280))
            elif block["kind"] == "quote":
                out.append(para(block["text"], indent=500, italic=True))
            else:
                out.append(para(block["text"]))
        block = None

    lines = md.splitlines()
    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.strip()
        if line.startswith("```"):
            flush()
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                out.append(para(lines[i].rstrip() or " ", mono=True, shade=True, indent=200))
                i += 1
            out.append('<w:p><w:pPr><w:spacing w:after="0"/></w:pPr></w:p>')
        elif not line:
            flush()
        elif line.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                    rows.append(cells)
                i += 1
            if rows:
                out.append(table(rows))
            continue
        elif m := re.match(r"^(#{1,4})\s+(.*)$", line):
            flush()
            level = len(m.group(1))
            out.append(para(m.group(2), style="Title" if level == 1 else f"Heading{level - 1}"))
        elif line.startswith(">"):
            text = line.lstrip("> ").rstrip("\\")
            if block and block["kind"] == "quote":
                block["text"] += " " + text
            else:
                flush()
                block = {"kind": "quote", "text": text}
        elif m := LIST.match(raw):
            flush()
            block = {"kind": "item", "level": (len(m.group(1)) + 1) // 3, "marker": m.group(2), "text": m.group(3)}
        elif block and not re.match(r"^(Issue|Ran):", line):
            block["text"] += " " + line
        else:
            flush()
            block = {"kind": "para", "text": line}
        i += 1
    flush()
    return "".join(out)


STYLES = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles {W}>
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:eastAsia="Microsoft YaHei"/>
<w:sz w:val="21"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="100" w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:after="200"/></w:pPr><w:rPr><w:b/><w:sz w:val="34"/><w:color w:val="1F3864"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="280" w:after="100"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:sz w:val="27"/><w:color w:val="1F3864"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="200" w:after="80"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:b/><w:sz w:val="23"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/><w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:outlineLvl w:val="2"/></w:pPr><w:rPr><w:b/><w:i/></w:rPr></w:style>
</w:styles>"""
CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
</Types>"""
RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""
DOC_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>"""


def write_docx(path: Path, body: str, footer_note: str) -> None:
    sect = ('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
            '<w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="567" w:footer="567" w:gutter="0"/></w:sectPr>')
    doc = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {W}><w:body>{body}'
           f'{para(footer_note, italic=True)}{sect}</w:body></w:document>')
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in [("[Content_Types].xml", CONTENT_TYPES), ("_rels/.rels", RELS),
                           ("word/_rels/document.xml.rels", DOC_RELS), ("word/styles.xml", STYLES),
                           ("word/document.xml", doc)]:
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))  # fixed time: same input, same bytes
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)


# ---------------------------------------------------------------------------------------------- export


def safe(title: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", re.sub(r"^\[P\d+\]\s*", "", title)).strip("_")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=ROOT / "paper" / "supervisor_export")
    ap.add_argument("--github", action="store_true", help="also export every GitHub issue and PR (needs gh, logged in)")
    ap.add_argument("--redact", action="append", default=[], help="with --github: a name to replace with [evaluator]")
    args = ap.parse_args()

    manifest = {p["number"]: p for p in json.loads((ROOT / "prompts" / "manifest.json").read_text(encoding="utf-8"))["prompts"]}
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    stamp = f"Generated from the study repository at commit {commit or 'unknown'} on {date.today().isoformat()}. " \
            "Regenerate with scripts/export_supervisor.py; do not edit by hand."

    out = args.out / f"Supervisor_Export_{date.today().isoformat()}"
    if out.exists():
        shutil.rmtree(out)
    readme = ["# Distribution-Preserving Counterfactual MSA: supervisor export", "",
              "One Word file per executed prompt, grouped by research question. Each file is the prompt's experiment "
              "log: what was done, key results, decisions, deviations, negative results and the gate outcome. "
              "Each prompt's figures are in the folder next to it.", "", "| Folder | Contents | Prompts exported |", "|---|---|---|"]
    count = 0
    for folder, about, numbers in GROUPS:
        done = []
        for n in numbers:
            key = f"P{n:02d}"
            log = ROOT / "paper" / "experiment_log" / f"{key}.md"
            if not log.exists():
                continue
            p = manifest[n]
            name = f"{key}_{safe(p['title'])}"
            write_docx(out / folder / f"{name}.docx", markdown_to_body(log.read_text(encoding="utf-8")), stamp)
            fig_dir = PROJECT / "figures" / f"p{n:02d}_{p['slug']}"
            figs = sorted(fig_dir.glob("*.png")) if fig_dir.is_dir() else []
            for f in figs:
                (out / folder / f"{name}_figures").mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, out / folder / f"{name}_figures" / f.name)
            done.append(key)
            count += 1
        rq = RQ_SUMMARY.get(folder)
        summary = ROOT / "paper" / "rq_summaries" / f"{rq}.md" if rq else None
        if summary and summary.exists():
            write_docx(out / folder / f"{rq}_Summary.docx", markdown_to_body(summary.read_text(encoding="utf-8")), stamp)
        if folder.startswith("03_"):
            for rep in sorted((ROOT / "paper" / "supervisor").glob("P15_*.docx")):
                (out / folder).mkdir(parents=True, exist_ok=True)
                shutil.copy2(rep, out / folder / rep.name)
        readme.append(f"| {folder} | {about} | {', '.join(done) or 'none yet'} |")
    ckpts = sorted((ROOT / "paper" / "checkpoints").glob("*.md"))
    for c in ckpts:
        write_docx(out / "07_Checkpoints" / f"Checkpoint_{c.stem}.docx", markdown_to_body(c.read_text(encoding="utf-8")), stamp)
    readme.append(f"| 07_Checkpoints | Supervisor-checkpoint summaries | {len(ckpts)} files |")
    notes = sorted((ROOT / "paper" / "posthoc_notes").glob("*.md"))
    for n in notes:
        write_docx(out / "08_Posthoc_Notes" / f"{n.stem}.docx", markdown_to_body(n.read_text(encoding="utf-8")), stamp)
    readme.append(f"| 08_Posthoc_Notes | Explanations written after the results (not pre-registered; they change nothing) "
                  f"and follow-up options | {len(notes)} files |")
    if args.github:
        subprocess.run([sys.executable, str(ROOT / "scripts" / "export_github_history.py"),
                        "--out", str(out / "09_GitHub_Discussion"), *[f"--redact={n}" for n in args.redact]], check=True)
        readme.append("| 09_GitHub_Discussion | Every issue and pull request with all comments: the reasoning behind each "
                      "decision | see INDEX.docx |")
    start = ROOT / "paper" / "START_HERE.md"
    if start.exists():
        write_docx(out / "00_START_HERE.docx", markdown_to_body(start.read_text(encoding="utf-8")), stamp)
    write_docx(out / "00_README.docx", markdown_to_body("\n".join(readme)), stamp)
    print(f"Wrote {count} prompt documents, {len(ckpts)} checkpoint documents and {len(notes)} post-hoc notes to {out}")


if __name__ == "__main__":
    main()
