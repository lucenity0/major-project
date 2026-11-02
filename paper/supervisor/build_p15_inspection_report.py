"""Build paper/supervisor/P15_inspection_report.docx, the P15 report for the supervisor's decision.

    distribution_preserving_counterfactual_msa/.venv/Scripts/python paper/supervisor/build_p15_inspection_report.py

Layout: a plain LaTeX-style article (Times, justified, booktabs tables, two columns, wide tables across both
columns, one-column appendix).

Every number comes from a committed file. Most are read directly from committed summaries:
results/p15_manual_inspection/{summary,evaluator_summary,posthoc_diagnostics}.json,
results/p13_distribution_shift/shift.json and results/p14_candidate_replacements/candidates.json.
The post-hoc tables in section 5 are counted from the committed per-pair files:
results/p15_manual_inspection/{evaluator_results,inspection_results}.csv and results/p14_candidate_replacements/candidates.csv.
Before anything is written, each count is checked against the committed summaries.
The only uncommitted input is the CH-SIMS label.csv (git-ignored, licensed). It supplies the short
transcript excerpts in the appendix.
Commit dates are read from git. The docx is written with the standard library only (no new dependency).
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import zipfile
from datetime import timedelta
from pathlib import Path
from xml.sax.saxutils import escape

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DPC = ROOT / "distribution_preserving_counterfactual_msa"
RES = DPC / "results"
OUT = ROOT / "paper" / "supervisor" / "P15_inspection_report.docx"
sys.path.insert(0, str(DPC))
from common import ch_sims  # noqa: E402

CRIT = ["c1_target_changes", "c2_unrelated_minimal", "c3_nuisance_minimal", "c4_no_crossmodal_inconsistency"]
CNAME = {CRIT[0]: "C1", CRIT[1]: "C2", CRIT[2]: "C3", CRIT[3]: "C4"}
MODS = ("text", "audio", "visual")
EXCERPT_CHARS = 16
# Rough English glosses of the appendix excerpts (not checked by a Mandarin speaker; flagged in the report).
GLOSS = {
    "video_0001$_$0020": "Don’t my words count for anything?",
    "video_0059$_$0010": "What I said today was entirely for your own good",
    "video_0045$_$0066": "Everyone wants to fulfil themselves, but few people …",
    "video_0045$_$0099": "But as long as I keep to my own path, the success I gain …",
    "video_0046$_$0058": "Heavily pregnant, four months before giving birth, …",
    "video_0046$_$0041": "I also dreamed of being a player, able to join …",
    "video_0054$_$0015": "Aren’t all artists like this?",
    "video_0054$_$0003": "We are the leads",
    "video_0036$_$0028": "Playing at mystery — I’d like to see what kind of …",
    "video_0023$_$0001": "With a face like yours you should smile more, or it looks even longer",
    "video_0002$_$0013": "Did you know your grandfather actually had a younger brother?",
    "video_0025$_$0011": "That must be the one who always competes with me for second place, the Japan…",
}


# ----------------------------------------------------------------------------------------------- data

def load() -> dict:
    p15 = RES / "p15_manual_inspection"
    d = {
        "a1": json.loads((p15 / "summary.json").read_text(encoding="utf-8")),
        "a2": json.loads((p15 / "evaluator_summary.json").read_text(encoding="utf-8")),
        "ph": json.loads((p15 / "posthoc_diagnostics.json").read_text(encoding="utf-8")),
        "p13": json.loads((RES / "p13_distribution_shift" / "shift.json").read_text(encoding="utf-8")),
        "p14": json.loads((RES / "p14_candidate_replacements" / "candidates.json").read_text(encoding="utf-8")),
        "pairs": pd.read_csv(p15 / "inspection_pairs.csv", dtype=str),
        "ev": pd.read_csv(p15 / "evaluator_results.csv", dtype=str, keep_default_na=False),
        "sa": pd.read_csv(p15 / "inspection_results.csv", dtype=str, keep_default_na=False),
        "cand": pd.read_csv(RES / "p14_candidate_replacements" / "candidates.csv", dtype=str, keep_default_na=False),
        "log": (ROOT / "paper" / "experiment_log" / "P15.md").read_text(encoding="utf-8"),
    }
    d["pairs_sha"] = hashlib.sha256((p15 / "inspection_pairs.csv").read_bytes()).hexdigest()
    d["tx"] = ch_sims.load_label_csv(DPC / "data" / "raw" / "CH-SIMS" / "label.csv").set_index("id")["text"]
    return d


def tabulate(d: dict) -> dict:
    """Post-hoc counts from the committed per-pair files, checked against the committed summaries."""
    ev, sa, cand = d["ev"], d["sa"], d["cand"]
    src = cand[["id", "modality", "same_video", "stage"]].rename(columns={"id": "original_id"})
    sets = {("Evaluator", m): ev[ev.modality == m] for m in MODS}
    sets |= {("Saanvi", m): sa[sa.modality == m] for m in ("audio", "visual")}
    t: dict = {"n_no": {}, "drop": {}, "source": {}}
    for (rater, m), df in sets.items():
        summ = (d["a2"] if rater == "Evaluator" else d["a1"])["per_modality"][m]
        assert len(df) == summ["n"] == 100, (rater, m)
        for c in CRIT:  # per-criterion counts must equal the committed summary
            for v in ("yes", "partly", "no"):
                assert int((df[c] == v).sum()) == summ["criteria"][c][v], (rater, m, c, v)
        no = df[CRIT] == "no"
        unsucc = no.any(axis=1)
        assert int(unsucc.sum()) == summ["count"]["unsuccessful"] and (df["overall"] == "unsuccessful").eq(unsucc).all()
        k = no[unsucc].sum(axis=1)
        t["n_no"][(rater, m)] = {"unsuccessful": int(unsucc.sum()), **{i: int((k == i).sum()) for i in (1, 2, 3, 4)}}
        t["drop"][(rater, m)] = {"as scored": int(unsucc.sum()),
                                 **{c: int(no[[x for x in CRIT if x != c]].any(axis=1).sum()) for c in CRIT}}
        j = df.merge(src, on=["original_id", "modality"], how="left", validate="one_to_one")
        assert j["same_video"].isin(["True", "False"]).all()
        t["source"][(rater, m)] = {}
        for sv, label in (("True", "same video"), ("False", "cross-video")):
            g = j[j.same_video == sv]
            t["source"][(rater, m)][label] = {"n": len(g), "unsuccessful": int((g.overall == "unsuccessful").sum()),
                                               **{c: int((g[c] == "no").sum()) for c in CRIT}}
        if rater == "Saanvi":  # must match the committed post-hoc diagnostics
            ph = d["ph"][m]
            for c in CRIT:
                assert t["drop"][(rater, m)][c] == ph["unsuccessful"] - ph["D1_criteria_among_unsuccessful"][c]["only_no"]
            for sv, label in (("True", "same video"), ("False", "cross-video")):
                s = t["source"][(rater, m)][label]
                assert s["n"] == ph["D2_by_candidate_source"]["same_video"][sv]["n"]
                assert abs(s["unsuccessful"] / s["n"] - ph["D2_by_candidate_source"]["same_video"][sv]["unsuccessful"]) < 1e-12
    v_ev = ev[ev.modality == "visual"].set_index("pair_id")["overall"]
    v_sa = sa.set_index("pair_id").loc[v_ev.index, "overall"]
    t["verdicts"] = pd.crosstab(v_sa, v_ev)
    assert abs((v_sa == v_ev).mean() - d["a2"]["visual_agreement_with_saanvi"]["overall"]["observed_agreement"]) < 1e-12
    return t


def git_date(commit: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), "show", "-s", "--format=%ad", "--date=format:%Y-%m-%d %H:%M", commit],
                          check=True, capture_output=True, text=True).stdout.strip()


def ist(ts: pd.Timestamp) -> str:
    return (ts + timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d %H:%M")


# ------------------------------------------------------------------------------------------ docx xml

W = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
     'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')
MARGIN, GAP = 1134, 340                     # 2 cm page margins, 0.6 cm column gap (twips)
FULL_W = 11906 - 2 * MARGIN                 # A4 text width
COL_W = (FULL_W - GAP) // 2                 # one column
SERIF, MONO, CJK_FONT = "Times New Roman", "Courier New", "SimSun"
CJK = re.compile(r"[　-〿一-鿿＀-￯]")
EM = " "


def runs(text: str, *, size: int | None = None, bold: bool = False, italic: bool = False) -> str:
    """Inline markup: **bold**, *italic*, `typewriter`."""
    out = []
    for part in re.split(r"(\*\*.+?\*\*|\*[^*\s][^*]*?\*|`[^`]+`)", text):
        if not part:
            continue
        b, i, mono = bold, italic, False
        if part.startswith("**") and part.endswith("**"):
            part, b = part[2:-2], True
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            part, i = part[1:-1], not italic
        elif part.startswith("`") and part.endswith("`"):
            part, mono = part[1:-1], True
        rpr = []
        if mono:
            rpr.append(f'<w:rFonts w:ascii="{MONO}" w:hAnsi="{MONO}" w:cs="{MONO}"/>')
        if b:
            rpr.append("<w:b/>")
        if i:
            rpr.append("<w:i/>")
        sz = (size or 20) - 2 if mono else size
        if sz:
            rpr.append(f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>')
        if CJK.search(part):
            rpr.append('<w:lang w:eastAsia="zh-CN"/>')
        out.append(f'<w:r><w:rPr>{"".join(rpr)}</w:rPr><w:t xml:space="preserve">{escape(part)}</w:t></w:r>')
    return "".join(out)


def para(text: str = "", style: str | None = None, *, jc: str | None = None, keep_next: bool = False,
         num: tuple | None = None, before: int | None = None, after: int | None = None, border: str = "",
         sect: str = "", **rk) -> str:
    ppr = []
    if style:
        ppr.append(f'<w:pStyle w:val="{style}"/>')
    if keep_next:
        ppr.append("<w:keepNext/>")
    if num:
        ppr.append(f'<w:numPr><w:ilvl w:val="{num[1]}"/><w:numId w:val="{num[0]}"/></w:numPr>')
    if border:
        ppr.append(border)
    if before is not None or after is not None:
        ppr.append("<w:spacing" + (f' w:before="{before}"' if before is not None else "")
                   + (f' w:after="{after}"' if after is not None else "") + "/>")
    if jc:
        ppr.append(f'<w:jc w:val="{jc}"/>')
    ppr.append(sect)
    return f'<w:p><w:pPr>{"".join(ppr)}</w:pPr>{runs(text, **rk)}</w:p>'


def sect_pr(cols: int, first: bool, new_page: bool = False) -> str:
    kind = "" if first else f'<w:type w:val="{"nextPage" if new_page else "continuous"}"/>'
    col = f'<w:cols w:num="2" w:space="{GAP}"/>' if cols == 2 else '<w:cols w:space="708"/>'
    return (f'<w:sectPr><w:footerReference w:type="default" r:id="rId3"/>{kind}<w:pgSz w:w="11906" w:h="16838"/>'
            f'<w:pgMar w:top="{MARGIN}" w:right="{MARGIN}" w:bottom="{MARGIN}" w:left="{MARGIN}" w:header="567" '
            f'w:footer="567" w:gutter="0"/>{col}</w:sectPr>')


class Doc:
    def __init__(self) -> None:
        self.body: list[str] = []
        self.numbered: list[int] = []
        self.cols = 1
        self.n_sections = 0
        self.next_new_page = False
        self.prev = "start"

    def add(self, xml: str, kind: str = "block") -> None:
        self.body.append(xml)
        self.prev = kind

    def columns(self, n: int, new_page: bool = False) -> None:
        """End the current section and start one with n columns (a continuous break unless new_page)."""
        if n == self.cols and not new_page:
            return
        self.body.append(para("", "SectBreak", sect=sect_pr(self.cols, self.n_sections == 0, self.next_new_page)))
        self.n_sections += 1
        self.cols, self.next_new_page = n, new_page

    @property
    def width(self) -> int:
        return COL_W if self.cols == 2 else FULL_W

    def h1(self, number: str, text: str) -> None:
        self.add(para(f"{number}{EM}{text}" if number else text, "Heading1"))

    def h2(self, number: str, text: str) -> None:
        self.add(para(f"{number}{EM}{text}", "Heading2"))

    def p(self, text: str, *, head: str | None = None, indent: bool | None = None, **kw) -> None:
        """A body paragraph; LaTeX-style first-line indent except straight after a heading, table or list."""
        use_indent = (self.prev == "p") if indent is None else indent
        self.add(para((f"**{head}**{EM[:0]} " if head else "") + text, "Body" if use_indent else "BodyFirst", **kw), "p")

    def items(self, items: list[str], numbered: bool = False) -> None:
        num_id = 1
        if numbered:
            num_id = 3 + len(self.numbered)
            self.numbered.append(num_id)
        for it in items:
            self.add(para(it, "ListItem", num=(num_id, 0)), "list")

    def caption(self, label: str, text: str) -> None:
        """Centred when it fits on one line, justified otherwise (as LaTeX sets captions)."""
        short = len(label) + len(text) < (62 if self.cols == 2 else 150)
        self.add(para(f"{label}: {text}", "Caption", jc="center" if short else "both"), "caption")

    def note(self, text: str) -> None:
        self.add(para(text, "TableNote"), "note")

    def table(self, rows: list[list], widths: list[float], *, header: int = 1, aligns: str | None = None,
              size: int = 16, rules: set[int] = frozenset(), groups: list | None = None, keep: bool = True,
              note: str | None = None) -> None:
        """A booktabs-style table: top and bottom rules, a mid rule under the header, no vertical lines, no shading.
        groups: (row, first column, span) cells of a group-header row that get a short rule underneath (cmidrule).
        note: a table note set directly below the bottom rule and kept on the same page as the table."""
        total = self.width
        cw = [round(total * w / sum(widths)) for w in widths]
        cw[-1] += total - sum(cw)
        heavy = '<w:{0} w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
        x = ['<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/>', f'<w:tblW w:w="{total}" w:type="dxa"/>',
             '<w:jc w:val="center"/><w:tblBorders>' + heavy.format("top")
             + '<w:left w:val="nil"/>' + heavy.format("bottom")
             + '<w:right w:val="nil"/><w:insideH w:val="nil"/><w:insideV w:val="nil"/></w:tblBorders>',
             '<w:tblLayout w:type="fixed"/><w:tblCellMar><w:top w:w="22" w:type="dxa"/><w:left w:w="62" w:type="dxa"/>'
             '<w:bottom w:w="22" w:type="dxa"/><w:right w:w="62" w:type="dxa"/></w:tblCellMar>',
             '<w:tblLook w:val="0000" w:firstRow="0" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" w:noHBand="1" w:noVBand="1"/>',
             "</w:tblPr><w:tblGrid>" + "".join(f'<w:gridCol w:w="{c}"/>' for c in cw) + "</w:tblGrid>"]
        gset = {(r, c) for r, c, _ in (groups or [])}
        for ri, row in enumerate(rows):
            is_head = ri < header
            x.append("<w:tr><w:trPr><w:cantSplit/>" + ("<w:tblHeader/>" if is_head else "") + "</w:trPr>")
            ci = 0
            for cell in row:
                span = 1
                if isinstance(cell, tuple):  # (text, colspan)
                    cell, span = cell
                w = sum(cw[ci:ci + span])
                borders = []
                if ri == header - 1 or (ri, ci) in gset:
                    borders.append('<w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>')
                if ri in rules:
                    borders.insert(0, '<w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/>')
                tcpr = f'<w:tcW w:w="{w}" w:type="dxa"/>' + (f'<w:gridSpan w:val="{span}"/>' if span > 1 else "")
                if borders:
                    tcpr += "<w:tcBorders>" + "".join(borders) + "</w:tcBorders>"
                tcpr += f'<w:vAlign w:val="{"bottom" if is_head else "top"}"/>'
                a = aligns[ci] if aligns else "l"
                jc = "center" if (span > 1 and is_head) else {"l": "left", "c": "center", "r": "right", "j": "both"}[a]
                last = ri == len(rows) - 1
                kn = (keep and not last) or (note is not None and last)
                ps = "".join(para(line, "TableText", jc=jc, keep_next=kn, size=size) for line in str(cell).split("\n"))
                x.append(f"<w:tc><w:tcPr>{tcpr}</w:tcPr>{ps}</w:tc>")
                ci += span
            x.append("</w:tr>")
        x.append("</w:tbl>")
        self.add("".join(x), "table")
        if note is not None:
            self.add(para(note, "TableNote"), "table")
        self.add(para("", "AfterTable"), "table")

    # ------------------------------------------------------------------------------------- package
    def save(self, path: Path, title: str) -> None:
        document = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:document {W}><w:body>'
                    + "".join(self.body) + sect_pr(self.cols, self.n_sections == 0, self.next_new_page)
                    + "</w:body></w:document>")
        lvl = ('<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="{fmt}"/><w:lvlText w:val="{txt}"/>'
               '<w:lvlJc w:val="left"/><w:pPr><w:ind w:left="{left}" w:hanging="{hang}"/></w:pPr>{rpr}</w:lvl>')
        numbering = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:numbering {W}>'
                     '<w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="singleLevel"/>'
                     + lvl.format(fmt="bullet", txt="•", left=340, hang=200,
                                  rpr=f'<w:rPr><w:rFonts w:ascii="{SERIF}" w:hAnsi="{SERIF}"/></w:rPr>')
                     + '</w:abstractNum><w:abstractNum w:abstractNumId="1"><w:multiLevelType w:val="singleLevel"/>'
                     + lvl.format(fmt="decimal", txt="%1.", left=340, hang=240, rpr="")
                     + '</w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>'
                     + "".join(f'<w:num w:numId="{n}"><w:abstractNumId w:val="1"/><w:lvlOverride w:ilvl="0">'
                               f'<w:startOverride w:val="1"/></w:lvlOverride></w:num>' for n in self.numbered)
                     + "</w:numbering>")
        footer = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:ftr {W}><w:p><w:pPr><w:pStyle w:val="Footer"/>'
                  '<w:jc w:val="center"/></w:pPr><w:fldSimple w:instr=" PAGE "><w:r><w:t>1</w:t></w:r></w:fldSimple></w:p></w:ftr>')
        ct = "application/vnd.openxmlformats-officedocument.wordprocessingml"
        rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
        files = {
            "[Content_Types].xml": (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                f'<Override PartName="/word/document.xml" ContentType="{ct}.document.main+xml"/>'
                f'<Override PartName="/word/styles.xml" ContentType="{ct}.styles+xml"/>'
                f'<Override PartName="/word/settings.xml" ContentType="{ct}.settings+xml"/>'
                f'<Override PartName="/word/numbering.xml" ContentType="{ct}.numbering+xml"/>'
                f'<Override PartName="/word/footer1.xml" ContentType="{ct}.footer+xml"/>'
                '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
                "</Types>"),
            "_rels/.rels": (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                f'<Relationship Id="rId1" Type="{rel}/officeDocument" Target="word/document.xml"/>'
                '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
                "</Relationships>"),
            "word/_rels/document.xml.rels": (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                f'<Relationship Id="rId1" Type="{rel}/styles" Target="styles.xml"/>'
                f'<Relationship Id="rId2" Type="{rel}/settings" Target="settings.xml"/>'
                f'<Relationship Id="rId3" Type="{rel}/footer" Target="footer1.xml"/>'
                f'<Relationship Id="rId4" Type="{rel}/numbering" Target="numbering.xml"/>'
                "</Relationships>"),
            "word/document.xml": document,
            "word/styles.xml": STYLES,
            "word/settings.xml": (
                f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:settings {W}><w:zoom w:percent="100"/>'
                '<w:defaultTabStop w:val="720"/><w:autoHyphenation/><w:consecutiveHyphenLimit w:val="2"/>'
                '<w:characterSpacingControl w:val="doNotCompress"/><w:compat>'
                '<w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/>'
                "</w:compat></w:settings>"),
            "word/numbering.xml": numbering,
            "word/footer1.xml": footer,
            "docProps/core.xml": (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
                'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
                'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
                f"<dc:title>{escape(title)}</dc:title><dc:creator>Saanvi S</dc:creator>"
                '<dcterms:created xsi:type="dcterms:W3CDTF">2026-10-25T00:00:00Z</dcterms:created>'
                '<dcterms:modified xsi:type="dcterms:W3CDTF">2026-10-25T00:00:00Z</dcterms:modified>'
                "</cp:coreProperties>"),
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for name, content in files.items():  # fixed timestamps: the same inputs give the same file
                z.writestr(zipfile.ZipInfo(name, date_time=(2026, 10, 25, 0, 0, 0)), content.encode("utf-8"),
                           compress_type=zipfile.ZIP_DEFLATED)


def _style(sid, name, *, ppr="", rpr="", based="Normal", nxt=None):
    return (f'<w:style w:type="paragraph" w:styleId="{sid}"><w:name w:val="{name}"/>'
            + (f'<w:basedOn w:val="{based}"/>' if based else "") + (f'<w:next w:val="{nxt}"/>' if nxt else "")
            + f"<w:qFormat/><w:pPr>{ppr}</w:pPr><w:rPr>{rpr}</w:rPr></w:style>")


def _sz(pt2: int) -> str:
    return f'<w:sz w:val="{pt2}"/><w:szCs w:val="{pt2}"/>'


STYLES = (
    f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:styles {W}><w:docDefaults><w:rPrDefault><w:rPr>'
    f'<w:rFonts w:ascii="{SERIF}" w:hAnsi="{SERIF}" w:eastAsia="{CJK_FONT}" w:cs="{SERIF}"/>'
    '<w:color w:val="000000"/><w:sz w:val="20"/><w:szCs w:val="20"/><w:lang w:val="en-GB" w:eastAsia="en-US" w:bidi="ar-SA"/>'
    '</w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>'
    "</w:pPrDefault></w:docDefaults>"
    '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/>'
    '<w:pPr><w:jc w:val="both"/></w:pPr></w:style>'
    '<w:style w:type="table" w:default="1" w:styleId="TableNormal"><w:name w:val="Normal Table"/><w:uiPriority w:val="99"/>'
    '<w:semiHidden/><w:unhideWhenUsed/><w:tblPr><w:tblInd w:w="0" w:type="dxa"/><w:tblCellMar><w:top w:w="0" w:type="dxa"/>'
    '<w:left w:w="108" w:type="dxa"/><w:bottom w:w="0" w:type="dxa"/><w:right w:w="108" w:type="dxa"/></w:tblCellMar>'
    "</w:tblPr></w:style>"
    '<w:style w:type="table" w:styleId="TableGrid"><w:name w:val="Table Grid"/><w:basedOn w:val="TableNormal"/>'
    '<w:uiPriority w:val="59"/><w:tblPr/></w:style>'
    + _style("Title", "Title", ppr='<w:spacing w:before="120" w:after="200"/><w:jc w:val="center"/>', rpr=_sz(34))
    + _style("Author", "Author", ppr='<w:spacing w:after="60"/><w:jc w:val="center"/>', rpr=_sz(24))
    + _style("Affiliation", "Affiliation", ppr='<w:spacing w:after="60"/><w:jc w:val="center"/>', rpr=_sz(20))
    + _style("Date", "Date", ppr='<w:spacing w:before="60" w:after="120"/><w:jc w:val="center"/>', rpr=_sz(24))
    + _style("Heading1", "heading 1", nxt="BodyFirst",
             ppr='<w:keepNext/><w:keepLines/><w:spacing w:before="260" w:after="110"/><w:jc w:val="left"/><w:outlineLvl w:val="0"/>',
             rpr="<w:b/>" + _sz(24))
    + _style("Heading2", "heading 2", nxt="BodyFirst",
             ppr='<w:keepNext/><w:keepLines/><w:spacing w:before="180" w:after="80"/><w:jc w:val="left"/><w:outlineLvl w:val="1"/>',
             rpr="<w:b/>" + _sz(21))
    + _style("BodyFirst", "Body Text First")
    + _style("Body", "Body Text", ppr='<w:ind w:firstLine="284"/>')
    + _style("ListItem", "List Item", ppr='<w:spacing w:before="20" w:after="20"/>')
    + _style("Caption", "caption", nxt="Normal",
             ppr='<w:keepNext/><w:suppressAutoHyphens/><w:spacing w:before="160" w:after="70"/><w:jc w:val="center"/>',
             rpr=_sz(18))
    + _style("TableText", "Table Text", ppr='<w:suppressAutoHyphens/><w:jc w:val="left"/>', rpr=_sz(16))
    + _style("TableNote", "Table Note", ppr='<w:spacing w:before="40" w:after="20"/>', rpr=_sz(16))
    + _style("AfterTable", "After Table", ppr='<w:spacing w:after="0" w:line="120" w:lineRule="exact"/>', rpr=_sz(8))
    + _style("SectBreak", "Section Break", ppr='<w:spacing w:after="0" w:line="20" w:lineRule="exact"/>', rpr=_sz(2))
    + _style("Footer", "footer", ppr='<w:jc w:val="center"/>', rpr=_sz(20))
    + "</w:styles>")


# --------------------------------------------------------------------------------------------- text

def pct(x: float) -> str:
    return f"{round(100 * x)}%"


def kfmt(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def f4(x: float) -> str:
    return f"{x:.4f}".replace("-", "−")


def ypn(c: dict) -> str:
    return f"{c['yes']}/{c['partly']}/{c['no']}"


def build(d: dict, t: dict) -> Doc:
    a1, a2 = d["a1"]["per_modality"], d["a2"]["per_modality"]
    T = {k: i + 1 for i, k in enumerate(["options", "timeline", "sample", "criteria", "rules", "raters", "verdict",
                                         "results", "nno", "drop", "source", "kappa", "p13", "open"])}
    kap = d["a2"]["visual_agreement_with_saanvi"]
    ev, sa = d["ev"], d["sa"]
    unsucc = {m: a2[m]["count"]["unsuccessful"] for m in MODS}
    c1yes = [a2[m]["criteria"][CRIT[0]]["yes"] for m in MODS]
    rng = lambda c, v: f"{min(a2[m]['criteria'][c][v] for m in MODS)}–{max(a2[m]['criteria'][c][v] for m in MODS)}"  # noqa: E731
    p13 = {(r["modality"], r["intervention"], r["condition"]): r for r in d["p13"]["rows"]}
    zero = {m: p13[(m, "zero", "zero")]["mmd2"] for m in MODS}
    mean = {m: p13[(m, "mean", "train_mean")]["mmd2"] for m in MODS}
    noise = {m: p13[(m, "noise", "medium")]["mmd2"] for m in MODS}
    ref = [p13[(m, "reference", "valid_vs_test")]["mmd2"] for m in MODS]
    sv_share = {m: [d["p14"]["summary"][m][s]["same_video_share"] for s in ("train", "valid", "test")] for m in MODS}
    split_counts = d["pairs"].groupby("modality")["original_split"].value_counts().unstack(fill_value=0)
    sa_start, sa_end = re.search(r"\*\*Rating by Saanvi\*\* \((.+?) IST\)", d["log"]).group(1).split(" → ")
    times = pd.to_datetime(pd.concat([ev["first_rated_at"], ev["last_rated_at"].where(ev.pair_id != "T007")]), utc=True).dropna()
    t007 = pd.to_datetime(ev.loc[ev.pair_id == "T007", "last_rated_at"].iloc[0], utc=True)
    lo_needed = min(unsucc.values()) - 50
    labels = [("Evaluator", "text"), ("Evaluator", "audio"), ("Evaluator", "visual"), ("Saanvi", "audio"), ("Saanvi", "visual")]
    lab = lambda r, m: f"{r}, {m}" + ("†" if (r, m) == ("Saanvi", "audio") else "")  # noqa: E731
    dagger = "† Saanvi rated audio on non-semantic aspects only (Amendment 1)."
    doc = Doc()

    # -------------------------------------------------------------- title block and section 1 (one column)
    title = "Manual Inspection of Counterfactual Candidate Pairs (P15): Report for the Supervisor’s Decision"
    doc.add(para("Manual Inspection of Counterfactual Candidate Pairs (P15):", "Title", after=0))
    doc.add(para("Report for the Supervisor’s Decision", "Title"))
    doc.add(para("Saanvi S and Nafees", "Author"))
    doc.add(para("Distribution-Preserving Counterfactual MSA Study (CH-SIMS) · Issue #16 · Draft PR #48", "Affiliation"))
    doc.add(para("25 October 2026", "Date"))
    doc.add(para("*Status: P15 is blocked pending the supervisor’s decision. P14 is unchanged and P16 has not started.*",
                 "Affiliation", after=160))

    doc.h1("1", "Decision requested")
    doc.p(f"Both pre-registered P15 results rate the candidate-replacement mechanism *unsound*. A Mandarin-fluent "
          f"evaluator rated all 300 pairs under the original protocol (Amendment 2). They found "
          f"{pct(a2['text']['share']['unsuccessful'])} of text, {pct(a2['audio']['share']['unsuccessful'])} of audio "
          f"and {pct(a2['visual']['share']['unsuccessful'])} of visual pairs unsuccessful, where the threshold for "
          f"“unsound” is more than 50%. Saanvi’s earlier ratings (Amendment 1: visual, and audio without its spoken "
          f"content) gave {pct(a1['visual']['share']['unsuccessful'])} unsuccessful for visual (unsound) and "
          f"{pct(a1['audio']['share']['unsuccessful'])} for audio (needs judgement). The replacement nearly always "
          f"carried the intended change of sentiment: the evaluator answered C1 “yes” in {min(c1yes)}–{max(c1yes)} "
          f"of 100 pairs per modality. But it usually also changed unrelated content, the speaker or the scene, and "
          f"fitted poorly with the original clip’s other two modalities. The protocol leaves the next step to the "
          f"supervisor: “P14 must not be quietly tuned; the supervisor decides.”")
    doc.caption(f"Table {T['options']}", "The two options.")
    doc.table([
        ["Option", "What happens next", "What it costs"],
        ["(a) Keep, report and narrow the claim",
         "P15 stays in the study as a documented negative result. P16–P18 run under the pre-registered gates G1 "
         "(distribution shift), G2 (target change against non-target drift) and G3 (cross-modal leakage), unchanged. "
         "The method is described as a *distribution-preserving natural replacement*, not as a minimal counterfactual.",
         "The “minimal change” part of RQ2/H2 is answered negatively by human inspection, so the claim is narrower. "
         "Nothing is changed after results were seen."],
        ["(b) Redesign toward minimal edits",
         "A new intervention that edits the original clip’s target modality instead of swapping in another clip. A new "
         "pre-registration, then a restart from P14 (P14 and P15 redone).",
         "A new method and schedule. Minimal edits of real clips would probably need generative editing, which the "
         "problem statement warns can add its own artifacts (§1), and §11 rules out stacking several generative models."],
    ], [19, 46, 35], aligns="lll", size=17)
    doc.p("We recommend option (a), for four reasons.", head="Recommendation.", indent=False)
    doc.items([
        "P15 shows that the replacement is not minimal *as a clip*. But the model never sees clips: it sees pooled "
        "feature vectors. G1–G3 test the properties the method was built for (shift, drift and leakage) on those "
        "vectors, and they are pre-registered and still informative.",
        "Option (a) changes nothing after results were seen. The gates, the thresholds and P14 stay as committed.",
        "The negative result is useful in itself. Together with P13, it shows both sides of the "
        "faithfulness–plausibility trade-off (Section 6). Negative results are kept (§13, Interpretation Rule).",
        "Option (b) amounts to a new study, and its likely tool (generative editing) carries the artifact risk the "
        "problem statement describes."], numbered=True)
    doc.p("A reply on issue #16 choosing (a), (b) or another instruction. If (a) is chosen, P16 starts with the "
          "candidate-reuse cut-off requested earlier, pre-registered from train/validation reuse only, before any P16 "
          "test result.", head="What we need.", indent=False, before=60)

    # -------------------------------------------------------------- body (two columns)
    doc.columns(2)
    doc.h1("2", "Background")
    doc.h2("2.1", "What P15 checks and why")
    doc.p("P15 is the human check in the research chain: distribution shift, semantic minimality, cross-modal leakage, "
          "attribution stability and behavioural validity. Before any quantitative result on the proposed method, the "
          "experiment protocol (Prompt 15) asks for 100 original–counterfactual pairs per modality to be classified as "
          "successful, partially successful or unsuccessful on four predefined criteria. The question is whether the "
          "replacement a human would see differs from the original only in the intended sentiment.")
    doc.h2("2.2", "The P14 method")
    doc.p("For a target modality (text, audio or visual), the proposed intervention replaces the original’s pooled "
          "feature vector for that modality with the vector of a naturally occurring training clip. The candidate "
          "must meet five conditions:")
    doc.items([
        f"its target-modality sentiment annotation lies on the opposite side of the original’s probe-estimated "
        f"sentiment, by at least {d['p14']['delta']};",
        f"its other two unimodal annotations lie within {d['p14']['epsilon']} of the original’s estimated values;",
        "its length or duration is comparable, with valid face tracking for visual;",
        "it comes from the same source video when possible;",
        "among the remaining clips, it is the nearest in the model’s representation space."])
    doc.p(f"A staged fallback relaxes the same-video, then the annotation, then the length condition. The original’s "
          f"own annotations are never used. Across splits, {pct(min(sv_share['text']))}–{pct(max(sv_share['text']))} "
          f"of text, {pct(min(sv_share['audio']))}–{pct(max(sv_share['audio']))} of audio and "
          f"{pct(min(sv_share['visual']))}–{pct(max(sv_share['visual']))} of visual candidates come from the same "
          f"source video. Because the candidate is a real clip, the replaced input is natural by construction. P15 "
          f"asks whether it is also minimal.")
    doc.h2("2.3", "Pre-registration timeline")
    doc.p(f"Every rule was committed before the ratings it governs (Table {T['timeline']}). The git timestamps are the evidence.")
    doc.caption(f"Table {T['timeline']}", "Pre-registration and rating timeline (IST).")
    rows = [["Date and time", "Commit", "What it fixed or recorded"]]
    for when, c, what in [
        (None, "cb03a86", "Original protocol: criteria C1–C4, the pair rule, the soundness thresholds and the seeded "
                          "sample (training and validation originals only)."),
        (None, "8c4b393", "Scoring code and its tests, before any rating."),
        (None, "0a433e4", "Amendment 1 (supervisor’s decision): Saanvi rates visual on C1–C4 and audio on "
                          "non-semantic aspects only; text is not inspected."),
        (sa_start, None, f"Saanvi rates 200 pairs (until {sa_end[5:]})."),
        (None, "230f609", "Saanvi’s ratings scored: unsound."),
        (None, "57d065f", "Post-hoc diagnostics script, committed before it ran and labelled not pre-registered."),
        (None, "9d07bb8", "Amendment 2 (Mandarin-fluent evaluator): all 300 pairs under the original protocol, visual "
                          "agreement with Saanvi (κ), checks before scoring."),
        (ist(times.min()), None, f"The evaluator rates 300 pairs (until {ist(times.max())[5:]})."),
        (None, "6ebe135", "First evaluator export fails the completeness check (one blank cell, T007 C2); nothing is "
                          "scored."),
        (ist(t007), None, "The evaluator fills the blank cell; a cell-by-cell comparison shows nothing else changed."),
        (None, "b5e71ff", "The evaluator’s ratings scored: unsound."),
    ]:
        rows.append([when or git_date(c), f"`{c}`" if c else "rating", what])
    doc.table(rows, [27, 15, 58], aligns="lll", size=15)

    doc.h1("3", "Inspection setup")
    doc.p(f"Tables {T['sample']}–{T['raters']} summarise the sample, the criteria, the decision rules and the two raters. All were fixed in the "
          "original protocol or its amendments before the ratings they govern.")
    tr, va = int(split_counts["train"].sum()), int(split_counts["valid"].sum())
    doc.caption(f"Table {T['sample']}", "The sample.")
    doc.table([
        ["Item", "Value"],
        ["Pairs", "300: 100 per modality (T001–T100, A001–A100, V001–V100)."],
        ["Source", f"P14 candidates for training and validation originals only (no test rows): {tr} train, {va} "
                   f"validation. Per modality (train/validation): text {split_counts.loc['text', 'train']}/"
                   f"{split_counts.loc['text', 'valid']}, audio {split_counts.loc['audio', 'train']}/"
                   f"{split_counts.loc['audio', 'valid']}, visual {split_counts.loc['visual', 'train']}/"
                   f"{split_counts.loc['visual', 'valid']}."],
        ["Draw", "Fixed seed `derive_seed(0, \"P15\", modality)`, 100 per modality without replacement."],
        ["Pair list", f"`inspection_pairs.csv`, SHA-256 `{d['pairs_sha']}`."],
        ["Blinding", "Raters saw both clips (the evaluator also both transcripts), but no labels, distances, matching "
                     "scores or selection stage."],
    ], [19, 81], aligns="ll")
    doc.caption(f"Table {T['criteria']}", "The four criteria, each rated yes, partly or no. “Yes” when, for the target modality:")
    doc.table([
        ["", "Criterion"],
        ["C1", "*Target sentiment changes.* The candidate expresses a clearly different sentiment through that modality "
               "alone: the words, the tone of voice or the facial expression."],
        ["C2", "*Unrelated content minimally changed.* Apart from sentiment, the content is comparable: a similar kind of "
               "utterance or topic, of speech, or of face shot."],
        ["C3", "*Nuisance and context minimized.* Speaker, recording conditions, background, framing, lighting and face "
               "size are similar."],
        ["C4", "*No obvious cross-modal inconsistency.* The candidate’s target modality, put together with the original’s "
               "other two, is not obviously incoherent (e.g. words that cannot belong to the scene, a voice of a "
               "different gender from the person on screen, a face that cannot be the speaker)."],
    ], [8, 92], aligns="ll")
    doc.caption(f"Table {T['rules']}", "Decision rules (original protocol, unchanged).")
    doc.table([
        ["Level", "Rule"],
        ["Pair", "Unsuccessful if any criterion is “no”; successful only if all four are “yes”; otherwise partially "
                 "successful."],
        ["Modality", "Unsuccessful share ≤ 30%: sound; above 50%: unsound; in between: needs judgement."],
        ["P15", "Sound only if every rated modality is sound."],
    ], [19, 81], aligns="ll")
    doc.caption(f"Table {T['raters']}", "Who rated what.")
    doc.table([
        ["", "Saanvi", "Evaluator"],
        ["Protocol", "Amendment 1", "Amendment 2"],
        ["Mandarin", "Not a speaker", "Fluent; designated by the team"],
        ["Text", "Not inspected", "C1–C4, with both transcripts"],
        ["Audio", "C1–C4 on non-semantic aspects only (tone, prosody, voice and recording, voice–face fit)",
         "C1–C4, including what is said"],
        ["Visual", "C1–C4", "C1–C4"],
        ["Pairs", "200", "300"],
        ["P15 rule", "Sound if visual and audio are both sound", "Sound if all three modalities are sound"],
    ], [19, 43, 38], aligns="lll",
        note="Lip synchronisation was not judged for audio, because a different utterance never matches the lips. The "
             "two raters worked independently. The analysis scripts (run with Claude Code) prepared the material and "
             "scored the exports mechanically; no pair was rated by software. Three exports received on 2026-10-15 that "
             "copied Saanvi’s answers, caused by a fault in the rating page that has since been fixed, were archived "
             "and never used.")

    doc.h1("4", "Results")
    doc.p(f"Table {T['verdict']} gives a one-line verdict per modality, and Table {T['results']} the outcome "
          f"for each rater and modality together with the answers behind it.")
    doc.caption(f"Table {T['verdict']}", "Verdict per modality.")
    doc.table([
        ["Modality", "Verdict"],
        ["Text", f"Unsound. The evaluator found {unsucc['text']}% unsuccessful; the replacement sentence usually differs "
                 f"in content and context (C2 “no” in {a2['text']['criteria'][CRIT[1]]['no']}, C3 “no” in "
                 f"{a2['text']['criteria'][CRIT[2]]['no']}). Not inspected by Saanvi."],
        ["Audio", f"Unsound. The evaluator found {unsucc['audio']}% unsuccessful. Saanvi, judging only non-semantic "
                  f"aspects, found {a1['audio']['count']['unsuccessful']}% (needs judgement)."],
        ["Visual", f"Unsound for both raters: {unsucc['visual']}% (evaluator) and "
                   f"{a1['visual']['count']['unsuccessful']}% (Saanvi) unsuccessful."],
    ], [19, 81], aligns="ll")
    doc.columns(1)  # a table across both columns (table* in LaTeX)
    doc.caption(f"Table {T['results']}", "Outcome by rater and modality, and the answers per criterion (out of 100 "
                                         "pairs each).")
    rows = [["", ("Share of pairs", 3), "", "", ("Answers per criterion: yes/partly/no", 4)],
            ["Rater, modality", "Successful", "Partially successful", "Unsuccessful", "Outcome", "",
             "C1", "C2", "C3", "C4"]]
    def outcome_row(r: str, m: str) -> list[str]:
        summ = (a2 if r == "Evaluator" else a1)[m]
        s = summ["share"]
        return [lab(r, m), pct(s["successful"]), pct(s["partially successful"]), pct(s["unsuccessful"]),
                summ["outcome"].replace("NEEDS-JUDGEMENT", "needs judgement"), ""] + [ypn(summ["criteria"][c]) for c in CRIT]

    rows += [outcome_row("Evaluator", m) for m in MODS]
    rows.append(["*Evaluator, overall*", "", "", "", f"*{d['a2']['outcome_original_protocol']}*", "", "", "", "", ""])
    rows += [outcome_row("Saanvi", "visual"), outcome_row("Saanvi", "audio")]
    rows.append(["Saanvi, text", "—", "—", "—", "not inspected", "", "—", "—", "—", "—"])
    rows.append(["*Saanvi, overall*", "", "", "", f"*{d['a1']['outcome']}*", "", "", "", "", ""])
    doc.table(rows, [15, 10, 10, 11, 12, 1.5, 10.1, 10.1, 10.1, 10.2], header=2, aligns="lcccl" + "c" * 5,
              groups=[(0, 1, 3), (0, 6, 4)], rules={5, 6, 9},
              note="C1 target sentiment changes; C2 unrelated content minimal; C3 nuisance minimal; C4 no cross-modal "
                   "inconsistency. " + dagger)
    doc.columns(2)

    doc.h1("5", "Robustness checks (post-hoc)")
    doc.p(f"*The analyses in this section are post-hoc: they were not pre-registered and cannot change the P15 outcome.* "
          f"They are counted directly from the committed per-pair ratings and from P14’s committed candidate list "
          f"(Appendix B), and checked against the committed summaries. The κ values in Table {T['kappa']} are the exception: "
          f"Amendment 2 pre-registered them as descriptive.")
    doc.caption(f"Table {T['nno']}", "Number of criteria answered “no” in each unsuccessful pair.")
    rows = [["", "", ("Pairs with this many “no” answers", 4)],
            ["Rater, modality", "Unsuccessful", "1", "2", "3", "4"]]
    for r, m in labels:
        n = t["n_no"][(r, m)]
        rows.append([lab(r, m), str(n["unsuccessful"]), str(n[1]), str(n[2]), str(n[3]), str(n[4])])
    doc.table(rows, [30, 22, 12, 12, 12, 12], header=2, aligns="lccccc", groups=[(0, 2, 4)], rules={5})
    tot = {k: sum(t["n_no"][("Evaluator", m)][k] for m in MODS) for k in ("unsuccessful", 1, 3)}
    doc.p(f"Most of the evaluator’s unsuccessful pairs fail on three criteria ({tot[3]} of {tot['unsuccessful']}); only "
          f"{tot[1]} fail on a single one.", indent=False)
    doc.caption(f"Table {T['drop']}", "Unsuccessful pairs (of 100) when one criterion is ignored. Above 50 is unsound; 30 or "
                            "fewer is sound.")
    rows = [["", "", ("Ignoring", 4)], ["Rater, modality", "As scored", "C1", "C2", "C3", "C4"]]
    for r, m in labels:
        dr = t["drop"][(r, m)]
        rows.append([lab(r, m), str(dr["as scored"])] + [str(dr[c]) for c in CRIT])
    doc.table(rows, [30, 22, 12, 12, 12, 12], header=2, aligns="lccccc", groups=[(0, 2, 4)], rules={5})
    ev_min = min(min(t["drop"][("Evaluator", m)][c] for c in CRIT) for m in MODS)
    ev_max = max(t["drop"][("Evaluator", m)]["as scored"] for m in MODS)
    doc.p(f"Ignoring a criterion means that a “no” on it no longer fails the pair. The evaluator’s verdict does not "
          f"hinge on any single criterion: whichever one is ignored, {ev_min}–{ev_max} of 100 pairs stay unsuccessful. "
          f"Saanvi’s visual verdict does. Ignoring C4 brings it to {t['drop'][('Saanvi', 'visual')][CRIT[3]]}, in the "
          f"needs-judgement band, so her visual “unsound” rests on C4 alone (the face does not fit the person "
          f"speaking). The evaluator’s rests on C2, C3 and C4 together.", indent=False)
    ev_same = [round(100 * t["source"][("Evaluator", m)]["same video"]["unsuccessful"]
                     / t["source"][("Evaluator", m)]["same video"]["n"]) for m in MODS]
    ev_cross = [round(100 * t["source"][("Evaluator", m)]["cross-video"]["unsuccessful"]
                      / t["source"][("Evaluator", m)]["cross-video"]["n"]) for m in MODS]
    sa_gap = {m: [round(100 * t["source"][("Saanvi", m)][k]["unsuccessful"] / t["source"][("Saanvi", m)][k]["n"])
                  for k in ("same video", "cross-video")] for m in ("visual", "audio")}
    doc.p(f"Table {T['source']} splits the pairs by whether the candidate came from the same source video. For the evaluator, "
          f"same-video candidates do better, mostly on C3 (speaker, recording and scene), but they are still mostly "
          f"unsuccessful ({min(ev_same)}–{max(ev_same)}%), and cross-video candidates almost always are "
          f"({min(ev_cross)}–{max(ev_cross)}%). For Saanvi the gap is small: visual {sa_gap['visual'][0]}% against "
          f"{sa_gap['visual'][1]}%, audio {sa_gap['audio'][0]}% against {sa_gap['audio'][1]}%. Choosing from the same "
          f"video softens the problem but does not remove it.")

    doc.columns(1)  # a table across both columns (table* in LaTeX)
    doc.caption(f"Table {T['source']}", "Same-video against cross-video candidates: number of pairs, share unsuccessful, and share "
                            "answered “no” on C2–C4.")
    sub = ["Pairs", "Unsuccessful", "C2 “no”", "C3 “no”", "C4 “no”"]
    rows = [["", ("Same-video candidates", 5), "", ("Cross-video candidates", 5)], ["Rater, modality", *sub, "", *sub]]
    for r, m in labels:
        row = [lab(r, m)]
        for src in ("same video", "cross-video"):
            s = t["source"][(r, m)][src]
            row += [str(s["n"]), f"{round(100 * s['unsuccessful'] / s['n'])}%"]
            row += [f"{round(100 * s[c] / s['n'])}%" for c in CRIT[1:]]
            if src == "same video":
                row.append("")
        rows.append(row)
    doc.table(rows, [17] + [6, 10, 8, 8, 8] + [1.5] + [6, 10, 8, 8, 8], header=2, aligns="l" + "c" * 11,
              groups=[(0, 1, 5), (0, 7, 5)], rules={5}, note=dagger)
    doc.columns(2)

    doc.caption(f"Table {T['kappa']}", "Inter-rater agreement on visual, the only modality both raters judged on the same criteria.")
    rows = [["", "", "", ("“No” answers", 2)], ["", "Cohen’s κ [95% CI]", "Observed agreement", "Saanvi", "Evaluator"]]
    for c in CRIT:
        k = kap[c]
        rows.append([CNAME[c], f"{kfmt(k['kappa'])} [{kfmt(k['ci95'][0])}, {kfmt(k['ci95'][1])}]",
                     pct(k["observed_agreement"]), str(a1["visual"]["criteria"][c]["no"]),
                     str(a2["visual"]["criteria"][c]["no"])])
    k = kap["overall"]
    rows.append(["Class", f"{kfmt(k['kappa'])} [{kfmt(k['ci95'][0])}, {kfmt(k['ci95'][1])}]", pct(k["observed_agreement"]),
                 f"{a1['visual']['count']['unsuccessful']}*", f"{a2['visual']['count']['unsuccessful']}*"])
    doc.table(rows, [13, 33, 20, 17, 17], header=2, aligns="lcccc", groups=[(0, 3, 2)], rules={6},
              note="* For the overall class, the number of pairs rated unsuccessful. κ: unweighted, 1,000 bootstrap "
                   "resamples over pairs (pre-registered, descriptive).")
    vt = t["verdicts"]
    get = lambda r, c: int(vt.loc[r, c]) if (r in vt.index and c in vt.columns) else 0  # noqa: E731
    doc.p(f"On the verdict the raters agree: both call the same {get('unsuccessful', 'unsuccessful')} of 100 visual "
          f"pairs unsuccessful. In {get('unsuccessful', 'partially successful')} pairs Saanvi said unsuccessful and the "
          f"evaluator partially successful, and in {get('partially successful', 'unsuccessful')} the reverse. κ is low "
          f"({kfmt(k['kappa'])}) because almost every pair is unsuccessful for both, which leaves little to agree on "
          f"beyond chance. On the reasons they do not agree. Saanvi seldom said “no” to C2 "
          f"({a1['visual']['criteria'][CRIT[1]]['no']}) but almost always to C4 ({a1['visual']['criteria'][CRIT[3]]['no']}); "
          f"the evaluator said “no” to C2 in {a2['visual']['criteria'][CRIT[1]]['no']} pairs and to C4 in "
          f"{a2['visual']['criteria'][CRIT[3]]['no']}. Per-criterion κ is {kfmt(min(kap[c]['kappa'] for c in CRIT))}–"
          f"{kfmt(max(kap[c]['kappa'] for c in CRIT))}. Audio is not compared, because Saanvi judged different aspects "
          f"of it.", indent=False)

    doc.h1("6", "Interpretation")
    doc.h2("6.1", "What P15 shows")
    doc.items([
        f"*The sentiment does change.* The evaluator answered C1 “yes” in {c1yes[0]} (text), {c1yes[1]} (audio) and "
        f"{c1yes[2]} (visual) of 100 pairs.",
        f"*Replacing a whole clip changes much more than the sentiment.* Per modality, C2 (unrelated content) was “no” "
        f"in {rng(CRIT[1], 'no')} pairs, C3 (speaker, recording, scene) in {rng(CRIT[2], 'no')}, and C4 (fit with the "
        f"other modalities) in {rng(CRIT[3], 'no')}.",
        f"*Same-video candidates help but do not fix it* (Table {T['source']})."])
    doc.h2("6.2", "Set against P13: both sides of the trade-off")
    doc.p(f"Zero masking changes nothing but the target modality, so it is as minimal as an intervention can be. Yet "
          f"P13 places it far from natural data: MMD² {zero['text']:.2f} (text), {zero['audio']:.2f} (audio) and "
          f"{zero['visual']:.2f} (visual), against about zero between validation and test (Table {T['p13']}). The proposed "
          f"replacement is the opposite case. It is natural by construction, but P15 shows that it changes far more "
          f"than the intended attribute.")
    doc.caption(f"Table {T['p13']}", "Distance from natural data (P13, test set) against changes outside the target attribute (P15).")
    doc.table([
        ["Intervention", "MMD²\n(text/audio/visual)", "Changes outside the\ntarget attribute"],
        ["Zero masking", "/".join(f"{zero[m]:.2f}" for m in MODS), "None by construction"],
        ["Mean replacement", "/".join(f"{mean[m]:.2f}" for m in MODS), "None by construction"],
        ["Noise (medium)", "/".join(f"{noise[m]:.2f}" for m in MODS), "None by construction"],
        ["Natural replacement (proposed)", "measured in P16 (G1)",
         f"Content, speaker or scene: {min(unsucc.values())}–{max(unsucc.values())}% unsuccessful"],
    ], [28, 31, 41], aligns="lcl", rules={4},
        note=f"The conventional interventions alter only the target modality’s vector. Reference MMD², validation "
             f"against test: {f4(min(ref))} to {f4(max(ref))}.")
    doc.p("The problem statement frames the study around the faithfulness–plausibility dilemma (§1). P13 and P15 "
          "together show both sides of it on CH-SIMS: the intervention that changes least is the least natural, and "
          "the natural one changes more than intended. Neither result says which matters more for attribution; "
          "P16–P20 measure that.", indent=False)
    doc.h2("6.3", "What P15 does not show")
    doc.p(f"P15 judges the clips a human would see, not the vectors the model receives. Table {T['open']} lists the questions "
          "it leaves open and where each one is tested.")
    doc.caption(f"Table {T['open']}", "Questions P15 cannot answer.")
    doc.table([
        ["Not shown by P15", "Tested in"],
        ["Minimality in the model’s representation (the model sees pooled feature vectors, not clips)",
         "P17 (G2): target change against non-target drift, compared with a random replacement"],
        ["Cross-modal leakage (C4 judges perceived coherence, not leaked information)",
         "P18 (G3): frozen cross-modal probes, compared with a random replacement"],
        ["Distribution shift relative to zero, mean and noise", "P16 (G1): MMD² and k-NN shift"],
        ["Stability and validity of the contribution estimates", "From P20 (gates G4–G6)"],
    ], [52, 48], aligns="ll")

    doc.h1("7", "Limitations")
    doc.items([
        f"**One Mandarin-fluent rater.** Text, and the content of speech, were judged by one person, with no agreement "
        f"measure. The margin is large: to bring any modality to 50% or below, at least {lo_needed} of its 100 pairs "
        f"would have to be reclassified. The individual criterion rates are still one person’s view.",
        f"**The strict any-“no” rule** (pre-registered). One “no” fails a pair. The evaluator’s result holds whichever "
        f"criterion is ignored ({ev_min}–{ev_max} unsuccessful, Table {T['drop']}); Saanvi’s visual result depends on C4.",
        "**Saanvi is not a Mandarin speaker.** Her audio ratings exclude content, and text is not covered. Her result "
        f"is a partial check and the evaluator’s the full-scope one; the two disagree on the reasons (Table {T['kappa']}).",
        "**The evaluator was added after the first result.** Amendment 2 was committed once Saanvi’s result was known. "
        "The criteria and rules are those of the original protocol, unchanged, and both results are reported; neither "
        "replaces the other.",
        "**P14 computed descriptive statistics on test rows.** Its report gives per-split selection statistics for the "
        "457 test originals (same-video share, fallback share, weak-match share, median distance, distinct candidates "
        "and maximum reuse) and two seeded test examples per modality (Supplementary S2). No test labels were used, δ "
        "and ε were chosen on train/validation before generation, and the P15 sample excludes test rows. These "
        "statistics were visible before P15, but no P15 decision used them, and the P16 reuse cut-off will use "
        "train/validation reuse only.",
        "**The evaluator package was shared for research annotation only.** A private copy of the 430 sampled CH-SIMS "
        "clips and their transcripts went to one evaluator, who was told to delete it after rating (team decision on "
        "#16). This was not a public redistribution, but the paper’s data statement should say so."])

    # -------------------------------------------------------------- appendix (one column, new page)
    doc.columns(1, new_page=True)
    doc.h1("A", "Example pairs")
    doc.p("Two pairs per modality were chosen by a fixed rule from the evaluator’s classes, not by quality: (i) the first "
          "pair by pair ID that the evaluator rated unsuccessful; and (ii) the first pair by pair ID in the evaluator’s "
          "best class for that modality, which is the single fully successful pair for text, and the first partially "
          "successful pair for audio and visual, where no pair was successful.")
    doc.p(f"Excerpts are the first {EXCERPT_CHARS} characters of each CH-SIMS transcript; full transcripts and clips are "
          f"not reproduced (licence). The English glosses are rough translations made with the report tooling and "
          f"have *not* been checked by a Mandarin speaker. For audio and visual pairs the raters judged the voice or the "
          f"face, so the transcript is context only. Ratings are listed as C1, C2, C3, C4, followed by the class.")
    cand = d["cand"].set_index(["id", "modality"])
    sa_idx = sa.set_index("pair_id")

    def rate(r) -> str:
        if r["overall"] == "not inspected":
            return "not inspected"
        return ", ".join(r[c] for c in CRIT) + "\n→ " + r["overall"]

    def exc(sid: str) -> str:
        s = d["tx"][sid].strip()
        return s[:EXCERPT_CHARS] + ("…" if len(s) > EXCERPT_CHARS else "")

    rows = [["Pair", "Original → candidate", "Transcript excerpts (O = original, C = candidate)", "Evaluator", "Saanvi"]]
    for m in MODS:
        dm = ev[ev.modality == m].sort_values("pair_id")
        first_bad = dm[dm.overall == "unsuccessful"].iloc[0]
        best = dm[dm.overall == "successful"]
        second = (best if len(best) else dm[dm.overall == "partially successful"]).iloc[0]
        for r in (first_bad, second):
            c = cand.loc[(r.original_id, m)]
            where = "same video" if c.same_video == "True" else "cross-video"
            rows.append([f"{r.pair_id}\n{m}", f"`{r.original_id}`\n→ `{r.candidate_id}`\n{r.original_split}; {where}",
                         f"O: {exc(r.original_id)} “{GLOSS[r.original_id]}”\nC: {exc(r.candidate_id)} "
                         f"“{GLOSS[r.candidate_id]}”", rate(r), rate(sa_idx.loc[r.pair_id])])
    doc.caption("Table A1", "Example pairs chosen by the fixed rule.")
    doc.table(rows, [7, 22, 41, 15, 15], aligns="lllll", size=16, rules={3, 5}, keep=False,
              note="Ratings are copied from the committed per-pair results (Appendix B).")

    doc.h1("B", "Sources")
    doc.caption("Table B1", "Committed files behind every number in this report (paths relative to the project folder).")
    doc.table([
        ["What", "Committed file"],
        ["Evaluator outcome, criteria, κ", "`results/p15_manual_inspection/evaluator_summary.json`, `evaluator_report.md`"],
        ["Saanvi outcome and criteria", "`results/p15_manual_inspection/summary.json`, `report.md`"],
        ["Per-pair ratings (Section 5, Appendix A)", "`results/p15_manual_inspection/evaluator_results.csv`, "
                                                     "`inspection_results.csv`"],
        ["Saanvi post-hoc diagnostics (cross-check)", "`results/p15_manual_inspection/posthoc_diagnostics.json`"],
        ["Sample", "`results/p15_manual_inspection/inspection_pairs.csv`"],
        ["Candidate source and same-video shares", "`results/p14_candidate_replacements/candidates.csv`, `candidates.json`"],
        ["MMD² of the conventional interventions", "`results/p13_distribution_shift/shift.json`"],
        ["Protocol and amendments", "`interventions/INSPECTION_PROTOCOL.md`"],
        ["Method and gates", "`interventions/CANDIDATE_SPEC.md`, `analysis/GATE_CRITERIA.md`"],
        ["Run history", "`paper/experiment_log/P15.md` (repository root)"],
        ["This report", "`paper/supervisor/build_p15_inspection_report.py` rebuilds it from the files above"],
    ], [34, 66], aligns="ll", size=16)
    doc.title = title
    return doc


def main() -> int:
    d = load()
    t = tabulate(d)
    doc = build(d, t)
    doc.save(OUT, doc.title)
    print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
