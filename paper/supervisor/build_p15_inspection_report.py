"""Build paper/supervisor/P15_inspection_report.docx, the P15 report for the supervisor's decision.

    distribution_preserving_counterfactual_msa/.venv/Scripts/python paper/supervisor/build_p15_inspection_report.py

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
    import hashlib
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
TEXT_W = 11906 - 2 * 1077  # A4 width minus margins, in twips
NAVY, BLUE, GREY = "1F3864", "2E5597", "595959"
CJK = re.compile(r"[　-〿一-鿿＀-￯]")


def runs(text: str, *, size: int | None = None, bold: bool = False, italic: bool = False, color: str | None = None) -> str:
    """Inline markup: **bold**, `monospace`."""
    out = []
    for part in re.split(r"(\*\*.+?\*\*|`.+?`)", text):
        if not part:
            continue
        b, mono = bold, False
        if part.startswith("**") and part.endswith("**"):
            part, b = part[2:-2], True
        elif part.startswith("`") and part.endswith("`"):
            part, mono = part[1:-1], True
        rpr = []
        if mono:
            rpr.append('<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>')
        if b:
            rpr.append("<w:b/>")
        if italic:
            rpr.append("<w:i/>")
        if color:
            rpr.append(f'<w:color w:val="{color}"/>')
        sz = size - 1 if (mono and size) else (17 if mono and not size else size)
        if sz:
            rpr.append(f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>')
        if CJK.search(part):
            rpr.append('<w:lang w:eastAsia="zh-CN"/>')
        out.append(f'<w:r><w:rPr>{"".join(rpr)}</w:rPr><w:t xml:space="preserve">{escape(part)}</w:t></w:r>')
    return "".join(out)


def para(text: str = "", style: str | None = None, *, jc: str | None = None, keep_next: bool = False, num: tuple | None = None,
         before: int | None = None, after: int | None = None, page_break: bool = False, **rk) -> str:
    ppr = []
    if style:
        ppr.append(f'<w:pStyle w:val="{style}"/>')
    if keep_next:
        ppr.append("<w:keepNext/>")
    if page_break:
        ppr.append("<w:pageBreakBefore/>")
    if num:
        ppr.append(f'<w:numPr><w:ilvl w:val="{num[1]}"/><w:numId w:val="{num[0]}"/></w:numPr>')
    if before is not None or after is not None:
        ppr.append("<w:spacing" + (f' w:before="{before}"' if before is not None else "")
                   + (f' w:after="{after}"' if after is not None else "") + "/>")
    if jc:
        ppr.append(f'<w:jc w:val="{jc}"/>')
    return f'<w:p><w:pPr>{"".join(ppr)}</w:pPr>{runs(text, **rk)}</w:p>'


class Doc:
    def __init__(self) -> None:
        self.body: list[str] = []
        self.numbered: list[int] = []

    def add(self, xml: str) -> None:
        self.body.append(xml)

    def h1(self, text: str, page_break: bool = False) -> None:
        self.add(para(text, "Heading1", page_break=page_break))

    def h2(self, text: str) -> None:
        self.add(para(text, "Heading2"))

    def p(self, text: str, **kw) -> None:
        self.add(para(text, **kw))

    def bullets(self, items: list) -> None:
        for it in items:
            if isinstance(it, tuple):  # (text, [sub-items])
                self.add(para(it[0], "ListBullet", num=(1, 0)))
                for s in it[1]:
                    self.add(para(s, "ListBullet", num=(1, 1)))
            else:
                self.add(para(it, "ListBullet", num=(1, 0)))

    def numbered_list(self, items: list[str], style: str = "ListBullet") -> str:
        num_id = 3 + len(self.numbered)
        self.numbered.append(num_id)
        return "".join(para(it, style, num=(num_id, 0)) for it in items)

    def caption(self, text: str) -> None:
        self.add(para(text, "Caption"))

    def note(self, text: str) -> None:
        self.add(para(text, "Note"))

    def table(self, rows: list[list], widths: list[float], *, header: int = 1, aligns: str | None = None,
              size: int = 17, bold_first: bool = False, fills: dict | None = None, keep: bool = True) -> None:
        total = TEXT_W
        cw = [round(total * w / sum(widths)) for w in widths]
        border = '<w:{0} w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>'
        x = ['<w:tbl><w:tblPr><w:tblStyle w:val="TableGrid"/>', f'<w:tblW w:w="{total}" w:type="dxa"/>',
             "<w:tblBorders>" + "".join(border.format(s) for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
             + "</w:tblBorders>", '<w:tblLayout w:type="fixed"/>',
             '<w:tblCellMar><w:top w:w="35" w:type="dxa"/><w:left w:w="75" w:type="dxa"/>'
             '<w:bottom w:w="35" w:type="dxa"/><w:right w:w="75" w:type="dxa"/></w:tblCellMar>',
             '<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/>',
             "</w:tblPr><w:tblGrid>" + "".join(f'<w:gridCol w:w="{c}"/>' for c in cw) + "</w:tblGrid>"]
        for ri, row in enumerate(rows):
            is_head = ri < header
            x.append("<w:tr><w:trPr><w:cantSplit/>" + ("<w:tblHeader/>" if is_head else "") + "</w:trPr>")
            ci = 0
            for cell in row:
                span = 1
                if isinstance(cell, tuple):  # (text, colspan)
                    cell, span = cell
                w = sum(cw[ci:ci + span])
                fill = "D9E2F3" if is_head else (fills or {}).get(ri)
                tcpr = f'<w:tcW w:w="{w}" w:type="dxa"/>' + (f'<w:gridSpan w:val="{span}"/>' if span > 1 else "")
                if fill:
                    tcpr += f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>'
                tcpr += '<w:vAlign w:val="center"/>'
                a = aligns[ci] if aligns else "l"
                jc = ("center" if a in "cr" else "left") if is_head else {"l": "left", "c": "center", "r": "right"}[a]
                lines = str(cell).split("\n")
                kn = keep and ri < len(rows) - 1
                ps = "".join(
                    para(line, "TableText", jc=jc, keep_next=kn, size=size,
                         bold=is_head or (bold_first and ci == 0), color=NAVY if is_head else None)
                    for line in lines)
                x.append(f"<w:tc><w:tcPr>{tcpr}</w:tcPr>{ps}</w:tc>")
                ci += span
            x.append("</w:tr>")
        x.append("</w:tbl>")
        self.add("".join(x))
        self.add(para("", "Spacer"))

    def box(self, inner: str, fill: str, edge: str) -> None:
        """A shaded single-cell table with a coloured left edge, for call-outs."""
        x = (f'<w:tbl><w:tblPr><w:tblW w:w="{TEXT_W}" w:type="dxa"/><w:tblBorders>'
             f'<w:top w:val="nil"/><w:left w:val="single" w:sz="24" w:space="0" w:color="{edge}"/>'
             '<w:bottom w:val="nil"/><w:right w:val="nil"/><w:insideH w:val="nil"/><w:insideV w:val="nil"/></w:tblBorders>'
             '<w:tblLayout w:type="fixed"/><w:tblCellMar><w:top w:w="90" w:type="dxa"/><w:left w:w="160" w:type="dxa"/>'
             '<w:bottom w:w="40" w:type="dxa"/><w:right w:w="140" w:type="dxa"/></w:tblCellMar></w:tblPr>'
             f'<w:tblGrid><w:gridCol w:w="{TEXT_W}"/></w:tblGrid><w:tr><w:trPr><w:cantSplit/></w:trPr><w:tc><w:tcPr>'
             f'<w:tcW w:w="{TEXT_W}" w:type="dxa"/><w:shd w:val="clear" w:color="auto" w:fill="{fill}"/></w:tcPr>'
             f"{inner}</w:tc></w:tr></w:tbl>")
        self.add(x)
        self.add(para("", "Spacer"))

    # ------------------------------------------------------------------------------------- package
    def save(self, path: Path, title: str) -> None:
        sect = ('<w:sectPr><w:footerReference w:type="default" r:id="rId3"/><w:pgSz w:w="11906" w:h="16838"/>'
                '<w:pgMar w:top="1077" w:right="1077" w:bottom="1021" w:left="1077" w:header="567" w:footer="454" w:gutter="0"/>'
                '<w:cols w:space="708"/></w:sectPr>')
        document = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:document {W}><w:body>'
                    + "".join(self.body) + sect + "</w:body></w:document>")
        lvl = ('<w:lvl w:ilvl="{i}"><w:start w:val="1"/><w:numFmt w:val="{fmt}"/><w:lvlText w:val="{txt}"/>'
               '<w:lvlJc w:val="left"/><w:pPr><w:ind w:left="{left}" w:hanging="{hang}"/></w:pPr>{rpr}</w:lvl>')
        bullet_rpr = '<w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/></w:rPr>'
        numbering = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:numbering {W}>'
                     '<w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="hybridMultilevel"/>'
                     + lvl.format(i=0, fmt="bullet", txt="•", left=300, hang=200, rpr=bullet_rpr)
                     + lvl.format(i=1, fmt="bullet", txt="–", left=600, hang=200, rpr=bullet_rpr)
                     + '</w:abstractNum><w:abstractNum w:abstractNumId="1"><w:multiLevelType w:val="hybridMultilevel"/>'
                     + lvl.format(i=0, fmt="decimal", txt="%1.", left=340, hang=260, rpr="")
                     + '</w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>'
                     + "".join(f'<w:num w:numId="{n}"><w:abstractNumId w:val="1"/><w:lvlOverride w:ilvl="0">'
                               f'<w:startOverride w:val="1"/></w:lvlOverride></w:num>' for n in self.numbered)
                     + "</w:numbering>")
        footer = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:ftr {W}><w:p><w:pPr><w:pStyle w:val="Footer"/>'
                  '<w:jc w:val="center"/></w:pPr>' + runs("P15 manual inspection · report for the supervisor’s decision · page ")
                  + '<w:fldSimple w:instr=" PAGE "><w:r><w:t>1</w:t></w:r></w:fldSimple>' + runs(" of ")
                  + '<w:fldSimple w:instr=" NUMPAGES "><w:r><w:t>1</w:t></w:r></w:fldSimple></w:p></w:ftr>')
        files = {
            "[Content_Types].xml": (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
                '<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>'
                '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>'
                '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
                '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
                "</Types>"),
            "_rels/.rels": (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
                "</Relationships>"),
            "word/_rels/document.xml.rels": (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
                '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>'
                '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>'
                '<Relationship Id="rId4" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>'
                "</Relationships>"),
            "word/document.xml": document,
            "word/styles.xml": STYLES,
            "word/settings.xml": (
                f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:settings {W}><w:zoom w:percent="100"/>'
                '<w:defaultTabStop w:val="720"/><w:characterSpacingControl w:val="doNotCompress"/><w:compat>'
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


def _style(sid, name, *, ppr="", rpr="", based="Normal", nxt=None, extra=""):
    return (f'<w:style w:type="paragraph" w:styleId="{sid}"><w:name w:val="{name}"/>'
            + (f'<w:basedOn w:val="{based}"/>' if based else "") + (f'<w:next w:val="{nxt}"/>' if nxt else "")
            + f"{extra}<w:qFormat/><w:pPr>{ppr}</w:pPr><w:rPr>{rpr}</w:rPr></w:style>")


STYLES = (
    f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:styles {W}><w:docDefaults><w:rPrDefault><w:rPr>'
    '<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:eastAsia="Microsoft YaHei" w:cs="Calibri"/>'
    '<w:sz w:val="20"/><w:szCs w:val="20"/><w:lang w:val="en-GB" w:eastAsia="en-US" w:bidi="ar-SA"/></w:rPr></w:rPrDefault>'
    '<w:pPrDefault><w:pPr><w:spacing w:after="90" w:line="257" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
    '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
    '<w:style w:type="table" w:default="1" w:styleId="TableNormal"><w:name w:val="Normal Table"/><w:uiPriority w:val="99"/>'
    '<w:semiHidden/><w:unhideWhenUsed/><w:tblPr><w:tblInd w:w="0" w:type="dxa"/><w:tblCellMar><w:top w:w="0" w:type="dxa"/>'
    '<w:left w:w="108" w:type="dxa"/><w:bottom w:w="0" w:type="dxa"/><w:right w:w="108" w:type="dxa"/></w:tblCellMar>'
    "</w:tblPr></w:style>"
    '<w:style w:type="table" w:styleId="TableGrid"><w:name w:val="Table Grid"/><w:basedOn w:val="TableNormal"/>'
    '<w:uiPriority w:val="59"/><w:tblPr><w:tblBorders><w:top w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
    '<w:left w:val="single" w:sz="4" w:space="0" w:color="auto"/><w:bottom w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
    '<w:right w:val="single" w:sz="4" w:space="0" w:color="auto"/><w:insideH w:val="single" w:sz="4" w:space="0" w:color="auto"/>'
    '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="auto"/></w:tblBorders></w:tblPr></w:style>'
    + _style("Title", "Title", nxt="Normal", ppr='<w:spacing w:after="40"/>',
             rpr=f'<w:b/><w:color w:val="{NAVY}"/><w:sz w:val="36"/><w:szCs w:val="36"/>')
    + _style("Subtitle", "Subtitle", nxt="Normal", ppr='<w:spacing w:after="20"/>',
             rpr=f'<w:color w:val="{GREY}"/><w:sz w:val="19"/><w:szCs w:val="19"/>')
    + _style("Heading1", "heading 1", nxt="Normal",
             ppr='<w:keepNext/><w:keepLines/><w:spacing w:before="240" w:after="90"/><w:outlineLvl w:val="0"/>',
             rpr=f'<w:b/><w:color w:val="{NAVY}"/><w:sz w:val="27"/><w:szCs w:val="27"/>')
    + _style("Heading2", "heading 2", nxt="Normal",
             ppr='<w:keepNext/><w:keepLines/><w:spacing w:before="160" w:after="60"/><w:outlineLvl w:val="1"/>',
             rpr=f'<w:b/><w:color w:val="{BLUE}"/><w:sz w:val="22"/><w:szCs w:val="22"/>')
    + _style("TableText", "Table Text", ppr='<w:spacing w:after="0" w:line="240" w:lineRule="auto"/>',
             rpr='<w:sz w:val="17"/><w:szCs w:val="17"/>')
    + _style("Caption", "caption", nxt="Normal", ppr='<w:keepNext/><w:spacing w:before="100" w:after="50"/>',
             rpr=f'<w:b/><w:color w:val="{NAVY}"/><w:sz w:val="18"/><w:szCs w:val="18"/>')
    + _style("Note", "Note", ppr='<w:spacing w:before="0" w:after="100"/>',
             rpr=f'<w:i/><w:color w:val="{GREY}"/><w:sz w:val="16"/><w:szCs w:val="16"/>')
    + _style("Spacer", "Spacer", ppr='<w:spacing w:after="0" w:line="160" w:lineRule="exact"/>',
             rpr='<w:sz w:val="8"/><w:szCs w:val="8"/>')
    + _style("ListBullet", "List Bullet", ppr='<w:spacing w:after="40"/>')
    + _style("Footer", "footer", rpr='<w:color w:val="7F7F7F"/><w:sz w:val="16"/><w:szCs w:val="16"/>')
    + "</w:styles>")


# --------------------------------------------------------------------------------------------- text

def pct(x: float) -> str:
    return f"{round(100 * x)}%"


def kfmt(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def f4(x: float) -> str:
    return f"{x:.4f}".replace("-", "−")


def ypn(c: dict) -> str:
    return f"{c['yes']} / {c['partly']} / {c['no']}"


def build(d: dict, t: dict) -> Doc:
    a1, a2 = d["a1"]["per_modality"], d["a2"]["per_modality"]
    kap = d["a2"]["visual_agreement_with_saanvi"]
    ev, sa = d["ev"], d["sa"]
    unsucc = {m: a2[m]["count"]["unsuccessful"] for m in MODS}
    c1yes = [a2[m]["criteria"][CRIT[0]]["yes"] for m in MODS]
    rng = lambda c, v: f"{min(a2[m]['criteria'][c][v] for m in MODS)}–{max(a2[m]['criteria'][c][v] for m in MODS)}"  # noqa: E731
    p13 = {(r["modality"], r["intervention"], r["condition"]): r for r in d["p13"]["rows"]}
    zero = {m: p13[(m, "zero", "zero")]["mmd2"] for m in MODS}
    sv_share = {m: [d["p14"]["summary"][m][s]["same_video_share"] for s in ("train", "valid", "test")] for m in MODS}
    pr = d["pairs"]
    split_counts = pr.groupby("modality")["original_split"].value_counts().unstack(fill_value=0)
    sa_window = re.search(r"\*\*Rating by Saanvi\*\* \((.+?) IST\)", d["log"]).group(1)
    times = pd.to_datetime(pd.concat([ev["first_rated_at"], ev["last_rated_at"].where(ev.pair_id != "T007")]), utc=True).dropna()
    t007 = pd.to_datetime(ev.loc[ev.pair_id == "T007", "last_rated_at"].iloc[0], utc=True)
    ev_window = f"{ist(times.min())} → {ist(times.max())[5:]}"
    lo_needed = min(unsucc.values()) - 50
    doc = Doc()

    # --------------------------------------------------------------------------------- title block
    title = "P15 manual inspection: report for the supervisor’s decision"
    doc.p(title, style="Title")
    doc.p("Distribution-preserving counterfactual MSA study · CH-SIMS · Issue #16 · draft PR #48 · 25 October 2026",
          style="Subtitle")
    doc.p("Prepared by the study team (Saanvi S, Nafees) · **Status: P15 BLOCKED, waiting for your decision.** "
          "P14 is unchanged and P16 has not started.", style="Subtitle", after=120)

    # ----------------------------------------------------------------------------- 1. decision
    doc.h1("1. Decision requested")
    doc.p(f"**Both pre-registered P15 results rate the candidate-replacement mechanism unsound.** A Mandarin-fluent "
          f"evaluator rated all 300 pairs under the original protocol (Amendment 2). They found "
          f"{pct(a2['text']['share']['unsuccessful'])} of text, {pct(a2['audio']['share']['unsuccessful'])} of audio "
          f"and {pct(a2['visual']['share']['unsuccessful'])} of visual pairs unsuccessful, against an "
          f"“unsound” threshold of more than 50%. Saanvi’s earlier ratings (Amendment 1: visual, and audio without "
          f"its spoken content) gave visual {pct(a1['visual']['share']['unsuccessful'])} unsuccessful (unsound) and "
          f"audio {pct(a1['audio']['share']['unsuccessful'])} (needs judgement). The replacement nearly always "
          f"carried the intended change of sentiment: the evaluator answered C1 “yes” in {min(c1yes)}–{max(c1yes)} of "
          f"100 pairs per modality. But it usually also changed unrelated content, the speaker or the scene, and it "
          f"fitted poorly with the original clip’s other two modalities. The protocol leaves the next step to you: "
          f"“P14 must not be quietly tuned; the supervisor decides.”")
    doc.caption("Table 1. The two options")
    doc.table([
        ["Option", "What happens next", "What it costs"],
        ["**(a) Keep, report and narrow the claim**",
         "• P15 stays in the study as a documented negative result.\n"
         "• P16–P18 run under the pre-registered gates G1 (distribution shift), G2 (target change against non-target "
         "drift) and G3 (cross-modal leakage), unchanged.\n"
         "• The method is described as a **distribution-preserving natural replacement**, not as a minimal counterfactual.",
         "The “minimal change” part of RQ2/H2 is answered negatively by human inspection, so the claim is narrower. "
         "Nothing is changed after results were seen."],
        ["**(b) Redesign toward minimal edits**",
         "• A new intervention that edits the original clip’s target modality instead of swapping in another clip.\n"
         "• A new pre-registration, then a restart from P14 (P14 and P15 redone).",
         "A new method and schedule. Minimal edits of real clips would probably need generative editing. The problem "
         "statement warns that this can add its own artifacts (§1), and §11 rules out stacking several generative models."],
    ], [19, 47, 34], aligns="lll", size=17)
    rec = (para("**We recommend (a).** Our reasons:", after=40)
           + doc.numbered_list([
               "P15 shows that the replacement is not minimal **as a clip**. But the model never sees clips: it sees "
               "pooled feature vectors. G1–G3 test the properties the method was built for (shift, drift and leakage) "
               "on those vectors, and they are pre-registered and still informative.",
               "(a) changes nothing after results were seen. The gates, thresholds and P14 stay as committed.",
               "The negative result is useful in itself. Together with P13, it shows both sides of the "
               "faithfulness–plausibility trade-off (section 6). Negative results are kept (§13 Interpretation Rule).",
               "(b) amounts to a new study, and its likely tool (generative editing) carries the artifact risk the "
               "problem statement describes."])
           + para("**What we need from you:** a reply on issue #16 choosing (a), (b) or another instruction. If you choose "
                  "(a), P16 starts with the candidate-reuse cut-off you asked for, pre-registered from train/valid reuse "
                  "only, before any P16 test result.", before=60, after=40))
    doc.box(rec, "EEF3FB", BLUE)

    # ----------------------------------------------------------------------------- 2. background
    doc.h1("2. Background")
    doc.h2("2.1 What P15 checks and why")
    doc.p("P15 is the human check in the research chain: distribution shift → semantic minimality → cross-modal leakage → "
          "attribution stability → behavioural validity. Before any quantitative result on the proposed method, the "
          "experiment protocol (Prompt 15) asks for 100 original–counterfactual pairs per modality to be classified as "
          "successful, partially successful or unsuccessful on four predefined criteria. The question is simple: does "
          "the replacement a human would see differ from the original only in the intended sentiment?")
    doc.h2("2.2 The P14 method in one paragraph")
    doc.p(f"For a target modality (text, audio or visual), the proposed intervention replaces the original’s pooled "
          f"feature vector for that modality with the vector of a **naturally occurring training clip**. The candidate "
          f"must meet five conditions:")
    doc.bullets([
        f"its sentiment annotation for the target modality lies on the opposite side of the original’s probe-estimated "
        f"sentiment, by at least {d['p14']['delta']}",
        f"its other two unimodal annotations lie within {d['p14']['epsilon']} of the original’s estimated values",
        "its length or duration is comparable, with valid face tracking for visual",
        "it comes from the same source video when possible",
        "among the remaining clips, it is the nearest in the model’s representation space"])
    doc.p(f"A staged fallback relaxes the same-video, then the annotation, then the length condition. The original’s own "
          f"annotations are never used. Across splits, {pct(min(sv_share['text']))}–{pct(max(sv_share['text']))} of "
          f"text, {pct(min(sv_share['audio']))}–{pct(max(sv_share['audio']))} of audio and "
          f"{pct(min(sv_share['visual']))}–{pct(max(sv_share['visual']))} of visual candidates come from the same "
          f"source video. Because the candidate is a real clip, the replaced input is **natural by construction**. "
          f"P15 asks whether it is also **minimal**.")
    doc.h2("2.3 Pre-registration timeline")
    doc.p("Every rule was committed before the ratings it governs. The git timestamps are the evidence.", after=60)
    doc.caption("Table 2. Pre-registration timeline")
    rows = [["Date and time (IST)", "Commit", "What it fixed or recorded"]]
    for c, what in [
        ("cb03a86", "**Original protocol:** criteria C1–C4, the pair rule, the soundness thresholds and the seeded "
                    "sample (training and validation originals only)."),
        ("8c4b393", "Scoring code and its tests, before any rating."),
        ("0a433e4", "**Amendment 1 (supervisor’s decision):** Saanvi rates visual on C1–C4 and audio on non-semantic "
                    "aspects only. Text is not inspected."),
        (None, f"Saanvi rates 200 pairs ({sa_window})."),
        ("230f609", "**Scoring of Saanvi’s ratings:** unsound."),
        ("57d065f", "Post-hoc diagnostics script, committed before it ran and labelled as not pre-registered."),
        ("9d07bb8", "**Amendment 2 (Mandarin-fluent evaluator):** all 300 pairs under the original protocol, visual "
                    "agreement with Saanvi (κ), and checks before scoring."),
        (None, f"The evaluator rates 300 pairs ({ev_window})."),
        ("6ebe135", "The first evaluator export failed the completeness check (one blank cell, T007 C2), so nothing "
                    "was scored."),
        (None, f"The evaluator fills the blank cell ({ist(t007)}). A cell-by-cell comparison shows nothing else changed."),
        ("b5e71ff", "**Scoring of the evaluator’s ratings:** unsound."),
    ]:
        rows.append([git_date(c) if c else "—", f"`{c}`" if c else "(rating)", what])
    doc.table(rows, [17, 10, 73], aligns="lll", size=17)

    # ----------------------------------------------------------------------------- 3. setup
    doc.h1("3. Inspection setup")
    doc.caption("Table 3. The sample")
    tr, va = int(split_counts["train"].sum()), int(split_counts["valid"].sum())
    doc.table([
        ["Item", "Value"],
        ["Pairs", "300: 100 per modality (text T001–T100, audio A001–A100, visual V001–V100)"],
        ["Source", f"P14 candidates for **training and validation originals only**, so no test rows: {tr} train and "
                   f"{va} validation (text {split_counts.loc['text', 'train']}/{split_counts.loc['text', 'valid']}, "
                   f"audio {split_counts.loc['audio', 'train']}/{split_counts.loc['audio', 'valid']}, visual "
                   f"{split_counts.loc['visual', 'train']}/{split_counts.loc['visual', 'valid']})"],
        ["Draw", "Fixed seed `derive_seed(0, \"P15\", modality)`, 100 per modality without replacement"],
        ["Pair list", f"`results/p15_manual_inspection/inspection_pairs.csv`, SHA-256 `{d['pairs_sha']}`"],
        ["Blinding", "Raters saw both clips (the evaluator also saw both transcripts). They did not see labels, "
                     "distances, matching scores or the selection stage."],
    ], [14, 86], bold_first=True)
    doc.caption("Table 4. The four criteria, each rated yes / partly / no")
    doc.table([
        ["", "Criterion", "Rate “yes” when, for the target modality …"],
        ["C1", "Target sentiment changes", "the candidate expresses a clearly different sentiment through that modality "
                                           "alone: the words (text), the tone of voice (audio), the facial expression (visual)"],
        ["C2", "Unrelated content minimally changed", "apart from sentiment, the content is comparable: a similar kind of "
                                                      "utterance or topic, a similar kind of speech, a comparable face shot"],
        ["C3", "Nuisance and context minimized", "the speaker, recording conditions, background, framing, lighting and "
                                                 "face size are similar"],
        ["C4", "No obvious cross-modal inconsistency", "putting the candidate’s target modality together with the "
                                                       "original’s other two would not be obviously incoherent (e.g. "
                                                       "words that cannot belong to the scene, a voice of a different "
                                                       "gender from the person on screen, a face that cannot be the speaker)"],
    ], [5, 25, 70], bold_first=True)
    doc.caption("Table 5. Decision rules (fixed in the original protocol and unchanged)")
    doc.table([
        ["Level", "Rule"],
        ["Pair", "**Unsuccessful** if any criterion is “no”. **Successful** only if all four are “yes”. Otherwise "
                 "**partially successful**."],
        ["Modality", "Unsuccessful share ≤ 30%: **sound**. Above 50%: **unsound**. In between: **needs judgement**."],
        ["P15", "Sound only if every rated modality is sound."],
    ], [14, 86], bold_first=True)
    doc.caption("Table 6. Who rated what")
    doc.table([
        ["", "Saanvi (Amendment 1)", "Mandarin-fluent evaluator (Amendment 2)"],
        ["Mandarin", "Not a speaker", "Fluent; designated by the team"],
        ["Text", "Not inspected (limitation)", "C1–C4, with both transcripts"],
        ["Audio", "C1–C4 on non-semantic aspects only: emotional tone, prosody and speaking style, voice and recording, "
                  "voice–face fit. The spoken content was not assessed.", "C1–C4, including what is said"],
        ["Visual", "C1–C4", "C1–C4"],
        ["Pairs rated", "200 (audio and visual)", "300"],
        ["P15 rule", "Sound only if visual and audio are both sound", "Sound only if text, audio and visual are all sound"],
    ], [14, 43, 43], bold_first=True)
    doc.note("Lip synchronisation was not judged for audio, because a different utterance never matches the lips. Both "
             "raters worked independently. The analysis tooling (Claude Code) prepared the material and scored the "
             "exports mechanically. It rated no pair. Three exports received on 2026-10-15 that copied Saanvi’s answers "
             "(caused by a fault in the rating page, since fixed) were archived and never used.")

    # ----------------------------------------------------------------------------- 4. results
    doc.h1("4. Results")
    doc.caption("Table 7. Outcome by rater and modality (share of 100 pairs)")
    rows = [["Rater", "Modality", "Successful", "Partially successful", "Unsuccessful", "Outcome"]]
    for m in MODS:
        s = a2[m]["share"]
        rows.append(["Evaluator" if m == "text" else "", m.capitalize(), pct(s["successful"]),
                     pct(s["partially successful"]), f"**{pct(s['unsuccessful'])}**", a2[m]["outcome"]])
    rows.append([("**Evaluator overall: " + d["a2"]["outcome_original_protocol"] + "**", 6)])
    for m, lab in (("visual", "Visual"), ("audio", "Audio (non-semantic)")):
        s = a1[m]["share"]
        rows.append(["Saanvi" if m == "visual" else "", lab, pct(s["successful"]), pct(s["partially successful"]),
                     f"**{pct(s['unsuccessful'])}**", a1[m]["outcome"].replace("NEEDS-JUDGEMENT", "needs judgement")])
    rows.append(["", "Text", "—", "—", "—", "not inspected"])
    rows.append([("**Saanvi overall: " + d["a1"]["outcome"] + "**", 6)])
    doc.table(rows, [16, 22, 14, 18, 15, 15], aligns="llcccl", fills={4: "F2F2F2", 8: "F2F2F2"})
    doc.caption("Table 8. Answers per criterion: yes / partly / no (out of 100 pairs)")
    rows = [["Criterion", "Evaluator text", "Evaluator audio", "Evaluator visual", "Saanvi audio (non-semantic)", "Saanvi visual"]]
    for c, lab in zip(CRIT, ["C1 target sentiment changes", "C2 unrelated content minimal", "C3 nuisance minimal",
                             "C4 no cross-modal inconsistency"]):
        rows.append([lab] + [ypn(a2[m]["criteria"][c]) for m in MODS]
                    + [ypn(a1["audio"]["criteria"][c]), ypn(a1["visual"]["criteria"][c])])
    doc.table(rows, [27, 14, 14, 14, 17, 14], aligns="lccccc", bold_first=True)
    doc.caption("Table 9. Verdict per modality")
    doc.table([
        ["Modality", "Verdict"],
        ["Text", f"**Unsound.** The evaluator found {unsucc['text']}% unsuccessful. The replacement sentence usually "
                 f"differs in content and context (C2 “no” in {a2['text']['criteria'][CRIT[1]]['no']}, C3 “no” in "
                 f"{a2['text']['criteria'][CRIT[2]]['no']}). Saanvi did not inspect text."],
        ["Audio", f"**Unsound.** The evaluator found {unsucc['audio']}% unsuccessful. Saanvi judged only non-semantic "
                  f"aspects and found {a1['audio']['count']['unsuccessful']}% (needs judgement)."],
        ["Visual", f"**Unsound for both raters:** {unsucc['visual']}% (evaluator) and "
                   f"{a1['visual']['count']['unsuccessful']}% (Saanvi) unsuccessful."],
    ], [14, 86], bold_first=True)

    # ----------------------------------------------------------------------------- 5. robustness
    doc.h1("5. Robustness checks (post-hoc)")
    doc.box(para("**POST-HOC, NOT PRE-REGISTERED.** These tables are counted directly from the committed per-pair "
                 "results (`evaluator_results.csv`, `inspection_results.csv`) and P14’s committed `candidates.csv`. "
                 "None of them can change the P15 outcome. The only exception is the κ values in Table 13, which "
                 "Amendment 2 pre-registered as descriptive.", size=18, after=40), "FFF4E5", "C77700")
    labels = [("Evaluator", "text"), ("Evaluator", "audio"), ("Evaluator", "visual"), ("Saanvi", "audio"), ("Saanvi", "visual")]
    lab = lambda r, m: f"{r} · {m}" + (" (non-semantic)" if (r, m) == ("Saanvi", "audio") else "")  # noqa: E731
    doc.caption("Table 10. How many criteria fail in each unsuccessful pair")
    rows = [["Rater · modality", "Unsuccessful pairs", "1 “no”", "2 “no”", "3 “no”", "4 “no”"]]
    for r, m in labels:
        n = t["n_no"][(r, m)]
        rows.append([lab(r, m), str(n["unsuccessful"]), str(n[1]), str(n[2]), str(n[3]), str(n[4])])
    doc.table(rows, [30, 16, 13, 13, 14, 14], aligns="lccccc")
    tot = {k: sum(t["n_no"][("Evaluator", m)][k] for m in MODS) for k in ("unsuccessful", 1, 3)}
    doc.p(f"Most of the evaluator’s unsuccessful pairs fail on three criteria ({tot[3]} of {tot['unsuccessful']}). Only "
          f"{tot[1]} fail on just one.")
    doc.caption("Table 11. Unsuccessful pairs if one criterion is ignored (out of 100; > 50 = unsound, ≤ 30 = sound)")
    rows = [["Rater · modality", "As scored", "Ignoring C1", "Ignoring C2", "Ignoring C3", "Ignoring C4"]]
    for r, m in labels:
        dr = t["drop"][(r, m)]
        rows.append([lab(r, m), f"**{dr['as scored']}**"] + [str(dr[c]) for c in CRIT])
    doc.table(rows, [30, 14, 14, 14, 14, 14], aligns="lccccc")
    ev_min = min(min(t["drop"][("Evaluator", m)][c] for c in CRIT) for m in MODS)
    ev_max = max(t["drop"][("Evaluator", m)]["as scored"] for m in MODS)
    doc.p(f"Ignoring a criterion means a “no” on it no longer fails the pair. **The evaluator’s verdict does not hinge "
          f"on any single criterion:** whichever one is ignored, {ev_min}–{ev_max} of 100 pairs stay unsuccessful. "
          f"**Saanvi’s visual verdict does:** ignoring C4 brings it to {t['drop'][('Saanvi', 'visual')][CRIT[3]]}, which "
          f"is in the needs-judgement band. Her visual “unsound” therefore rests on C4 alone (the face does not fit the "
          f"person speaking). The evaluator’s rests on C2, C3 and C4 together.")
    doc.caption("Table 12. Same-video against cross-video candidates (counts of pairs)")
    rows = [["Rater · modality", "Candidate source", "Pairs", "Unsuccessful", "C2 “no”", "C3 “no”", "C4 “no”"]]
    fills = {}
    for i, (r, m) in enumerate(labels):
        for j, src in enumerate(("same video", "cross-video")):
            s = t["source"][(r, m)][src]
            rows.append([lab(r, m) if j == 0 else "", src, str(s["n"]),
                         f"{s['unsuccessful']} ({round(100 * s['unsuccessful'] / s['n'])}%)"]
                        + [f"{s[c]} ({round(100 * s[c] / s['n'])}%)" for c in CRIT[1:]])
            if i % 2:
                fills[len(rows) - 1] = "F7F7F7"
    doc.table(rows, [26, 14, 8, 14, 12.5, 12.5, 13], aligns="llccccc", fills=fills)
    ev_same = [round(100 * t["source"][("Evaluator", m)]["same video"]["unsuccessful"]
                     / t["source"][("Evaluator", m)]["same video"]["n"]) for m in MODS]
    ev_cross = [round(100 * t["source"][("Evaluator", m)]["cross-video"]["unsuccessful"]
                      / t["source"][("Evaluator", m)]["cross-video"]["n"]) for m in MODS]
    sa_gap = {m: [round(100 * t["source"][("Saanvi", m)][k]["unsuccessful"] / t["source"][("Saanvi", m)][k]["n"])
                  for k in ("same video", "cross-video")] for m in ("visual", "audio")}
    doc.p(f"For the evaluator, same-video candidates do better, mostly on C3 (speaker, recording and scene). They are "
          f"still mostly unsuccessful ({min(ev_same)}–{max(ev_same)}%), and cross-video candidates almost always are "
          f"({min(ev_cross)}–{max(ev_cross)}%). For Saanvi the gap is small: visual {sa_gap['visual'][0]}% against "
          f"{sa_gap['visual'][1]}%, audio {sa_gap['audio'][0]}% against {sa_gap['audio'][1]}%. Choosing from the same "
          f"video softens the problem but does not remove it.")
    doc.caption("Table 13. Inter-rater agreement on visual (the only modality both raters judged on the same criteria)")
    vt = t["verdicts"]
    get = lambda r, c: int(vt.loc[r, c]) if (r in vt.index and c in vt.columns) else 0  # noqa: E731
    rows = [["", "Cohen’s κ [95% CI]", "Observed agreement", "Saanvi “no”", "Evaluator “no”"]]
    for c in CRIT:
        k = kap[c]
        rows.append([CNAME[c], f"{kfmt(k['kappa'])} [{kfmt(k['ci95'][0])}, {kfmt(k['ci95'][1])}]",
                     pct(k["observed_agreement"]), str(a1["visual"]["criteria"][c]["no"]),
                     str(a2["visual"]["criteria"][c]["no"])])
    k = kap["overall"]
    rows.append(["Overall class", f"{kfmt(k['kappa'])} [{kfmt(k['ci95'][0])}, {kfmt(k['ci95'][1])}]",
                 pct(k["observed_agreement"]), f"{a1['visual']['count']['unsuccessful']} unsuccessful",
                 f"{a2['visual']['count']['unsuccessful']} unsuccessful"])
    doc.table(rows, [18, 26, 18, 19, 19], aligns="lcccc", bold_first=True)
    both = get("unsuccessful", "unsuccessful")
    doc.p(f"**On the verdict they agree.** Both raters call the same {both} of 100 visual pairs unsuccessful. In "
          f"{get('unsuccessful', 'partially successful')} pairs Saanvi said unsuccessful and the evaluator partially "
          f"successful, and in {get('partially successful', 'unsuccessful')} the reverse. κ is low "
          f"({kfmt(k['kappa'])}) because almost every pair is unsuccessful for both raters, which leaves little to agree "
          f"on beyond chance. **On the reasons they do not.** Saanvi seldom said “no” to C2 "
          f"({a1['visual']['criteria'][CRIT[1]]['no']}) but almost always to C4 ({a1['visual']['criteria'][CRIT[3]]['no']}). "
          f"The evaluator said “no” to C2 in {a2['visual']['criteria'][CRIT[1]]['no']} pairs and to C4 in "
          f"{a2['visual']['criteria'][CRIT[3]]['no']}. Per-criterion κ is {kfmt(min(kap[c]['kappa'] for c in CRIT))}–"
          f"{kfmt(max(kap[c]['kappa'] for c in CRIT))}. Audio is not compared, because Saanvi judged different aspects "
          f"of it.")

    # ----------------------------------------------------------------------------- 6. interpretation
    doc.h1("6. Interpretation")
    doc.h2("6.1 What P15 shows")
    doc.bullets([
        f"**The sentiment does change.** The evaluator answered C1 “yes” in {c1yes[0]} (text), {c1yes[1]} (audio) and "
        f"{c1yes[2]} (visual) of 100 pairs.",
        f"**Replacing a whole clip changes much more than the sentiment.** C2 (unrelated content) was “no” in "
        f"{rng(CRIT[1], 'no')} pairs per modality, C3 (speaker, recording, scene) in {rng(CRIT[2], 'no')}, and C4 (fit "
        f"with the other modalities) in {rng(CRIT[3], 'no')}.",
        "**Same-video candidates help but do not fix it** (Table 12)."])
    doc.h2("6.2 Set against P13: both sides of the trade-off")
    ref = [p13[(m, "reference", "valid_vs_test")]["mmd2"] for m in MODS]
    mean = {m: p13[(m, "mean", "train_mean")]["mmd2"] for m in MODS}
    noise = {m: p13[(m, "noise", "medium")]["mmd2"] for m in MODS}
    doc.caption("Table 14. Distance from natural data (P13, test set, MMD²) against human-judged minimality (P15)")
    doc.table([
        ["Intervention", "What it keeps", "MMD² text / audio / visual", "Human-judged minimal?"],
        ["Zero masking", "Everything except the target modality, which is set to zero",
         " / ".join(f"{zero[m]:.2f}" for m in MODS), "Minimal by construction: nothing else changes"],
        ["Mean replacement", "As above, with the training mean", " / ".join(f"{mean[m]:.2f}" for m in MODS), "As above"],
        ["Noise (medium)", "As above, with added noise", " / ".join(f"{noise[m]:.2f}" for m in MODS), "As above"],
        ["Proposed natural replacement", "A real training clip in place of the target modality",
         "Measured in P16 (G1); not yet known", f"**No:** {min(unsucc.values())}–{max(unsucc.values())}% unsuccessful"],
    ], [21, 30, 22, 27], aligns="llcl", bold_first=True)
    doc.note(f"Reference: validation set against test set, MMD² between {f4(min(ref))} and {f4(max(ref))}, i.e. "
             f"about zero. MMD² values are from results/p13_distribution_shift/shift.json.")
    doc.p(f"Zero masking changes nothing but the target modality, so it is as minimal as an intervention can be. Yet P13 "
          f"places it far from natural data: MMD² {zero['text']:.2f} (text), {zero['audio']:.2f} (audio) and "
          f"{zero['visual']:.2f} (visual), against about zero between validation and test. The proposed replacement is "
          f"the opposite case. It is natural by construction, but P15 shows that it changes far more than the intended "
          f"attribute. The problem statement frames the study around the faithfulness–plausibility dilemma (§1), and "
          f"P13 and P15 together show both sides of it on CH-SIMS. The intervention that changes least is the least "
          f"natural, and the natural one changes more than intended. Neither result says which matters more for "
          f"attribution. P16–P20 measure that.")
    doc.h2("6.3 What P15 does not show")
    doc.table([
        ["Question", "Why P15 cannot answer it", "Where it is tested"],
        ["Is the replacement minimal in the model’s representation?", "The model sees pooled feature vectors, not "
         "clips. The raters judged the clips.", "P17 (G2): target change against non-target drift, compared with a "
                                                "random replacement"],
        ["Does the replacement carry information from the other modalities (leakage)?",
         "C4 is a judgement of perceived coherence, not a measure of leaked information.",
         "P18 (G3): frozen cross-modal probes, compared with a random replacement"],
        ["Is the replaced input closer to natural data than zero, mean or noise?", "P15 does not measure "
                                                                                    "distribution shift.",
         "P16 (G1): MMD² and k-NN shift against the conventional interventions"],
        ["Are the resulting contribution estimates more stable or valid?", "This is outside P15’s scope.",
         "From P20 (gates G4–G6)"],
    ], [31, 36, 33], bold_first=True)

    # ----------------------------------------------------------------------------- 7. limitations
    doc.h1("7. Limitations")
    doc.table([
        ["Limitation", "Effect on the conclusion"],
        ["**One Mandarin-fluent rater.** Text, and the content of speech, were judged by one person. There is no "
         "agreement measure for them.",
         f"The margin is large. To bring any modality to 50% or below, at least {lo_needed} of its 100 pairs would have "
         f"to be reclassified. The individual criterion rates are still one person’s view."],
        ["**The strict any-“no” rule.** One “no” fails a pair (pre-registered).",
         f"The evaluator’s result holds whichever criterion is ignored ({ev_min}–{ev_max} unsuccessful, Table 11). "
         f"Saanvi’s visual result depends on C4."],
        ["**Saanvi is not a Mandarin speaker.** Her audio ratings exclude content, and text is not covered.",
         "Her result is a partial check, and the evaluator’s is the full-scope one. The two disagree on the reasons "
         "(Table 13)."],
        ["**The evaluator was added after the first result.** Amendment 2 was committed after Saanvi’s result was known.",
         "The criteria and rules are those of the original protocol, unchanged. Both results are reported, and neither "
         "replaces the other."],
        ["**P14 computed descriptive statistics on test rows.** Its report gives per-split selection statistics for the "
         "457 test originals: same-video share, fallback share, weak-match share, median distance, distinct candidates "
         "and maximum reuse. It also gives two seeded test examples per modality (Supplementary S2).",
         "No test labels were used. δ and ε were chosen on train/validation before generation, and the P15 sample "
         "excludes test rows. These test statistics were visible before P15, but no P15 decision used them. The "
         "P16 reuse cut-off will use train/validation reuse only."],
        ["**The evaluator package was shared for research annotation only.** A private copy of the 430 sampled CH-SIMS "
         "clips and their transcripts went to one evaluator, who was told to delete it after rating (team decision on #16).",
         "It was not a public redistribution, but the paper’s data statement should say so."],
    ], [50, 50], keep=False)

    # ----------------------------------------------------------------------------- appendix
    doc.h1("Appendix A. Example pairs")
    doc.p("**Selection rule (fixed, not by quality).** For each modality, two pairs were chosen from the evaluator’s classes:")
    doc.bullets([
        "the first pair by pair ID that the evaluator rated unsuccessful",
        "the first pair by pair ID in the evaluator’s best class for that modality: the single fully successful pair "
        "(text), or the first partially successful pair where no pair was successful (audio, visual)"])
    doc.p(f"Excerpts are the first {EXCERPT_CHARS} characters of each CH-SIMS transcript. Full transcripts and clips are "
          "not reproduced (licence). The English glosses are rough translations by the report tooling and were **not "
          "checked by a Mandarin speaker**. For audio and visual pairs the raters judged the voice or the face, so the "
          "transcript is context only. Ratings are given as C1 · C2 · C3 · C4 → class.")
    cand = d["cand"].set_index(["id", "modality"])
    sa_idx = sa.set_index("pair_id")
    rows = [["Pair", "Original → candidate", "Transcript excerpts (original / candidate)", "Evaluator", "Saanvi"]]
    short = {"successful": "successful", "partially successful": "partially successful", "unsuccessful": "unsuccessful"}

    def rate(r) -> str:
        if r["overall"] == "not inspected":
            return "not inspected"
        return " · ".join(r[c] for c in CRIT) + " → " + short[r["overall"]]

    def exc(sid: str) -> str:
        s = d["tx"][sid].strip()
        return s[:EXCERPT_CHARS] + ("…" if len(s) > EXCERPT_CHARS else "")

    for m in MODS:
        dm = ev[ev.modality == m].sort_values("pair_id")
        first_bad = dm[dm.overall == "unsuccessful"].iloc[0]
        best = dm[dm.overall == "successful"]
        second = (best if len(best) else dm[dm.overall == "partially successful"]).iloc[0]
        for r in (first_bad, second):
            c = cand.loc[(r.original_id, m)]
            where = "same video" if c.same_video == "True" else "cross-video"
            rows.append([f"**{r.pair_id}**\n{m}", f"`{r.original_id}`\n→ `{r.candidate_id}`\n({r.original_split}; {where})",
                         f"O: {exc(r.original_id)}\n“{GLOSS[r.original_id]}”\nC: {exc(r.candidate_id)}\n“{GLOSS[r.candidate_id]}”",
                         rate(r), rate(sa_idx.loc[r.pair_id])])
    doc.table(rows, [8, 23, 37, 16, 16], aligns="lllll", size=16, keep=False)
    doc.note("O = original, C = candidate. Ratings are copied from results/p15_manual_inspection/evaluator_results.csv and "
             "inspection_results.csv.")

    doc.h1("Appendix B. Sources")
    doc.table([
        ["What", "Committed file"],
        ["Evaluator outcome, criteria, κ", "`results/p15_manual_inspection/evaluator_summary.json`, `evaluator_report.md`"],
        ["Saanvi outcome and criteria", "`results/p15_manual_inspection/summary.json`, `report.md`"],
        ["Per-pair ratings (post-hoc tables, appendix)", "`results/p15_manual_inspection/evaluator_results.csv`, "
                                                         "`inspection_results.csv`"],
        ["Saanvi post-hoc diagnostics (cross-checked)", "`results/p15_manual_inspection/posthoc_diagnostics.json`"],
        ["Sample", "`results/p15_manual_inspection/inspection_pairs.csv`"],
        ["Candidate source (same video or not), same-video shares", "`results/p14_candidate_replacements/candidates.csv`, "
                                                                   "`candidates.json`"],
        ["MMD² of the conventional interventions", "`results/p13_distribution_shift/shift.json`"],
        ["Protocol and amendments", "`interventions/INSPECTION_PROTOCOL.md`"],
        ["Method and gates", "`interventions/CANDIDATE_SPEC.md`, `analysis/GATE_CRITERIA.md`"],
        ["Run history", "`paper/experiment_log/P15.md`"],
        ["This report", "`paper/supervisor/build_p15_inspection_report.py` rebuilds it from the files above"],
    ], [38, 62], bold_first=True, size=16)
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
