"""P03: build the fixed feature pipeline exactly as specified in features/FEATURE_SPEC.md.

    .venv/Scripts/python -m experiments.p03_feature_pipeline

Writes the pooled arrays (git-ignored) and features/{manifest.csv, normalization_train.json, feature_spec.json},
plus results/p03_feature_pipeline/{pipeline.json, report.md}. Deterministic: rerunning gives identical SHA-256.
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

PROMPT, SLUG, TITLE = "P03", "feature_pipeline", "Build a fixed feature pipeline"
EXTREME_ABS = 1e6
EXPECTED_DROPPED = [288, 289, 290]  # FEATURE_SPEC.md section 3, stated before the arrays were built
STD_FLOOR = 1e-8


def collect(feats: dict[str, dict[str, Any]]) -> tuple[pd.DataFrame, dict[str, list[np.ndarray]]]:
    """Per sample, in id order: metadata and the valid (unpadded) frame sequences of each modality."""
    rows, seqs = [], {m: [] for m in F.MODALITIES}
    items = sorted((sid, split, i) for split in ch_sims.SPLITS for i, sid in enumerate(feats[split]["id"]))
    for sid, split, i in items:
        p = feats[split]
        mask = np.asarray(p["text_bert"][i][1]).astype(bool)
        a_len, v_len = int(p["audio_lengths"][i]), int(p["vision_lengths"][i])
        video_id, clip_id = sid.split(ch_sims.ID_SEPARATOR)
        rows.append({"id": sid, "split": split, "video_id": video_id, "clip_id": clip_id,
                     "text_tokens": int(mask.sum()), "audio_len": a_len, "vision_len": v_len})
        seqs["text"].append(np.asarray(p["text"][i], dtype=np.float64)[mask])
        seqs["audio"].append(np.asarray(p["audio"][i], dtype=np.float64)[:a_len])
        seqs["visual"].append(np.asarray(p["vision"][i], dtype=np.float64)[:v_len])
    return pd.DataFrame(rows), seqs


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description="P03: build the fixed feature pipeline"))
    config = config_from_args(parser.parse_args(argv))
    ds = config["datasets"]["ch_sims"]

    with Run(PROMPT, SLUG, "build", config) as run:
        log = run.logger
        pkl = ch_sims.resolve(ds["features_pkl"])
        pkl_sha = ch_sims.sha256_file(pkl)
        if pkl_sha != ds["source"]["published_sha256"]["Processed/unaligned_39.pkl"]:
            raise RuntimeError(f"unaligned_39.pkl sha256 {pkl_sha} differs from the published hash")
        manifest, seqs = collect(ch_sims.load_features(pkl))
        n = len(manifest)
        excluded_train = ch_sims.excluded_ids("train")
        excluded_eval = ch_sims.excluded_ids("eval")
        manifest["excluded_train_use"] = manifest["id"].isin(excluded_train).astype(int)
        manifest["excluded_eval_use"] = manifest["id"].isin(excluded_eval).astype(int)
        train_rows = np.flatnonzero(((manifest["split"] == "train") & (manifest["excluded_train_use"] == 0)).to_numpy())
        log.info("%d samples; %d training rows used for train-only statistics", n, len(train_rows))

        # section 3: visual dimensions dropped, decided on training frames only
        train_frames = np.concatenate([seqs["visual"][k] for k in train_rows])
        dropped = np.flatnonzero((np.abs(train_frames) > EXTREME_ABS).any(axis=0)).tolist()
        if dropped != EXPECTED_DROPPED:
            raise RuntimeError(f"drop rule selects {dropped}, not the {EXPECTED_DROPPED} stated in FEATURE_SPEC.md")
        keep_v = np.setdiff1d(np.arange(train_frames.shape[1]), dropped)
        log.info("visual dimensions dropped (train rule): %s -> %d dims", dropped, len(keep_v))

        # section 4 flag (P01 definition, on all 709 dims) and section 2 pooling
        manifest["visual_degenerate"] = [int(len(s) > 2 and len(np.unique(s, axis=0)) <= 2) for s in seqs["visual"]]
        raw: dict[str, np.ndarray] = {}
        for m in F.MODALITIES:
            d = len(keep_v) if m == "visual" else seqs[m][0].shape[1]
            out = np.full((n, d), np.nan)
            missing = np.zeros(n, dtype=int)
            for k, s in enumerate(seqs[m]):
                if len(s) == 0:
                    missing[k] = 1
                    continue
                out[k] = (s[:, keep_v] if m == "visual" else s).mean(axis=0)
            if missing.any():  # section 4: training mean of r_m (never fires on CH-SIMS)
                fill = np.nanmean(out[np.setdiff1d(train_rows, np.flatnonzero(missing))], axis=0)
                out[missing.astype(bool)] = fill
            manifest[f"missing_{m}"] = missing
            raw[m] = out

        # section 5: normalisation statistics on the training rows only
        stats, z = {}, {}
        for m in F.MODALITIES:
            mu = raw[m][train_rows].mean(axis=0)
            sd = raw[m][train_rows].std(axis=0)
            sd = np.where(sd < STD_FLOOR, 1.0, sd)
            stats[m] = {"mean": mu.tolist(), "std": sd.tolist(), "n_train": int(len(train_rows))}
            z[m] = ((raw[m] - mu) / sd).astype(np.float32)
            raw[m] = raw[m].astype(np.float32)

        # write artifacts
        arrays = {}
        for m in F.MODALITIES:
            for kind, arr in (("raw", raw[m]), ("z", z[m])):
                path = F.array_path(m, kind)
                path.parent.mkdir(parents=True, exist_ok=True)
                np.save(path, arr)
                arrays[f"{m}_{kind}"] = {"path": path.relative_to(PROJECT_ROOT).as_posix(), "shape": list(arr.shape),
                                         "dtype": str(arr.dtype), "sha256": ch_sims.sha256_file(path)}
        manifest.to_csv(F.MANIFEST_CSV, index=False, lineterminator="\n")
        with open(F.NORMALIZATION_JSON, "w", encoding="utf-8", newline="\n") as f:
            json.dump(stats, f)
            f.write("\n")
        spec = {
            "spec_document": "features/FEATURE_SPEC.md",
            "source": {"path": ds["features_pkl"], "sha256": pkl_sha},
            "pooling": "mean over valid steps (text: attention-mask tokens incl. [CLS]/[SEP]; audio/visual: first *_lengths frames)",
            "dropped_visual_dims": dropped,
            "dims": {m: int(raw[m].shape[1]) for m in F.MODALITIES},
            "rows": n, "row_order": "sorted by sample id (manifest.csv)",
            "normalization": {"path": F.NORMALIZATION_JSON.relative_to(PROJECT_ROOT).as_posix(),
                              "sha256": ch_sims.sha256_file(F.NORMALIZATION_JSON), "n_train": int(len(train_rows))},
            "manifest": {"path": F.MANIFEST_CSV.relative_to(PROJECT_ROOT).as_posix(), "sha256": ch_sims.sha256_file(F.MANIFEST_CSV)},
            "arrays": arrays,
            "built_by": {"run_id": run.run_id, "git_commit": run.meta["environment"]["git"]["commit"]},
        }
        write_json(F.SPEC_JSON, spec)

        # verification: reload through the public loader (checksums) and check the normalisation
        z_loaded = F.load_pooled("z")
        r_loaded = F.load_pooled("raw")
        man = F.load_manifest()
        checks = {}
        for m in F.MODALITIES:
            tr = z_loaded[m][train_rows].astype(np.float64)
            checks[m] = {
                "train_mean_abs_max": float(np.abs(tr.mean(axis=0)).max()),
                "train_std_range": [float(tr.std(axis=0).min()), float(tr.std(axis=0).max())],
                "normalize_matches_z": bool(np.allclose(F.normalize(m, r_loaded[m]), z_loaded[m], atol=1e-5)),
                "finite": bool(np.isfinite(z_loaded[m]).all() and np.isfinite(r_loaded[m]).all()),
            }
        if not all(c["finite"] and c["normalize_matches_z"] and c["train_mean_abs_max"] < 1e-4 for c in checks.values()):
            raise RuntimeError(f"verification failed: {checks}")

        # S1 rows: dimension, samples, missing, mean/std of the L2 norm of r_m over all samples
        s1, per_split = {}, {}
        for m in F.MODALITIES:
            norms = np.linalg.norm(r_loaded[m].astype(np.float64), axis=1)
            s1[m] = {"dimension": int(r_loaded[m].shape[1]), "samples": n, "missing": int(man[f"missing_{m}"].sum()),
                     "mean_norm": float(norms.mean()), "std_norm": float(norms.std(ddof=1))}
            per_split[m] = {s: {"mean_norm": float(norms[(man["split"] == s).to_numpy()].mean()),
                                "std_norm": float(norms[(man["split"] == s).to_numpy()].std(ddof=1))} for s in ch_sims.SPLITS}
        result = {
            "prompt": PROMPT, "title": TITLE, "run_id": run.run_id,
            "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
            "git_commit": run.meta["environment"]["git"]["commit"],
            "spec": spec, "verification": checks, "s1": s1, "norm_per_split": per_split,
            "counts": {
                "rows": n,
                "train_rows_for_statistics": int(len(train_rows)),
                "usable": {s: int(F.usable(man, s).sum()) for s in ch_sims.SPLITS},
                "visual_degenerate": {s: int(man.loc[man["split"] == s, "visual_degenerate"].sum()) for s in ch_sims.SPLITS},
                "text_at_token_limit": int((man["text_tokens"] >= 39).sum()),
            },
        }
        results_dir = output_dir("results", PROMPT, SLUG)
        write_json(results_dir / "pipeline.json", result)
        write_report(results_dir / "report.md", result)
        for m in F.MODALITIES:
            log.info("%-6s dim %4d | missing %d | ||r|| %.2f ± %.2f | train z mean max|.| %.1e", m, s1[m]["dimension"],
                     s1[m]["missing"], s1[m]["mean_norm"], s1[m]["std_norm"], checks[m]["train_mean_abs_max"])
        run.log_metrics(**{f"dim_{m}": s1[m]["dimension"] for m in F.MODALITIES})
    return 0


def write_report(path, res: dict[str, Any]) -> None:
    spec, s1, c = res["spec"], res["s1"], res["counts"]
    L = [f"# {PROMPT} — {TITLE}: report", "",
         f"Built by `experiments/p03_feature_pipeline.py` (run `{res['run_dir']}`, commit `{(res['git_commit'] or 'unknown')[:12]}`) "
         "exactly as specified in `features/FEATURE_SPEC.md`, which was committed before any array existed.", "",
         "## Result table (Experiment 2)", "",
         "| Modality | Dimension | Samples | Missing | Mean norm | Std norm |", "|---|---:|---:|---:|---:|---:|"]
    for m in F.MODALITIES:
        r = s1[m]
        L.append(f"| {m.capitalize()} | {r['dimension']} | {r['samples']:,} | {r['missing']} | {r['mean_norm']:.2f} | {r['std_norm']:.2f} |")
    L += ["", "Norm = L2 norm of the raw pooled representation r_m (mean over valid steps), over all 2,281 samples. "
          "Missing = modality with no valid step (none in CH-SIMS).", "",
          "## Pipeline", "",
          f"- Source: `{spec['source']['path']}` (sha256 `{spec['source']['sha256'][:16]}…`, the published MMSA hash).",
          f"- Pooling: {spec['pooling']}.",
          f"- Visual dimensions dropped by the training-split rule (|value| > 1e6): {spec['dropped_visual_dims']} → 706 dims.",
          f"- Normalisation: per-dimension z-score with training statistics ({spec['normalization']['n_train']} training rows after "
          "exclusions); stored in `features/normalization_train.json`.",
          f"- Usable rows after the supervisor-decided exclusions: {c['usable']}.",
          f"- Flags: visual_degenerate per split {c['visual_degenerate']}; texts at the 39-token limit: {c['text_at_token_limit']}.",
          "", "## Verification", "", "| Modality | Train z: max abs(mean) | Train z: std range | normalize(raw) = z | Finite |",
          "|---|---:|---|---|---|"]
    for m, v in res["verification"].items():
        L.append(f"| {m} | {v['train_mean_abs_max']:.1e} | {v['train_std_range'][0]:.4f}–{v['train_std_range'][1]:.4f} | "
                 f"{v['normalize_matches_z']} | {v['finite']} |")
    L += ["", "## Frozen artifacts (SHA-256)", "", "| Array | Shape | SHA-256 |", "|---|---|---|"]
    for name, a in spec["arrays"].items():
        L.append(f"| `{a['path']}` | {tuple(a['shape'])} {a['dtype']} | `{a['sha256']}` |")
    L += [f"| `{spec['manifest']['path']}` | — | `{spec['manifest']['sha256']}` |",
          f"| `{spec['normalization']['path']}` | — | `{spec['normalization']['sha256']}` |",
          "", "Arrays are git-ignored; `common.features.load_pooled()` verifies these hashes on every load."]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    sys.exit(main())
