"""P14: generate the distribution-preserving counterfactual candidates exactly as in interventions/CANDIDATE_SPEC.md.

For every usable original (train, valid, test) and every target modality: the proposed candidate (with stage,
distance, matching score, weak-match flag, direction, eligible-pool size) and the random-replacement reference
(CANDIDATE_SPEC section 7). Label-based checks are computed on TRAIN/VALID originals only (descriptive); test
originals get only selection statistics; their semantic evaluation is P17's job.

    .venv/Scripts/python -m experiments.p14_candidate_replacements

Writes results/p14_candidate_replacements/{candidates.csv, selection_probes.json, candidates.json, report.md}
(ids, distances and flags only: no labels or transcripts) and figures/p14_candidate_replacements/.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

import numpy as np
import pandas as pd

from common import ch_sims
from common import features as F
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed
from experiments.p14_spec_evidence import ALPHAS, build
from interventions.counterfactual import LABEL_KEY, MODALITIES, CandidateSelector, fit_probe

PROMPT, SLUG, TITLE = "P14", "candidate_replacements", "Build candidate counterfactual replacements"
DELTA, EPSILON = 0.4, 0.4  # CANDIDATE_SPEC.md section 5
INK, INK_2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: {TITLE}"))
    config = config_from_args(parser.parse_args(argv))
    with Run(PROMPT, SLUG, "candidates", config) as run:
        log = run.logger
        out_dir = output_dir("results", PROMPT, SLUG)
        evidence = json.loads((out_dir / "spec_evidence.json").read_text(encoding="utf-8"))
        assert evidence["decision"] == {"delta": DELTA, "epsilon": EPSILON, "epsilon_rule_met": True, "coverage_min": 0.8}
        manifest = F.load_manifest()
        z = F.load_pooled("z")
        labels = F.load_labels(manifest)
        masks = {s: F.usable(manifest, s) for s in ("train", "valid", "test")}
        sigma = json.loads((PROJECT_ROOT / "results/p13_distribution_shift/shift.json").read_text(encoding="utf-8"))["bandwidth"]

        # frozen selection probes (train fit, validation alpha) -- identical procedure to the evidence run
        probes, probe_info = {}, {}
        for m in MODALITIES:
            k = LABEL_KEY[m]
            probes[k], probe_info[m] = fit_probe(z[m][masks["train"]], labels[k].to_numpy()[masks["train"]],
                                                 z[m][masks["valid"]], labels[k].to_numpy()[masks["valid"]], ALPHAS)
            assert probe_info[m]["alpha"] == evidence["probe"][m]["alpha"]
        pred = {k: probes[k].predict(z[m]) for m, k in LABEL_KEY.items()}
        with open(out_dir / "selection_probes.json", "w", encoding="utf-8", newline="\n") as f:
            json.dump({m: {"target": LABEL_KEY[m], "alpha": probe_info[m]["alpha"], "valid_pearson": probe_info[m]["valid_pearson"],
                           "coef": probes[LABEL_KEY[m]].coef_.tolist(), "intercept": float(probes[LABEL_KEY[m]].intercept_)}
                       for m in MODALITIES}, f)
            f.write("\n")

        pool, extra, train_rows = build(manifest, labels, z)  # pool = usable training rows, training labels only
        selector = CandidateSelector(z, pool, sigma, DELTA, EPSILON)
        ids = manifest["id"].to_numpy()
        usable_rows = np.flatnonzero(masks["train"] | masks["valid"] | masks["test"])
        rows = []
        for m in MODALITIES:
            rng = np.random.default_rng(derive_seed(0, "P14-random", m))
            for row in usable_rows:  # manifest order
                dup = set(np.flatnonzero((z[m][train_rows] == z[m][row]).all(axis=1)).tolist())
                exclude = {int(row)} | {int(train_rows[i]) for i in dup}
                r = selector.select(int(row), m, manifest.at[row, "video_id"], int(manifest.at[row, "text_tokens"]),
                                    float(extra["duration"][row]), {k: float(pred[k][row]) for k in ("T", "A", "V")}, exclude)
                allowed = np.array([t for t in train_rows if t not in exclude])
                rand = int(allowed[rng.integers(0, len(allowed))])
                c = r["candidate_row"]
                rows.append({"id": ids[row], "split": manifest.at[row, "split"], "modality": m,
                             "candidate_id": None if c is None else ids[c], "stage": r["stage"],
                             "same_video": None if c is None else bool(manifest.at[c, "video_id"] == manifest.at[row, "video_id"]),
                             "distance": round(r["distance"], 6), "matching_score": round(r["matching_score"], 6),
                             "weak_match": r["weak_match"], "direction": int(r["direction"]), "n_eligible": r["n_eligible"],
                             "random_candidate_id": ids[rand],
                             "random_distance": round(float(np.linalg.norm(z[m][rand].astype(np.float64) - z[m][row])), 6)})
        cand = pd.DataFrame(rows)
        cand.to_csv(out_dir / "candidates.csv", index=False, lineterminator="\n")

        summary: dict[str, Any] = {}
        for m in MODALITIES:
            for split in ("train", "valid", "test"):
                d = cand[(cand["modality"] == m) & (cand["split"] == split)]
                s = {"n": int(len(d)), "missing": int(d["candidate_id"].isna().sum()),
                     "stage_share": d["stage"].value_counts(normalize=True).round(4).to_dict(),
                     "same_video_share": float(d["same_video"].mean()), "weak_match_share": float(d["weak_match"].mean()),
                     "distance_median": float(d["distance"].median()), "random_distance_median": float(d["random_distance"].median()),
                     "matching_score_median": float(d["matching_score"].median()),
                     "distinct_candidates": int(d["candidate_id"].nunique()),
                     "max_reuse": int(d["candidate_id"].value_counts().max())}
                if split in ("train", "valid"):  # descriptive label checks, never on test (P17 evaluates test)
                    key = LABEL_KEY[m]
                    lx = labels.set_index(manifest["id"])
                    o, c = lx.loc[d["id"]], lx.loc[d["candidate_id"]]
                    s["true_flip_rate"] = float((np.sign(o[key].to_numpy()) != np.sign(c[key].to_numpy())).mean())
                    s["true_target_change"] = float(np.abs(o[key].to_numpy() - c[key].to_numpy()).mean())
                summary.setdefault(m, {})[split] = s
                log.info("%-6s %-5s n %4d | S1 %.2f same-video %.2f weak %.2f | d %.2f (random %.2f) | distinct %d max reuse %d%s", m, split,
                         s["n"], s["stage_share"].get("S1_same_video", 0), s["same_video_share"], s["weak_match_share"], s["distance_median"],
                         s["random_distance_median"], s["distinct_candidates"], s["max_reuse"],
                         f" | flip {s['true_flip_rate']:.2f}" if "true_flip_rate" in s else "")

        examples = s2_examples(cand, manifest, labels)
        figs = figure(cand, output_dir("figures", PROMPT, SLUG))
        res = {"prompt": PROMPT, "title": TITLE, "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
               "git_commit": run.meta["environment"]["git"]["commit"], "spec": "interventions/CANDIDATE_SPEC.md",
               "delta": DELTA, "epsilon": EPSILON, "sigma": sigma, "probes": probe_info,
               "artifacts": {name: {"path": f"results/{PROMPT.lower()}_{SLUG}/{name}", "sha256": ch_sims.sha256_file(out_dir / name)}
                             for name in ("candidates.csv", "selection_probes.json")},
               "summary": summary, "s2_examples": examples, "figures": figs}
        write_json(out_dir / "candidates.json", res)
        write_report(out_dir / "report.md", res)
    return 0


def s2_examples(cand: pd.DataFrame, manifest: pd.DataFrame, labels: pd.DataFrame) -> list[dict[str, Any]]:
    """Two TEST originals per modality drawn with a fixed seed (no cherry-picking), for Supplementary S2."""
    lx = labels.set_index(manifest["id"])
    out = []
    for m in MODALITIES:
        d = cand[(cand["modality"] == m) & (cand["split"] == "test") & cand["candidate_id"].notna()].sort_values("id")
        pick = np.random.default_rng(derive_seed(0, "S2", m)).choice(len(d), size=2, replace=False)
        for _, r in d.iloc[sorted(pick)].iterrows():
            key = LABEL_KEY[m]
            out.append({"target": m, "original_id": r["id"], "candidate_id": r["candidate_id"], "stage": r["stage"],
                        "original_label": float(lx.at[r["id"], key]), "cf_label": float(lx.at[r["candidate_id"], key]),
                        "distance": float(r["distance"]), "matching_score": float(r["matching_score"])})
    return out


def figure(cand: pd.DataFrame, fig_dir) -> list[str]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(13, 4), facecolor=SURFACE)
    for ax, m in zip(axes, MODALITIES):
        ax.set_facecolor(SURFACE)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(AXIS)
        ax.tick_params(colors=MUTED, labelsize=8, length=0)
        ax.yaxis.grid(True, color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        d = cand[cand["modality"] == m]
        bins = np.linspace(0, np.percentile(d["random_distance"], 99), 40)
        ax.hist(d["distance"], bins=bins, color="#2a78d6", alpha=0.85, label="proposed candidate", edgecolor=SURFACE, linewidth=0.5)
        ax.hist(d["random_distance"], bins=bins, histtype="step", color="#eb6834", linewidth=2, label="random training sample")
        ax.set_xlabel(f"Distance to the original in z-space ({m})", color=INK_2, fontsize=9)
        ax.set_title(m.capitalize(), color=INK, fontsize=10, loc="left")
        ax.legend(frameon=False, fontsize=8, labelcolor=INK_2)
    axes[0].set_ylabel("Originals (all splits)", color=INK_2, fontsize=9)
    fig.suptitle("Counterfactual candidates are much closer to the original than random training samples", x=0.01, ha="left", color=INK, fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    path = fig_dir / "candidate_distance.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return [path.relative_to(PROJECT_ROOT).as_posix()]


def write_report(path, res: dict[str, Any]) -> None:
    L = [f"# {PROMPT} — {TITLE}: report", "",
         f"Candidates generated exactly as in `{res['spec']}` (δ = {res['delta']}, ε = {res['epsilon']}), run `{res['run_dir']}`, "
         f"commit `{(res['git_commit'] or '')[:12]}`. Candidate sources: usable training rows only.", "",
         "| Modality | Split | n | S1 same video | Same video (any stage) | Fallback S3–S5 | Weak match | Median distance (random) | Distinct candidates (max reuse) | True flip rate |",
         "|---|---|---:|---:|---:|---:|---:|---|---|---:|"]
    for m, by in res["summary"].items():
        for split, s in by.items():
            fb = sum(v for k, v in s["stage_share"].items() if k[:2] in ("S3", "S4", "S5"))
            L.append(f"| {m} | {split} | {s['n']} | {s['stage_share'].get('S1_same_video', 0):.2f} | {s['same_video_share']:.2f} | {fb:.3f} | "
                     f"{s['weak_match_share']:.2f} | {s['distance_median']:.2f} ({s['random_distance_median']:.2f}) | "
                     f"{s['distinct_candidates']} ({s['max_reuse']}) | {s.get('true_flip_rate', float('nan')):.2f} |")
    L += ["", "True flip rate (sign of the candidate's target label differs from the original's) is computed on train/valid "
          "originals only; test originals are evaluated in P17.", "", "## Supplementary S2 examples (2 random test originals per modality, fixed seed)", "",
          "| Target | Original ID | Candidate ID | Original label | CF label | Distance | Matching score | Stage |", "|---|---|---|---:|---:|---:|---:|---|"]
    for e in res["s2_examples"]:
        L.append(f"| {e['target']} | `{e['original_id']}` | `{e['candidate_id']}` | {e['original_label']:+.1f} | {e['cf_label']:+.1f} | "
                 f"{e['distance']:.2f} | {e['matching_score']:.3f} | {e['stage']} |")
    L += ["", "Per-original logs: `candidates.csv` (ids, stage/fallback, distance, matching score, weak-match flag, random reference). "
          "Frozen selection probes: `selection_probes.json`."]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
