"""P15: score the HUMAN inspector's ratings with the pre-registered rules (interventions/INSPECTION_PROTOCOL.md,
with Amendment 1: visual rated on C1-C4, audio on non-semantic aspects only, text not inspected).

Run only after the inspector has exported data/processed/p15_inspection/inspection_ratings.csv.

    .venv/Scripts/python -m experiments.p15_score_inspection

Writes results/p15_manual_inspection/{inspection_results.csv, summary.json, report.md} and
figures/p15_manual_inspection/inspection_outcome.png.
inspection_results.csv holds pair/sample ids, the inspector's ratings and the computed class (no transcripts).
"""
from __future__ import annotations

import argparse
import sys
from typing import Any

import pandas as pd

from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir

PROMPT, SLUG = "P15", "manual_inspection"
RATINGS = PROJECT_ROOT / "data" / "processed" / "p15_inspection" / "inspection_ratings.csv"
CRIT = ["c1_target_changes", "c2_unrelated_minimal", "c3_nuisance_minimal", "c4_no_crossmodal_inconsistency"]
VALID = {"yes", "partly", "no"}
CLASSES = ("successful", "partially successful", "unsuccessful")
INSPECTED = ("visual", "audio")  # Amendment 1
SCOPE = {
    "visual": "C1-C4 as pre-registered",
    "audio": "non-semantic aspects only (Amendment 1); semantic speech content: not assessed — requires a fluent Mandarin evaluator",
    "text": "not inspected manually (Amendment 1); recorded as a limitation",
}
LABEL = {"visual": "visual", "audio": "audio (non-semantic aspects only)", "text": "text"}
LIMITATIONS = [
    "The Mandarin text was not inspected manually and the semantic content of the Mandarin speech was not assessed: "
    "P15 is not a semantic validation of the Mandarin text or speech.",
    "Semantic minimality and cross-modal leakage are validated quantitatively in P17 (G2) and P18 (G3).",
    "An audio 'successful' pair means the voice's emotion changes while speaking style, voice, recording and voice-face "
    "fit stay comparable; it says nothing about whether the meaning of what is said is comparable.",
    "One rater, who is not a Mandarin speaker; no inter-rater agreement.",
]
INK, INK_2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
# Ordinal blue ramp (steps 250 / 450 / 650): darker = worse.
SHADES = {"successful": "#86b6ef", "partially successful": "#2a78d6", "unsuccessful": "#104281",
          "yes": "#86b6ef", "partly": "#2a78d6", "no": "#104281"}


def classify(r: pd.Series) -> str:
    """Overall class, computed from C1-C4 exactly as pre-registered."""
    if r["c1_target_changes"] == "no" or any(r[c] == "no" for c in CRIT[1:]):
        return "unsuccessful"
    if r["c1_target_changes"] == "yes" and all(r[c] == "yes" for c in CRIT[1:]):
        return "successful"
    return "partially successful"


def soundness(unsuccessful_share: float) -> str:
    if unsuccessful_share <= 0.30:
        return "sound"
    if unsuccessful_share > 0.50:
        return "unsound"
    return "NEEDS-JUDGEMENT"


def overall_outcome(outcomes: list[str]) -> str:
    """Amendment 1: sound if visual and audio (non-semantic) are both sound; unsound if either is unsound."""
    if all(o == "sound" for o in outcomes):
        return "sound"
    return "unsound" if "unsound" in outcomes else "NEEDS-JUDGEMENT"


