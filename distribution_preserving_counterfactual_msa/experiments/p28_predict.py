"""P28 step 5: predictions of the MOSEI models on intervened and corrupted inputs (EXTERNAL_MOSEI_SPEC sections 4-10).

interventions (test rows; every family x seed):
    zero, mean, noise mild/medium/severe (interventions/conventional.py, CONVENTIONAL_SPEC: training mean and std,
    RNG derive_seed(0, "P12", modality, severity) drawn for the test rows in manifest order), the proposed candidate
    and the random training replacement (results/p28_external_mosei/candidates.csv). One modality's raw pooled r_m is
    replaced at a time; the other two are unchanged (asserted).
corruption (validation and test rows; the 5 concatenation baseline seeds):
    the P24 temporal occlusion (corruption/occlusion.py, CORRUPTION_SPEC: severities 0.25/0.50/0.75, k and s rules,
    u from derive_seed(0, "P24", "occlusion", modality) over all MOSEI manifest rows). Text is re-encoded by the
    pinned bert-base-uncased on CPU, one sequence at a time; audio and visual are re-pooled from the remaining frames.

    .venv/Scripts/python -m experiments.p28_predict --part interventions|corruption

Writes results/p28_external_mosei/{predictions_interventions.csv.gz, predictions_corruption.csv.gz,
corruption_blocks.csv, predict_<part>.json} (ids and predictions only; no labels, no per-row losses).
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

import numpy as np
import pandas as pd
import torch

from common import mosei
from common import mosei_features as MF
from common.ch_sims import sha256_file
from common.config import add_config_args, config_from_args
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from corruption.occlusion import SEVERITY, block, draws, pooled_frames, steps, text_ids
from interventions.conventional import NOISE_SEVERITY, gaussian_noise, mean_replace, zero_mask
from models.attention import AttentionFusionRegressor
from models.gating import GatedFusionRegressor
from models.mlp import MLPRegressor

PROMPT, SLUG = "P28", "external_mosei"
FAMILIES = ("concat", "gating", "attention")
TEXT_ENCODER = {"repo": "google-bert/bert-base-uncased", "revision": "86b5e0934494bd15c9632b12f734a8a67f723594"}
KEYS = {"text": "text", "audio": "audio", "visual": "vision"}
C1_TOL = 1e-4


class Models:
    """The 5 seed models of one MOSEI family, with checksums asserted; CPU, float32, eval mode."""

    def __init__(self, family: str) -> None:
        self.dir = output_dir("results", PROMPT, SLUG) / "models" / family
        self.record = json.loads((self.dir / "record.json").read_text(encoding="utf-8"))
        cfg = self.record["model"]
        self.nets = {}
        for key, entry in self.record["checkpoints"].items():
            path = PROJECT_ROOT / entry["path"]
            assert sha256_file(path) == entry["sha256"], f"{path}: checksum differs from the record"
            ck = torch.load(path, map_location="cpu", weights_only=True)
            net = (MLPRegressor(cfg["in_dim"], cfg["hidden"], cfg["dropout"]) if family == "concat"
                   else GatedFusionRegressor(cfg["dims"], cfg["hidden"], cfg["dropout"]) if family == "gating"
                   else AttentionFusionRegressor(cfg["dims"], cfg["hidden"], cfg["dropout"]))
            net.load_state_dict(ck["state_dict"])
            net.eval()
            for q in net.parameters():
                q.requires_grad_(False)
            self.nets[int(key.removeprefix("seed"))] = net

    def predict(self, z: dict[str, np.ndarray]) -> dict[int, np.ndarray]:
        x = torch.as_tensor(np.concatenate([np.asarray(z[m], dtype=np.float32) for m in MF.MODALITIES], axis=1))
        with torch.no_grad():
            return {s: net(x).numpy() for s, net in self.nets.items()}


def interventions(run, log) -> dict[str, Any]:
    out_dir = output_dir("results", PROMPT, SLUG)
    man = MF.load_manifest()
    raw, stats = MF.load_pooled("raw"), MF.load_normalization()
    test = np.flatnonzero(MF.usable(man, "test"))
    train = np.flatnonzero(MF.usable(man, "train"))
    ids = man["id"].to_numpy()
    row_of = pd.Series(np.arange(len(man)), index=man["id"])
    cj = json.loads((out_dir / "candidates.json").read_text(encoding="utf-8"))
    assert sha256_file(out_dir / "candidates.csv") == cj["artifacts"]["candidates.csv"]["sha256"]
    cand = pd.read_csv(out_dir / "candidates.csv", dtype={"id": str, "candidate_id": str, "random_candidate_id": str})
    means = {m: stats[m][0] for m in MF.MODALITIES}  # CONVENTIONAL_SPEC: the training mean = the normalisation mean
    r_test = {m: raw[m][test] for m in MF.MODALITIES}
    models = {f: Models(f) for f in FAMILIES}
    inputs: dict[tuple[str, str], dict[str, np.ndarray]] = {("original", "none"): r_test}
    for m in MF.MODALITIES:
        cm = cand[(cand["split"] == "test") & (cand["modality"] == m)].set_index("id").loc[ids[test]]
        assert cm["candidate_id"].notna().all(), "every test row must have a proposed candidate (spec section 5)"
        c_rows, rand_rows = row_of.loc[cm["candidate_id"]].to_numpy(), row_of.loc[cm["random_candidate_id"]].to_numpy()
        assert np.isin(c_rows, train).all() and np.isin(rand_rows, train).all()
        inputs[("zero", m)] = zero_mask(r_test, m)
        inputs[("mean", m)] = mean_replace(r_test, m, means[m])
        for sev in NOISE_SEVERITY:
            inputs[(f"noise_{sev}", m)] = gaussian_noise(r_test, m, stats[m][1], sev)
        inputs[("proposed", m)] = {**r_test, m: raw[m][c_rows]}
        inputs[("random", m)] = {**r_test, m: raw[m][rand_rows]}
    for (cond, m), r in inputs.items():  # check 4: non-target modalities unchanged
        for k in MF.MODALITIES:
            if k != m:
                assert np.array_equal(r[k], r_test[k]), (cond, m, k)
    rows = []
    check_orig = 0.0
    for f, mod in models.items():
        ref = pd.read_csv(mod.dir / "predictions.csv", dtype={"id": str})
        for (cond, m), r in inputs.items():
            pr = mod.predict({k: MF.normalize(k, r[k], stats) for k in MF.MODALITIES})
            for s, p in pr.items():
                if cond == "original":   # the loader reproduces the training run's stored test predictions
                    q = ref[(ref["split"] == "test") & (ref["seed"] == s)].set_index("id")["pred"].loc[ids[test]].to_numpy()
                    check_orig = max(check_orig, float(np.abs(q - p).max()))
                rows.append(pd.DataFrame({"id": ids[test], "family": f, "model_seed": s, "modality": m, "condition": cond,
                                          "pred": np.round(p.astype(np.float64), 7)}))
        log.info("%s: predictions for %d inputs x %d seeds", f, len(inputs), len(mod.nets))
    assert check_orig <= 2e-6, f"original predictions differ from the stored ones by {check_orig}"
    pred = pd.concat(rows, ignore_index=True)
    path = out_dir / "predictions_interventions.csv.gz"
    pred.to_csv(path, index=False, lineterminator="\n", compression={"method": "gzip", "mtime": 0})
    return {"rows": int(len(pred)), "test_rows": int(len(test)), "max_abs_diff_original_vs_stored": check_orig,
            "file": {"path": path.relative_to(PROJECT_ROOT).as_posix(), "sha256": sha256_file(path)}}


def corruption(run, log) -> dict[str, Any]:
    from transformers import BertModel

    out_dir = output_dir("results", PROMPT, SLUG)
    man = MF.load_manifest()
    raw, stats = MF.load_pooled("raw"), MF.load_normalization()
    spec = MF.load_spec()
    data = mosei.load()
    where = {str(sid): (s, i) for s in mosei.SPLITS for i, sid in enumerate(data[s]["id"])}
    rows_eval = np.flatnonzero(MF.usable(man, "valid") | MF.usable(man, "test"))
    ids, split = man["id"].to_numpy(), man["split"].to_numpy()
    u = {m: draws(m, len(man)) for m in MF.MODALITIES}
    keep_dims = {m: np.setdiff1d(np.arange(data["train"][KEYS[m]].shape[2]), spec["dropped_dims"][m]) for m in MF.MODALITIES}

    torch.set_num_threads(8)
    bert = BertModel.from_pretrained(TEXT_ENCODER["repo"], revision=TEXT_ENCODER["revision"]).to("cpu").eval()
    cache: dict[tuple[int, ...], np.ndarray] = {}

    def encode(tok: np.ndarray) -> np.ndarray:
        key = tuple(int(t) for t in tok)
        if key not in cache:
            x = torch.as_tensor(np.asarray(tok, dtype=np.int64)[None])
            with torch.no_grad():
                h = bert(input_ids=x, attention_mask=torch.ones_like(x), token_type_ids=torch.zeros_like(x)).last_hidden_state
            cache[key] = h[0].to(torch.float64).numpy().mean(axis=0)
        return cache[key]

    corrupted = {(m, s): raw[m][rows_eval].copy() for m in MF.MODALITIES for s in SEVERITY}
    blocks, c1, c2, nesting_ok, k0 = [], 0.0, True, True, {m: 0 for m in MF.MODALITIES}
    for j, row in enumerate(rows_eval):
        sp, i = where[ids[row]]
        p = data[sp]
        bt = np.asarray(p["text_bert"][i]).astype(np.int64)
        seqs = {"text": bt[0][bt[1].astype(bool)],
                "audio": np.asarray(p["audio"][i, : int(man.at[row, "audio_len"])], dtype=np.float64)[:, keep_dims["audio"]],
                "visual": np.asarray(p["vision"][i, : int(man.at[row, "vision_len"])], dtype=np.float64)[:, keep_dims["visual"]]}
        # C1 / C2: the uncorrupted recomputation reproduces the stored raw representation
        c1 = max(c1, float(np.abs(encode(seqs["text"]) - raw["text"][row].astype(np.float64)).max()))
        for m in ("audio", "visual"):
            c2 &= bool(np.array_equal(seqs[m].mean(axis=0).astype(np.float32), raw[m][row]))
        for m in MF.MODALITIES:
            T = steps(m, seqs[m])
            prev = None
            rec = {"id": ids[row], "split": split[row], "modality": m, "T": T, "u": round(float(u[m][row]), 9)}
            for sev, frac in SEVERITY.items():
                start, k = block(T, frac, float(u[m][row]))
                if prev is not None:   # C4: nested blocks across severities
                    nesting_ok &= start <= prev[0] and start + k >= prev[0] + prev[1]
                prev = (start, k)
                rec[f"k_{sev}"], rec[f"s_{sev}"] = k, start
                if m == "text":
                    v = encode(text_ids(seqs["text"], start, k))
                else:
                    v = pooled_frames(seqs[m], start, k)
                corrupted[(m, sev)][j] = v.astype(np.float32)
            k0[m] += int(rec["k_mild"] == 0 and rec["k_severe"] == 0)
            blocks.append(rec)
        if (j + 1) % 500 == 0:
            log.info("corrupted %d / %d rows (text cache %d)", j + 1, len(rows_eval), len(cache))
    assert c1 <= C1_TOL, f"C1 failed: re-encoded text differs from the stored r_T by {c1}"
    assert c2, "C2 failed: re-pooled audio/visual differ from the stored representation"
    assert nesting_ok, "C4 failed: blocks are not nested across severities"

    models = Models("concat")
    base = {m: raw[m][rows_eval] for m in MF.MODALITIES}
    out = []
    pr = models.predict({k: MF.normalize(k, base[k], stats) for k in MF.MODALITIES})
    for s, p in pr.items():
        out.append(pd.DataFrame({"id": ids[rows_eval], "split": split[rows_eval], "model_seed": s, "modality": "none",
                                 "severity": "none", "pred": np.round(p.astype(np.float64), 7)}))
    for (m, sev), v in corrupted.items():
        r = {**base, m: v}
        for k in MF.MODALITIES:  # C5
            if k != m:
                assert np.array_equal(r[k], base[k])
        pr = models.predict({k: MF.normalize(k, r[k], stats) for k in MF.MODALITIES})
        for s, p in pr.items():
            out.append(pd.DataFrame({"id": ids[rows_eval], "split": split[rows_eval], "model_seed": s, "modality": m,
                                     "severity": sev, "pred": np.round(p.astype(np.float64), 7)}))
    pred = pd.concat(out, ignore_index=True)
    path = out_dir / "predictions_corruption.csv.gz"
    pred.to_csv(path, index=False, lineterminator="\n", compression={"method": "gzip", "mtime": 0})
    pd.DataFrame(blocks).to_csv(out_dir / "corruption_blocks.csv", index=False, lineterminator="\n")
    disp = {}
    for (m, sev), v in corrupted.items():   # manipulation check: RMS displacement in z-space
        dz = MF.normalize(m, v, stats).astype(np.float64) - MF.normalize(m, base[m], stats).astype(np.float64)
        disp[f"{m}_{sev}"] = {"mean_rms": float(np.sqrt((dz ** 2).mean(axis=1)).mean()),
                              "rows_unchanged": int((dz == 0).all(axis=1).sum())}
    return {"rows": int(len(rows_eval)), "text_encoder": TEXT_ENCODER, "checks": {"C1_max_abs_diff": c1, "C1_tol": C1_TOL,
            "C2_exact": c2, "C4_nested": nesting_ok}, "rows_with_k0_at_every_severity": k0, "displacement": disp,
            "file": {"path": path.relative_to(PROJECT_ROOT).as_posix(), "sha256": sha256_file(path)},
            "blocks": {"path": (out_dir / "corruption_blocks.csv").relative_to(PROJECT_ROOT).as_posix(),
                       "sha256": sha256_file(out_dir / "corruption_blocks.csv")}}


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: MOSEI predictions"))
    parser.add_argument("--part", choices=("interventions", "corruption"), required=True)
    args = parser.parse_args(argv)
    config = config_from_args(args)
    with Run(PROMPT, SLUG, f"predict_{args.part}", config) as run:
        res = (interventions if args.part == "interventions" else corruption)(run, run.logger)
        res.update(prompt=PROMPT, part=args.part, run_id=run.run_id, run_dir=run.dir.relative_to(PROJECT_ROOT).as_posix(),
                   git_commit=run.meta["environment"]["git"]["commit"])
        write_json(output_dir("results", PROMPT, SLUG) / f"predict_{args.part}.json", res)
        run.logger.info("%s done: %s", args.part, {k: v for k, v in res.items() if k in ("rows", "checks")})
    return 0


if __name__ == "__main__":
    sys.exit(main())
