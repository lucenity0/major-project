"""P28 step 2: the frozen P03 feature pipeline applied to CMU-MOSEI (analysis/EXTERNAL_MOSEI_SPEC.md section 2).

For each modality m, r_m = the mean over the valid steps (text: attention-mask tokens incl. [CLS]/[SEP]; audio and
visual: the first *_lengths frames), pooled in float64 and stored as float32. The FEATURE_SPEC section 3 drop rule
is evaluated on the training frames only; the z-score statistics come from the training rows only. Also computed
here, on training rows only: the P13 median-heuristic bandwidth per modality, which the distribution-shift metrics
and the candidate matching score use.

    .venv/Scripts/python -m experiments.p28_mosei_features

Writes features/mosei/{mosei_<m>_raw.npy, mosei_<m>_z.npy} (git-ignored), features/mosei/{manifest.csv,
normalization_train.json, feature_spec.json, bandwidth.json} and results/p28_external_mosei/features.json.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

import numpy as np
import pandas as pd

from analysis.shift import median_bandwidth
from common import mosei
from common import mosei_features as MF
from common.ch_sims import ID_SEPARATOR, resolve, sha256_file
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir

PROMPT, SLUG = "P28", "external_mosei"
EXTREME_ABS = 1e6           # FEATURE_SPEC section 3
STD_FLOOR = 1e-8            # FEATURE_SPEC section 5
KEYS = {"text": "text", "audio": "audio", "visual": "vision"}
CHUNK = 512


def valid_lengths(p: dict[str, Any]) -> dict[str, np.ndarray]:
    mask = np.asarray(p["text_bert"][:, 1]).astype(bool)
    return {"text": mask.sum(axis=1), "audio": np.minimum(np.asarray(p["audio_lengths"], dtype=np.int64), p["audio"].shape[1]),
            "visual": np.minimum(np.asarray(p["vision_lengths"], dtype=np.int64), p["vision"].shape[1])}


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: MOSEI feature pipeline"))
    config = config_from_args(parser.parse_args(argv))
    ds = config["datasets"]["cmu_mosei"]
    with Run(PROMPT, SLUG, "features", config) as run:
        log = run.logger
        audit = json.loads((output_dir("results", PROMPT, SLUG) / "audit.json").read_text(encoding="utf-8"))
        assert audit["pkl_sha256"] == ds["source"]["published_sha256"]["Processed/unaligned_50.pkl"]
        data = mosei.load()

        items = sorted((str(sid), s, i) for s in mosei.SPLITS for i, sid in enumerate(data[s]["id"]))
        lens = {s: valid_lengths(data[s]) for s in mosei.SPLITS}
        rows = []
        for sid, s, i in items:
            video_id, clip_id = sid.split(ID_SEPARATOR)
            rows.append({"id": sid, "split": s, "video_id": video_id, "clip_id": clip_id, "pkl_index": i,
                         "text_tokens": int(lens[s]["text"][i]), "audio_len": int(lens[s]["audio"][i]),
                         "vision_len": int(lens[s]["visual"][i])})
        man = pd.DataFrame(rows)
        n = len(man)
        train_rows = np.flatnonzero((man["split"] == "train").to_numpy())
        log.info("%d samples (train %d)", n, len(train_rows))

        # section 3 drop rule (any non-finite or |value| > 1e6 in a valid TRAINING frame), every modality
        dropped: dict[str, list[int]] = {}
        p = data["train"]
        for m in MF.MODALITIES:
            d = p[KEYS[m]].shape[2]
            bad = np.zeros(d, dtype=bool)
            for a in range(0, len(p["id"]), CHUNK):
                x = np.asarray(p[KEYS[m]][a:a + CHUNK], dtype=np.float64)
                valid = np.arange(x.shape[1])[None, :] < lens["train"][m][a:a + CHUNK, None]
                bad |= ((~np.isfinite(x) | (np.abs(np.nan_to_num(x)) > EXTREME_ABS)) & valid[:, :, None]).any(axis=(0, 1))
            dropped[m] = np.flatnonzero(bad).tolist()
            log.info("%s: dimensions dropped by the training-frame rule: %s", m, dropped[m])

        # visual_degenerate (P01 definition, all released visual dims) and pooling
        raw: dict[str, np.ndarray] = {}
        degenerate = np.zeros(n, dtype=int)
        missing = {m: np.zeros(n, dtype=int) for m in MF.MODALITIES}
        row_of = {(s, i): k for k, (_, s, i) in enumerate(items)}
        for m in MF.MODALITIES:
            keep = np.setdiff1d(np.arange(data["train"][KEYS[m]].shape[2]), dropped[m])
            out = np.full((n, len(keep)), np.nan)
            for s in mosei.SPLITS:                       # contiguous chunks of the memory-mapped release
                arr = data[s][KEYS[m]]
                for a in range(0, arr.shape[0], CHUNK):
                    block = np.asarray(arr[a:a + CHUNK], dtype=np.float64)
                    for j in range(block.shape[0]):
                        i = a + j
                        k, ln = row_of[(s, i)], int(lens[s][m][i])
                        if ln == 0:
                            missing[m][k] = 1
                            continue
                        f = block[j, :ln]
                        if m == "visual":
                            degenerate[k] = int(ln > 2 and len(np.unique(f, axis=0)) <= 2)
                        out[k] = f[:, keep].mean(axis=0)
            if missing[m].any():  # section 4: training mean of r_m
                fill = np.nanmean(out[np.setdiff1d(train_rows, np.flatnonzero(missing[m]))], axis=0)
                out[missing[m].astype(bool)] = fill
            if not np.isfinite(out).all():
                bad_rows = man.loc[~np.isfinite(out).all(axis=1), ["id", "split"]]
                raise RuntimeError(f"{m}: non-finite pooled values outside the training drop rule in {len(bad_rows)} rows "
                                   f"({bad_rows['split'].value_counts().to_dict()}); stop and ask (do not impute)")
            raw[m] = out
            log.info("%s pooled: %s", m, out.shape)
        man["visual_degenerate"] = degenerate
        for m in MF.MODALITIES:
            man[f"missing_{m}"] = missing[m]
        man = man.drop(columns=["pkl_index"])

        stats, z = {}, {}
        for m in MF.MODALITIES:
            mu, sd = raw[m][train_rows].mean(axis=0), raw[m][train_rows].std(axis=0)
            sd = np.where(sd < STD_FLOOR, 1.0, sd)
            stats[m] = {"mean": mu.tolist(), "std": sd.tolist(), "n_train": int(len(train_rows))}
            z[m] = ((raw[m] - mu) / sd).astype(np.float32)
            raw[m] = raw[m].astype(np.float32)

        MF.FEATURE_DIR.mkdir(parents=True, exist_ok=True)
        arrays = {}
        for m in MF.MODALITIES:
            for kind, arr in (("raw", raw[m]), ("z", z[m])):
                path = MF.array_path(m, kind)
                np.save(path, arr)
                arrays[f"{m}_{kind}"] = {"path": path.relative_to(PROJECT_ROOT).as_posix(), "shape": list(arr.shape),
                                         "dtype": str(arr.dtype), "sha256": sha256_file(path)}
        man.to_csv(MF.MANIFEST_CSV, index=False, lineterminator="\n")
        with open(MF.NORMALIZATION_JSON, "w", encoding="utf-8", newline="\n") as f:
            json.dump(stats, f)
            f.write("\n")

        # P13 bandwidth: median Euclidean distance over all pairs of training rows' z_m (training split only)
        bandwidth = {m: median_bandwidth(z[m][train_rows]) for m in MF.MODALITIES}
        log.info("bandwidth (training median heuristic): %s", bandwidth)
        bw_path = MF.FEATURE_DIR / "bandwidth.json"
        write_json(bw_path, {"definition": "median Euclidean distance over all pairs of the training rows' z_m (SHIFT_METRICS.md)",
                             "n_train": int(len(train_rows)), "bandwidth": bandwidth})

        spec = {"spec_document": "analysis/EXTERNAL_MOSEI_SPEC.md (section 2); pipeline of features/FEATURE_SPEC.md",
                "source": {"path": ds["features_pkl"], "sha256": audit["pkl_sha256"]},
                "pooling": "mean over valid steps (text: attention-mask tokens incl. [CLS]/[SEP]; audio/visual: first *_lengths frames)",
                "dropped_dims": dropped, "dims": {m: int(raw[m].shape[1]) for m in MF.MODALITIES}, "rows": n,
                "row_order": "sorted by sample id (manifest.csv)",
                "normalization": {"path": MF.NORMALIZATION_JSON.relative_to(PROJECT_ROOT).as_posix(),
                                  "sha256": sha256_file(MF.NORMALIZATION_JSON), "n_train": int(len(train_rows))},
                "manifest": {"path": MF.MANIFEST_CSV.relative_to(PROJECT_ROOT).as_posix(), "sha256": sha256_file(MF.MANIFEST_CSV)},
                "bandwidth": {"path": bw_path.relative_to(PROJECT_ROOT).as_posix(), "sha256": sha256_file(bw_path)},
                "arrays": arrays, "built_by": {"run_id": run.run_id, "git_commit": run.meta["environment"]["git"]["commit"]}}
        write_json(MF.SPEC_JSON, spec)

        # verification through the public loader (checksums) and the normalisation
        zl, rl, ml = MF.load_pooled("z"), MF.load_pooled("raw"), MF.load_manifest()
        checks = {}
        for m in MF.MODALITIES:
            tr = zl[m][train_rows].astype(np.float64)
            checks[m] = {"train_mean_abs_max": float(np.abs(tr.mean(axis=0)).max()),
                         "normalize_matches_z": bool(np.allclose(MF.normalize(m, rl[m]), zl[m], atol=1e-5)),
                         "finite": bool(np.isfinite(zl[m]).all() and np.isfinite(rl[m]).all())}
        if not all(c["finite"] and c["normalize_matches_z"] and c["train_mean_abs_max"] < 1e-4 for c in checks.values()):
            raise RuntimeError(f"verification failed: {checks}")
        # identical pooled representations across samples (released duplicates), per modality
        dups = {}
        for m in MF.MODALITIES:
            b = pd.Series([r.tobytes() for r in rl[m]])
            cnt = b.map(b.value_counts())
            dups[m] = {"rows_sharing_r_m": int((cnt > 1).sum()), "groups": int((b[cnt > 1]).nunique()),
                       "by_split": ml.loc[(cnt > 1).to_numpy(), "split"].value_counts().to_dict()}
        res = {"prompt": PROMPT, "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
               "git_commit": run.meta["environment"]["git"]["commit"], "spec": spec, "verification": checks,
               "bandwidth": bandwidth, "duplicates": dups,
               "counts": {"rows": {s: int((ml["split"] == s).sum()) for s in mosei.SPLITS},
                          "visual_degenerate": {s: int(ml.loc[ml["split"] == s, "visual_degenerate"].sum()) for s in mosei.SPLITS},
                          "missing": {m: {s: int(ml.loc[ml["split"] == s, f"missing_{m}"].sum()) for s in mosei.SPLITS} for m in MF.MODALITIES},
                          }}
        write_json(output_dir("results", PROMPT, SLUG) / "features.json", res)
        log.info("features built: dims %s; duplicates %s; counts %s", spec["dims"], dups, res["counts"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