def score(ratings: pd.DataFrame, pairs: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    ratings = ratings.copy()
    for c in ("notes", "inspector"):
        if c not in ratings:
            ratings[c] = ""
    df = pairs.merge(ratings[["pair_id", *CRIT, "notes", "inspector"]], on="pair_id", how="left")
    for c in [*CRIT, "notes", "inspector"]:
        df[c] = df[c].fillna("").astype(str).str.strip()
    for c in CRIT:
        df[c] = df[c].str.lower()
    inspected = df["modality"].isin(INSPECTED)
    if df.loc[~inspected, CRIT].ne("").to_numpy().any():
        raise ValueError("text pairs have ratings, but Amendment 1 says text is not inspected manually")
    missing = df[inspected & ~df[CRIT].isin(VALID).all(axis=1)]["pair_id"].tolist()
    if missing:
        raise ValueError(f"{len(missing)} pairs are not fully rated (yes/partly/no): {missing[:10]} ...")
    df["overall"] = "not inspected"
    df.loc[inspected, "overall"] = df[inspected].apply(classify, axis=1)
    df["scope"] = df["modality"].map(SCOPE)
    out: dict[str, Any] = {"inspector": sorted(set(df["inspector"]) - {""}), "per_modality": {}}
    for m in (*INSPECTED, "text"):
        d = df[df["modality"] == m]
        entry: dict[str, Any] = {"label": LABEL[m], "n": int(len(d)), "scope": SCOPE[m]}
        if m in INSPECTED:
            share = d["overall"].value_counts(normalize=True)
            entry["share"] = {k: float(share.get(k, 0.0)) for k in CLASSES}
            entry["count"] = {k: int((d["overall"] == k).sum()) for k in CLASSES}
            entry["criteria"] = {c: {v: int((d[c] == v).sum()) for v in ("yes", "partly", "no")} for c in CRIT}
            entry["outcome"] = soundness(entry["share"]["unsuccessful"])
        else:
            entry["outcome"] = "not inspected"
        out["per_modality"][m] = entry
    out["outcome"] = overall_outcome([out["per_modality"][m]["outcome"] for m in INSPECTED])
    out["limitations"] = LIMITATIONS
    return df, out


def plot(summary: dict[str, Any], path, modalities: tuple[str, ...] = INSPECTED,
         title: str = "P15 manual inspection: visual (C1–C4) and audio (non-semantic aspects only); text not inspected") -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (a, b) = plt.subplots(1, 2, figsize=(13, 2.6 + 0.9 * len(modalities)), facecolor=SURFACE, gridspec_kw={"width_ratios": [1, 1.3]})
    pm = summary["per_modality"]

    def bars(ax, rows, keys, shares):
        for y, (label, entry) in enumerate(rows):
            left = 0.0
            for k in keys:
                w = shares(entry)[k]
                ax.barh(y, w, left=left, height=0.62, color=SHADES[k], edgecolor=SURFACE, linewidth=2,
                        label=k if y == 0 else None)
                if w >= 0.06:
                    ax.text(left + w / 2, y, f"{w:.0%}", ha="center", va="center", fontsize=8,
                            color=INK if SHADES[k] == "#86b6ef" else "#ffffff")
                left += w
        ax.set_yticks(range(len(rows)), [r[0] for r in rows])
        ax.invert_yaxis()
        ax.set_xlim(0, 1)
        ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
        ax.set_facecolor(SURFACE)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color(AXIS)
        ax.tick_params(colors=MUTED, labelsize=8, length=0)
        for t in ax.get_yticklabels():
            t.set_color(INK_2)
        ax.legend(frameon=False, fontsize=8, labelcolor=INK_2, ncol=3, loc="lower left", bbox_to_anchor=(0, 1.0))

    rows = [(pm[m]["label"], pm[m]) for m in modalities]
    bars(a, rows, ("unsuccessful", "partially successful", "successful"), lambda e: e["share"])
    for x, txt, ha in ((0.30, "sound ≤ 30% ", "right"), (0.50, " unsound > 50%", "left")):
        a.axvline(x, color=MUTED, linestyle="--", linewidth=1)
        a.text(x, 0.5, txt, color=MUTED, fontsize=7, va="center", ha=ha)
    a.set_title("Overall class (unsuccessful share decides soundness)", color=INK, fontsize=10, loc="left", pad=22)

    names = {"c1_target_changes": "C1 target changes", "c2_unrelated_minimal": "C2 unrelated minimal",
             "c3_nuisance_minimal": "C3 nuisance minimal", "c4_no_crossmodal_inconsistency": "C4 no inconsistency"}
    crit_rows = [(f"{m.capitalize()} · {names[c]}", {k: v / pm[m]["n"] for k, v in pm[m]["criteria"][c].items()})
                 for m in modalities for c in CRIT]
    bars(b, crit_rows, ("no", "partly", "yes"), lambda e: e)
    b.set_title("Ratings per criterion", color=INK, fontsize=10, loc="left", pad=22)
    fig.suptitle(title, x=0.01, ha="left", color=INK, fontsize=12)
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)


def report(summary: dict[str, Any]) -> str:
    pm = summary["per_modality"]
    L = ["# P15 — Manual inspection: results", "",
         f"Rater: {', '.join(summary['inspector']) or 'not recorded'} (a human; not a Mandarin speaker). "
         "Claude did not rate any pair. Classes are computed from C1–C4 by the pre-registered rule; "
         "scope per modality follows Amendment 1 of `interventions/INSPECTION_PROTOCOL.md` (supervisor decision).", "",
         f"## Outcome: **{summary['outcome']}**", "",
         "| Modality | n | Successful | Partially successful | Unsuccessful | Outcome |", "|---|---:|---:|---:|---:|---|"]
    for m in INSPECTED:
        s = pm[m]["share"]
        L.append(f"| {pm[m]['label']} | {pm[m]['n']} | {s['successful']:.0%} | {s['partially successful']:.0%} | "
                 f"{s['unsuccessful']:.0%} | {pm[m]['outcome']} |")
    L.append(f"| text | {pm['text']['n']} drawn | – | – | – | not inspected (limitation) |")
    L += ["", "| Criterion | " + " | ".join(f"{pm[m]['label']} yes / partly / no" for m in INSPECTED) + " |", "|---|---|---|"]
    for c in CRIT:
        L.append(f"| {c} | " + " | ".join("{yes} / {partly} / {no}".format(**pm[m]["criteria"][c]) for m in INSPECTED) + " |")
    L += ["", "Semantic speech content of the audio pairs: not assessed — requires a fluent Mandarin evaluator.", "",
          "Soundness rule (pre-registered): unsuccessful ≤ 30% sound; > 50% unsound; otherwise NEEDS-JUDGEMENT. "
          "P15 is sound only if visual and audio (non-semantic) are both sound (Amendment 1).", "", "## Limitations", ""]
    L += [f"- {x}" for x in summary["limitations"]]
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description="P15: score the human inspection"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "score", config) as run:
        out = output_dir("results", PROMPT, SLUG)
        pairs = pd.read_csv(out / "inspection_pairs.csv", dtype=str)
        ratings = pd.read_csv(RATINGS, dtype=str, encoding="utf-8-sig", keep_default_na=False)
        df, summary = score(ratings, pairs)
        df.to_csv(out / "inspection_results.csv", index=False, lineterminator="\n")
        write_json(out / "summary.json", {"run_id": run.run_id, "protocol": "interventions/INSPECTION_PROTOCOL.md (Amendment 1)", **summary})
        (out / "report.md").write_text(report(summary), encoding="utf-8")
        plot(summary, output_dir("figures", PROMPT, SLUG) / "inspection_outcome.png")
        run.logger.info("P15 outcome: %s %s", summary["outcome"], {m: v["outcome"] for m, v in summary["per_modality"].items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
