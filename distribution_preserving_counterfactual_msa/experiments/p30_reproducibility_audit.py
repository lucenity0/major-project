"""P30: final reproducibility audit, exactly as pre-registered in analysis/AUDIT_CHECKLIST.md (commit 9bb6dbc).

Every item of the checklist is checked again here and marked PASS, FAIL or NOT APPLICABLE, as found (main at
34ca8f8, when P30 started) and final (after P30's corrections). The audit only reads and recomputes. It never
retrains a frozen model, never changes a stored result and never changes a gate outcome. Replays of earlier steps
write only to the git-ignored scratch folder data/processed/p30_reproducibility_audit/.

    .venv/Scripts/python -m experiments.p30_reproducibility_audit

Writes results/p30_reproducibility_audit/{checklist.json, checklist.csv, report.md, runs.csv, preregistration.csv,
thresholds.csv, checksums.csv} and figures/p30_reproducibility_audit/.
"""
from __future__ import annotations

import argparse
import ast
import contextlib
import datetime as dt
import functools
import hashlib
import io
import json
import math
import re
import shutil
import subprocess
import sys
import traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import numpy as np
import pandas as pd

from common import ch_sims
from common import features as F
from common import mosei_features as MF
from common.config import add_config_args, config_from_args, load_config
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, output_dir
from common.seed import derive_seed, numpy_rng

PROMPT, SLUG, TITLE = "P30", "reproducibility_audit", "Reproducibility audit"
REPO = PROJECT_ROOT.parent
PRJ = PROJECT_ROOT.name  # distribution_preserving_counterfactual_msa
BASE_COMMIT = "34ca8f8"  # main when P30 started (merge of P29, PR #65)
CHECKLIST_COMMIT = "9bb6dbc"  # this audit's pre-registration
FINGERPRINT = "a4709e9c5b97ab43"
SCRATCH = PROJECT_ROOT / "data" / "processed" / "p30_reproducibility_audit"
RESULTS = PROJECT_ROOT / "results"
LOGS = PROJECT_ROOT / "logs"
EXPLOG = REPO / "paper" / "experiment_log"
SEEDS = [0, 1, 2, 3, 4]

# tolerances, fixed in AUDIT_CHECKLIST.md section 1
TOL_PRED = 1e-5
TOL_STAT = 1e-9
TOL_F32_REL = 1e-6
TOL_DIST = 1e-6

PASS, FAIL, NA = "PASS", "FAIL", "NOT APPLICABLE"
CATEGORIES = {
    "A": "Data leakage", "B": "Test-set tuning", "C": "Candidate leakage", "D": "Inconsistent preprocessing",
    "E": "Random seeds", "F": "Missing experiment logs", "G": "Undocumented thresholds",
    "H": "Inconsistent feature extraction", "I": "Accidental reuse of RAMWN/TG-RAMWN artifacts",
    "J": "Repository ground rules (issue notes)", "K": "Transcription and integrity",
}
# stopping rules each category speaks to (a FAIL there would be a hard stop: /run-prompt section 5)
STOPPING_RULE = {"A": "SR1, SR2", "B": "SR2, SR3", "C": "SR2", "I": "SR6"}
# runs allowed to precede their prompt's pre-registration: declared inputs to the definition (AUDIT_CHECKLIST B2)
PREREG_INPUT_RUNS = {"P14": ("spec_evidence_",), "P16": ("reuse_cutoff_",), "P28": ("audit_",)}
# which prompts' canonical runs a pre-registration governs, beyond its own prompt
GOVERNS_ALSO = {"P14": ("P16", "P17", "P18"), "P24": ("P25",)}
INTERVENTION_FILES = ("interventions/counterfactual.py", "interventions/conventional.py", "interventions/CANDIDATE_SPEC.md",
                      "interventions/CONVENTIONAL_SPEC.md", "corruption/occlusion.py", "corruption/CORRUPTION_SPEC.md")
SPEC_FILES = ("analysis/*.md", "models/*_SPEC.md", "interventions/*.md", "corruption/*.md", "features/FEATURE_SPEC.md")
LOG_SECTIONS = ("## What was done", "## Key results", "## Files produced", "## Decisions and thresholds",
                "## Ambiguities and deviations from the prompt", "## Negative or unexpected results",
                "## Gate / stopping-rule outcome", "## Notes for the paper")
GRID_FILES = {  # family -> (grid_validation.csv, record with the selected configuration)
    "P05 text": ("results/p05_text_baseline/grid_validation.csv", "results/p05_text_baseline/results.json"),
    "P06 audio": ("results/p06_audio_baseline/grid_validation.csv", "results/p06_audio_baseline/results.json"),
    "P07 visual": ("results/p07_visual_baseline/grid_validation.csv", "results/p07_visual_baseline/results.json"),
    "P08 concatenation": ("results/p08_multimodal_concat_baseline/grid_validation.csv", "results/p08_multimodal_concat_baseline/results.json"),
    "P21 gating": ("results/p21_gating_model/grid_validation.csv", "results/p21_gating_model/results.json"),
    "P22 attention": ("results/p22_attention_model/grid_validation.csv", "results/p22_attention_model/results.json"),
    "P28 concatenation": ("results/p28_external_mosei/models/concat/grid_validation.csv", "results/p28_external_mosei/models/concat/record.json"),
    "P28 gating": ("results/p28_external_mosei/models/gating/grid_validation.csv", "results/p28_external_mosei/models/gating/record.json"),
    "P28 attention": ("results/p28_external_mosei/models/attention/grid_validation.csv", "results/p28_external_mosei/models/attention/record.json"),
}
INK, INK_2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
STATUS_COLOR = {PASS: "#0ca30c", FAIL: "#d03b3b", NA: "#c3c2b7"}  # dataviz status palette (good / critical) + muted


# ----------------------------------------------------------------------------------------------------------------
# items

@dataclass
class Item:
    id: str
    title: str
    rule: str
    checks: list[dict[str, Any]] = field(default_factory=list)
    found_checks: list[dict[str, Any]] | None = None  # only where P30 corrected something (K1)
    na: str | None = None
    notes: list[str] = field(default_factory=list)
    error: str | None = None

    def add(self, name: str, ok: bool, **detail: Any) -> bool:
        self.checks.append({"check": name, "ok": bool(ok), **detail})
        return bool(ok)

    @staticmethod
    def _status(checks: list[dict[str, Any]], na: str | None, error: str | None) -> str:
        if na:
            return NA
        if error:
            return FAIL
        return PASS if checks and all(c["ok"] for c in checks) else FAIL

    @property
    def final(self) -> str:
        return self._status(self.checks, self.na, self.error)

    @property
    def found(self) -> str:
        return self.final if self.found_checks is None else self._status(self.found_checks, self.na, self.error)

    def record(self) -> dict[str, Any]:
        return {"id": self.id, "category": CATEGORIES[self.id[0]], "stopping_rules": STOPPING_RULE.get(self.id[0]),
                "title": self.title, "rule": self.rule, "status_as_found": self.found, "status_final": self.final,
                "not_applicable_reason": self.na, "error": self.error, "notes": self.notes,
                "failed_checks": [c["check"] for c in self.checks if not c["ok"]],
                "failed_checks_as_found": None if self.found_checks is None else [c["check"] for c in self.found_checks if not c["ok"]],
                "checks": self.checks, "checks_as_found": self.found_checks}


ITEMS: dict[str, Item] = {}
CTX: dict[str, Any] = {}  # shared data between checks
INVENTORY: dict[str, list[dict[str, Any]]] = {"runs": [], "preregistration": [], "thresholds": [], "checksums": []}


def item(item_id: str, title: str, rule: str) -> Callable[[Callable[[Item], None]], Callable[[], Item]]:
    """Register a check function. A crash records the item as FAIL with the error (it could not be verified)."""
    def wrap(fn: Callable[[Item], None]) -> Callable[[], Item]:
        @functools.wraps(fn)
        def run() -> Item:
            it = Item(item_id, title, rule)
            ITEMS[item_id] = it
            try:
                fn(it)
            except Exception as exc:  # recorded, never hidden
                it.error = f"{type(exc).__name__}: {exc}"
                it.notes.append(traceback.format_exc(limit=6))
            return it
        run.item_id = item_id  # type: ignore[attr-defined]
        return run
    return wrap


# ----------------------------------------------------------------------------------------------------------------
# helpers

def git(*args: str, check: bool = True) -> str:
    out = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and out.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {out.stderr.strip()}")
    return out.stdout


def is_ancestor(a: str, b: str) -> bool:
    return subprocess.run(["git", "merge-base", "--is-ancestor", a, b], cwd=REPO, capture_output=True).returncode == 0


def commit_time(h: str) -> dt.datetime:
    return dt.datetime.fromisoformat(git("show", "-s", "--format=%cI", h).strip()).astimezone(dt.timezone.utc)


def iso(t: dt.datetime) -> str:
    return t.astimezone(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


@functools.lru_cache(maxsize=None)
def sha256(path: Path) -> str:
    return ch_sims.sha256_file(path)


def read_json(rel: str | Path) -> Any:
    return json.loads((PROJECT_ROOT / rel).read_text(encoding="utf-8"))


def max_abs(a: Any, b: Any) -> float:
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    if a.shape != b.shape:
        return math.inf
    return float(np.max(np.abs(a - b))) if a.size else 0.0


def max_rel(a: Any, b: Any, scale: Any) -> float:
    """max |a - b| / scale, the 'relative to the value' reading of the float32 tolerance."""
    a, b, s = (np.asarray(x, dtype=np.float64) for x in (a, b, scale))
    if a.shape != b.shape:
        return math.inf
    return float(np.max(np.abs(a - b) / np.maximum(s, 1e-12))) if a.size else 0.0


def file_at(rev: str, repo_path: str) -> str:
    return git("show", f"{rev}:{repo_path}")


def tracked_files() -> list[str]:
    return [p for p in git("ls-files", "-z").split("\0") if p]


def canonical_runs() -> dict[str, set[str]]:
    """run id -> results files that name it (by run_id or run_dir)."""
    if "canonical" not in CTX:
        ref: dict[str, set[str]] = {}
        for f in sorted(RESULTS.rglob("*.json")):
            if "p30_reproducibility_audit" in f.as_posix():  # this audit's own run is checked separately (B2)
                continue
            txt = f.read_text(encoding="utf-8")
            for m in re.finditer(r'"run_id":\s*"([^"]+)"', txt):
                ref.setdefault(m.group(1), set()).add(f.relative_to(PROJECT_ROOT).as_posix())
            for m in re.finditer(r'"run_dir":\s*"logs/[^/"]+/([^"]+)"', txt):
                ref.setdefault(m.group(1), set()).add(f.relative_to(PROJECT_ROOT).as_posix())
        CTX["canonical"] = ref
    return CTX["canonical"]


def all_runs() -> dict[str, dict[str, Any]]:
    if "runs" not in CTX:
        runs = {}
        for f in sorted(LOGS.glob("*/*/meta.json")):
            d = json.loads(f.read_text(encoding="utf-8"))
            d["_dir"] = f.parent.relative_to(PROJECT_ROOT).as_posix()
            runs[d["run_id"]] = d
        CTX["runs"] = runs
    return CTX["runs"]


def chsims() -> dict[str, Any]:
    """CH-SIMS data shared by several checks (loaded once, checksums verified by the loaders)."""
    if "chsims" not in CTX:
        man = F.load_manifest()
        CTX["chsims"] = {"manifest": man, "labels": F.load_labels(man), "raw": F.load_pooled("raw"), "z": F.load_pooled("z"),
                         "masks": {s: F.usable(man, s) for s in ("train", "valid", "test")}, "norm": F.load_normalization()}
    return CTX["chsims"]


def mosei() -> dict[str, Any]:
    if "mosei" not in CTX:
        man = MF.load_manifest()
        CTX["mosei"] = {"manifest": man, "raw": MF.load_pooled("raw"), "z": MF.load_pooled("z"),
                        "masks": {s: MF.usable(man, s) for s in ("train", "valid", "test")}, "norm": MF.load_normalization()}
    return CTX["mosei"]


@contextlib.contextmanager
def redirected(module: Any, scratch: Path):
    """Run an earlier step's committed main() with every results/, figures/ and logs/ write sent to `scratch`."""
    real_od, real_run = module.output_dir, module.Run

    def od(kind: str, prompt: str, slug: str, *, root: Path | None = None, create: bool = True) -> Path:
        return output_dir(kind, prompt, slug, root=scratch, create=create)

    module.output_dir, module.Run = od, functools.partial(Run, root=scratch)
    try:
        yield
    finally:
        module.output_dir, module.Run = real_od, real_run


@contextlib.contextmanager
def patched(obj: Any, name: str, value: Any):
    old = getattr(obj, name)
    setattr(obj, name, value)
    try:
        yield
    finally:
        setattr(obj, name, old)


def compare_candidates(new: pd.DataFrame, old: pd.DataFrame) -> dict[str, Any]:
    exact = ["id", "split", "modality", "candidate_id", "stage", "same_video", "weak_match", "direction", "n_eligible",
             "random_candidate_id"]
    if list(new.columns) != list(old.columns) or len(new) != len(old):
        return {"identical": False, "reason": "columns or row count differ", "rows": [len(new), len(old)]}
    diff_rows = 0
    for c in exact:
        a, b = new[c].astype(str).to_numpy(), old[c].astype(str).to_numpy()
        diff_rows += int((a != b).sum())
    dist = max(max_abs(new[c].astype(float).fillna(-9), old[c].astype(float).fillna(-9))
               for c in ("distance", "matching_score", "random_distance"))
    return {"identical": diff_rows == 0 and dist <= TOL_DIST, "exact_column_mismatches": diff_rows, "max_abs_numeric": dist,
            "rows": len(new)}


def scrambled_labels_chsims(real: Callable[..., pd.DataFrame]) -> Callable[..., pd.DataFrame]:
    def load(manifest: pd.DataFrame | None = None) -> pd.DataFrame:
        man = F.load_manifest() if manifest is None else manifest
        lab = real(man).copy()
        test = (man["split"] == "test").to_numpy()
        rng = np.random.default_rng(derive_seed(0, "P30", "scramble", "ch_sims"))
        grid = np.round(np.arange(-1.0, 1.0001, 0.2), 1)
        for k in ("M", "T", "A", "V"):
            lab.loc[test, k] = rng.choice(grid, size=int(test.sum()))
        lab.loc[test, "class"] = rng.integers(0, 3, size=int(test.sum()))
        return lab
    return load


def scrambled_labels_mosei(real: Callable[..., pd.Series]) -> Callable[..., pd.Series]:
    def load(manifest: pd.DataFrame | None = None) -> pd.Series:
        man = MF.load_manifest() if manifest is None else manifest
        s = real(man)
        vals = s.to_numpy(dtype=np.float64, copy=True)
        test = (man["split"] == "test").to_numpy()
        vals[test] = np.random.default_rng(derive_seed(0, "P30", "scramble", "mosei")).uniform(-1, 1, int(test.sum()))
        return pd.Series(vals, index=s.index, name=s.name)
    return load


def decimals(s: str) -> int:
    return len(s.split(".")[1]) if "." in s else 0


def shown_ok(shown: str, stored: float) -> tuple[bool, float]:
    """|shown - stored| <= half a unit of the last shown digit (+1e-12)."""
    tol = 0.5 * 10 ** (-decimals(shown)) + 1e-12
    d = abs(float(shown) - float(stored))
    return d <= tol, d


# ----------------------------------------------------------------------------------------------------------------
# A. data leakage

@item("A1", "Official CH-SIMS splits used unchanged",
      "manifest split equals label.csv mode for all 2,281 ids; sizes 1,368 / 456 / 457")
def a1(it: Item) -> None:
    cfg = load_config()
    lab = ch_sims.load_label_csv(cfg["datasets"]["ch_sims"]["label_csv"])
    man = chsims()["manifest"]
    merged = man[["id", "split"]].merge(lab[["id", "mode"]], on="id", how="outer", indicator=True)
    it.add("every id in both the manifest and label.csv", (merged["_merge"] == "both").all(), ids=len(merged))
    it.add("manifest split equals the released mode", (merged["split"] == merged["mode"]).all(),
           mismatches=int((merged["split"] != merged["mode"]).sum()))
    sizes = man["split"].value_counts().to_dict()
    it.add("split sizes 1,368 / 456 / 457", sizes == {"train": 1368, "valid": 456, "test": 457}, sizes=sizes)


@item("A2", "Splits disjoint at sample level; the known duplicate is handled",
      "no id in two splits; the train copy video_0049$_$0008 is out of training and the candidate pool")
def a2(it: Item) -> None:
    d = chsims()
    man = d["manifest"]
    it.add("ids unique (each id in exactly one split)", man["id"].is_unique, rows=len(man))
    excl = ch_sims.load_exclusions()
    dup = "video_0049$_$0008"
    row = excl[excl["id"] == dup]
    it.add("duplicate train copy listed with scope train_and_candidate_pool",
           len(row) == 1 and row.iloc[0]["scope"] == "train_and_candidate_pool")
    in_train = bool(d["masks"]["train"][man.index[man["id"] == dup][0]])
    it.add("duplicate train copy not a usable training row", not in_train)
    cand = pd.read_csv(RESULTS / "p14_candidate_replacements/candidates.csv", dtype=str)
    it.add("duplicate train copy never a candidate", not ((cand["candidate_id"] == dup) | (cand["random_candidate_id"] == dup)).any())
    v = man.groupby("video_id")["split"].agg(lambda s: "+".join(sorted(set(s))))
    it.notes.append(f"Descriptive: source videos by the splits they occur in (official clip-level split, P01): {v.value_counts().to_dict()}.")


@item("A3", "Test set unmodified and complete",
      "no exclusion touches a test row; every test-level prediction file covers exactly the 457 test ids")
def a3(it: Item) -> None:
    d = chsims()
    man = d["manifest"]
    excl = ch_sims.load_exclusions()
    it.add("no exclusion is a test row", (excl["split"] != "test").all(), exclusions=excl[["id", "split"]].to_dict("records"))
    test_ids = set(man.loc[d["masks"]["test"], "id"])
    it.add("457 usable test rows", len(test_ids) == 457 and d["masks"]["test"].sum() == (man["split"] == "test").sum())
    files = {"P09 reference": ("p09_freeze_baseline/frozen_reference_predictions.csv", ["seed"], {"split": "test"}),
             "P10": ("p10_zero_masking/predictions.csv", ["model_seed", "condition", "modality"], {}),
             "P11": ("p11_mean_replacement/predictions.csv", ["model_seed", "condition", "modality"], {}),
             "P12": ("p12_noise_intervention/predictions.csv", ["model_seed", "condition", "modality"], {}),
             "P19": ("p19_compute_cmc/predictions.csv", ["model_seed", "condition", "modality"], {}),
             "P23": ("p23_weight_contribution_gap/predictions.csv", ["model", "model_seed", "condition", "modality"], {}),
             "P24": ("p24_controlled_corruption/predictions.csv", ["model_seed", "severity", "modality"], {"split": "test"})}
    for name, (rel, keys, filt) in files.items():
        p = pd.read_csv(RESULTS / rel, dtype={"id": str})
        for k, v in filt.items():
            p = p[p[k] == v]
        groups = p.groupby(keys)["id"].agg(lambda s: (len(s), set(s) == test_ids, s.is_unique))
        bad = [str(g) for g, (n, same, uniq) in groups.items() if not (n == 457 and same and uniq)]
        it.add(f"{name}: every group covers exactly the 457 test ids", not bad, groups=len(groups), bad_groups=bad[:5])


@item("A4", "CH-SIMS statistics from training rows only",
      "normalization, P11 means, P12 noise sigma and P13 bandwidths recomputed from the 1,367 training rows equal the stored values")
def a4(it: Item) -> None:
    from analysis.shift import median_bandwidth
    d = chsims()
    train = d["masks"]["train"]
    it.add("1,367 usable training rows", int(train.sum()) == 1367)
    norm = json.loads(F.NORMALIZATION_JSON.read_text(encoding="utf-8"))
    means = read_json("results/p11_mean_replacement/train_means.json")
    bw = read_json("results/p13_distribution_shift/shift.json")["bandwidth"]
    for m in F.MODALITIES:
        r = d["raw"][m][train].astype(np.float64)
        mu, sd = np.asarray(norm[m]["mean"]), np.asarray(norm[m]["std"])
        scale = np.maximum(np.abs(mu), sd)
        it.add(f"{m}: normalization mean from training rows (float32 source, relative)",
               max_rel(r.mean(axis=0), mu, scale) <= TOL_F32_REL, max_rel=max_rel(r.mean(axis=0), mu, scale))
        sd_new = np.where(r.std(axis=0) < 1e-8, 1.0, r.std(axis=0))
        it.add(f"{m}: normalization std from training rows (float32 source, relative)",
               max_rel(sd_new, sd, scale) <= TOL_F32_REL, max_rel=max_rel(sd_new, sd, scale))
        it.add(f"{m}: normalization n_train = 1,367", norm[m]["n_train"] == 1367)
        it.add(f"{m}: P11 training means recomputed (P11's procedure: float64 mean of the stored training rows)",
               max_abs(means[m], r.mean(axis=0)) <= TOL_STAT, max_abs=max_abs(means[m], r.mean(axis=0)))
        it.add(f"{m}: P11 training means equal the normalization means (float32 source, relative)",
               max_rel(means[m], mu, scale) <= TOL_F32_REL, max_rel=max_rel(means[m], mu, scale))
        b = median_bandwidth(F.normalize(m, d["raw"][m][train], d["norm"]))  # P13's procedure
        it.add(f"{m}: P13 bandwidth (median training distance, P13's procedure)", abs(b - bw[m]) <= TOL_STAT, recomputed=b, stored=bw[m])
    rule = read_json("results/p12_noise_intervention/results.json")["metadata"]["scale_rule"]
    it.add("P12 noise sigma is the training std of normalization_train.json", "normalization_train.json" in rule and "training std" in rule,
           scale_rule=rule)


@item("A5", "CMU-MOSEI statistics from training rows only",
      "normalization and bandwidths recomputed from the 16,326 MOSEI training rows equal features/mosei/")
def a5(it: Item) -> None:
    from analysis.shift import median_bandwidth
    d = mosei()
    train = d["masks"]["train"]
    it.add("16,326 usable training rows", int(train.sum()) == 16326)
    norm = json.loads((MF.FEATURE_DIR / "normalization_train.json").read_text(encoding="utf-8"))
    bw = json.loads((MF.FEATURE_DIR / "bandwidth.json").read_text(encoding="utf-8"))
    it.add("bandwidth computed on 16,326 training rows", bw["n_train"] == 16326)
    for m in MF.MODALITIES:
        r = d["raw"][m][train].astype(np.float64)
        mu, sd = np.asarray(norm[m]["mean"]), np.asarray(norm[m]["std"])
        scale = np.maximum(np.abs(mu), sd)
        it.add(f"{m}: normalization mean (relative)", max_rel(r.mean(axis=0), mu, scale) <= TOL_F32_REL,
               max_rel=max_rel(r.mean(axis=0), mu, scale))
        sd_new = np.where(r.std(axis=0) < 1e-8, 1.0, r.std(axis=0))
        it.add(f"{m}: normalization std (relative)", max_rel(sd_new, sd, scale) <= TOL_F32_REL, max_rel=max_rel(sd_new, sd, scale))
        b = median_bandwidth(d["z"][m][train])  # P28's procedure: the training rows of the stored z
        it.add(f"{m}: bandwidth (median training distance, P28's procedure)", abs(b - bw["bandwidth"][m]) <= TOL_STAT, recomputed=b,
               stored=bw["bandwidth"][m])


@item("A6", "Probes fitted on training rows, alpha chosen on validation",
      "refitted P14 selection probes, P18 leakage probes and P28 MOSEI selection probes give the stored alpha and coefficients")
def a6(it: Item) -> None:
    from analysis.leakage import fit_probes
    from experiments.p14_spec_evidence import ALPHAS
    from interventions.counterfactual import LABEL_KEY, fit_probe
    d = chsims()
    lab = {k: d["labels"][k].to_numpy() for k in ("T", "A", "V")}
    stored = read_json("results/p14_candidate_replacements/selection_probes.json")
    for m, k in LABEL_KEY.items():
        model, info = fit_probe(d["z"][m][d["masks"]["train"]], lab[k][d["masks"]["train"]],
                                d["z"][m][d["masks"]["valid"]], lab[k][d["masks"]["valid"]], ALPHAS)
        diff = max(max_abs(model.coef_, stored[m]["coef"]), abs(float(model.intercept_) - stored[m]["intercept"]))
        it.add(f"P14 selection probe {m}", info["alpha"] == stored[m]["alpha"] and diff <= TOL_STAT, alpha=info["alpha"], max_abs=diff)
    lab64 = {k: d["labels"][k].to_numpy(dtype=np.float64) for k in ("T", "A", "V")}
    probes, info = fit_probes(d["z"], lab64, np.flatnonzero(d["masks"]["train"]), np.flatnonzero(d["masks"]["valid"]), ALPHAS)
    stored18 = read_json("results/p18_cross_modal_leakage/leakage_probes.json")
    for (m, k), model in probes.items():
        key = f"{m}->{k}"  # input modality -> target modality
        rec = stored18[key]
        diff = max(max_abs(model.coef_, rec["coef"]), abs(float(model.intercept_) - rec["intercept"]))
        it.add(f"P18 leakage probe {key}", info[(m, k)]["alpha"] == rec["alpha"] and diff <= TOL_STAT, alpha=info[(m, k)]["alpha"],
               max_abs=diff)
    if "p28_probes" in CTX:  # filled by the C3 replay, which refits them with the committed P28 code
        for m, rec in CTX["p28_probes"].items():
            it.add(f"P28 MOSEI selection probe {m} (refitted in the C3 replay)", rec["ok"], alpha=rec["alpha"], max_abs=rec["max_abs"])
    else:
        it.add("P28 MOSEI selection probes refitted (C3 replay)", False, reason="C3 replay did not run")


# ----------------------------------------------------------------------------------------------------------------
# B. test-set tuning

@item("B1", "Every trained model family selected on validation only",
      "selected configuration = arg-min mean validation MAE (ties to grid order); no test column in any grid file")
def b1(it: Item) -> None:
    for fam, (grid_rel, rec_rel) in GRID_FILES.items():
        g = pd.read_csv(PROJECT_ROOT / grid_rel)
        rec = read_json(rec_rel)
        mean = g.groupby("config")["val_mae"].mean()
        best = int(mean.reset_index().sort_values(["val_mae", "config"]).iloc[0]["config"])
        no_test = not any("test" in c.lower() for c in g.columns)
        it.add(f"{fam}: selected = validation arg-min, no test column", best == int(rec["selected"]["config"]) and no_test,
               argmin=best, selected=int(rec["selected"]["config"]), configs=int(mean.size), seeds=sorted(g["seed"].unique().tolist()))


def preregistrations() -> list[dict[str, Any]]:
    out = []
    for line in git("log", "--format=%h|%s", "HEAD").splitlines():
        h, s = line.split("|", 1)
        m = re.match(r"^(P\d\d): pre-register ", s)
        if m:
            out.append({"commit": h, "prompt": m.group(1), "subject": s, "time": commit_time(h)})
    base = [l.split("|", 1)[0] for l in git("log", "--format=%h|%s", "-S", "patience: 20", "--", f"{PRJ}/config.yaml").splitlines()]
    h = base[-1]  # the commit that introduced the shared baseline protocol
    for p in ("P05", "P06", "P07", "P08"):
        out.append({"commit": h, "prompt": p, "subject": "config.yaml: baseline training protocol (P05-P08)", "time": commit_time(h)})
    return sorted(out, key=lambda r: (r["time"], r["prompt"]))


@item("B2", "Pre-registration precedes the results it governs",
      "every canonical run of a governed prompt started after its first pre-registration, on a descendant commit; "
      "earlier runs only as declared definition inputs")
def b2(it: Item) -> None:
    runs, canon = all_runs(), canonical_runs()
    pre = preregistrations()
    # a prompt's first pre-registration governs all its canonical runs; later ones of the same prompt are amendments
    # (P15) that govern only the runs made after them, so they are listed, not timed against earlier runs
    firsts: dict[str, dict[str, Any]] = {}
    for r in pre:
        if r["prompt"] not in firsts:
            firsts[r["prompt"]] = r
    amendments = [r for r in pre if firsts[r["prompt"]]["commit"] != r["commit"]]
    governing: list[tuple[str, dict[str, Any]]] = []
    for r in firsts.values():
        for p in (r["prompt"], *GOVERNS_ALSO.get(r["prompt"], ())):
            governing.append((p, {**r, "governing_prompt": r["prompt"]}))
    self_run = CTX.get("self_run")
    for p, r in sorted(governing, key=lambda x: (x[0], x[1]["time"])):
        rows = []
        for rid, meta in runs.items():
            if meta["prompt"] != p or (rid not in canon and not (self_run and rid == self_run)):
                continue
            started = dt.datetime.fromisoformat(meta["started"].replace("Z", "+00:00"))
            commit = meta["environment"]["git"]["commit"]
            after = started > r["time"]
            desc = is_ancestor(r["commit"], commit)
            declared = any(rid.startswith(x) for x in PREREG_INPUT_RUNS.get(p, ()))
            ok = (after and desc) or declared
            rows.append({"prompt": p, "preregistration": r["commit"], "governing_prompt": r["governing_prompt"],
                         "preregistered_at": iso(r["time"]), "run_id": rid, "run_started": meta["started"],
                         "hours_after_preregistration": round((started - r["time"]).total_seconds() / 3600, 3),
                         "run_commit": commit[:7], "descends_from_preregistration": desc,
                         "declared_definition_input": declared, "ok": ok})
        INVENTORY["preregistration"] += rows
        bad = [x["run_id"] for x in rows if not x["ok"]]
        it.add(f"{p}: governed by {r['commit']} ({r['governing_prompt']}, {iso(r['time'])})", bool(rows) and not bad,
               canonical_runs=len(rows), violations=bad,
               declared_inputs=[x["run_id"] for x in rows if x["declared_definition_input"]])
    for r in amendments:
        after = [rid for rid, meta in runs.items() if meta["prompt"] == r["prompt"] and rid in canon
                 and dt.datetime.fromisoformat(meta["started"].replace("Z", "+00:00")) > r["time"]]
        it.notes.append(f"Amendment {r['commit']} ({r['prompt']}, {iso(r['time'])}) governs only the runs made after it: {sorted(after)}")
    CTX["preregistrations"] = pre


@item("B3", "SR3: intervention definitions unchanged after any result",
      "the six intervention-defining files have exactly one commit; every later commit to another pre-registered spec "
      "is named in its owning prompt's log")
def b3(it: Item) -> None:
    for f in INTERVENTION_FILES:
        commits = git("log", "--format=%h %s", "--", f"{PRJ}/{f}").splitlines()
        it.add(f"{f}: one commit, never modified", len(commits) == 1, commits=commits)
    pre = {r["commit"] for r in CTX.get("preregistrations") or preregistrations()}
    specs = sorted({p for pat in SPEC_FILES for p in PROJECT_ROOT.glob(pat)} - {PROJECT_ROOT / "analysis/AUDIT_CHECKLIST.md"})
    for path in specs:
        rel = path.relative_to(PROJECT_ROOT).as_posix()
        commits = [l.split(" ", 1) for l in git("log", "--format=%h %s", "--", f"{PRJ}/{rel}").splitlines()]
        for h, subj in commits[:-1]:  # every commit after the first one
            if h in pre:
                continue
            m = re.match(r"^(P\d\d):", subj)
            log = (EXPLOG / f"{m.group(1)}.md").read_text(encoding="utf-8") if m else ""
            it.add(f"{rel}: later commit {h} named in {m.group(1) if m else '?'}.md", h[:7] in log, subject=subj)


@item("B4", "Frozen models never retrained",
      "frozen_baseline.json checksums match; FrozenBaseline.load() passes for seeds 0-4; each checkpoint committed once; "
      "P21, P22, P28 checkpoints match their records and were committed once")
def b4(it: Item) -> None:
    from models.frozen import FrozenBaseline, load_record
    rec = load_record(verify=False)
    entries = {**{f"preprocessing {k}": v for k, v in rec["preprocessing"].items()},
               **{f"checkpoint {k}": v for k, v in rec["checkpoints"].items()}}
    bad = [k for k, v in entries.items() if sha256(PROJECT_ROOT / v["path"]) != v["sha256"]]
    it.add(f"all {len(entries)} frozen_baseline.json SHA-256 values match", not bad, mismatches=bad)
    for s in SEEDS:
        FrozenBaseline.load(s)
    it.add("FrozenBaseline.load() asserts pass for seeds 0-4", True)
    records = {"frozen (P08)": (rec["checkpoints"], None)}
    for fam, rel in (("P21 gating", "results/p21_gating_model/results.json"), ("P22 attention", "results/p22_attention_model/results.json"),
                     ("P28 concatenation", "results/p28_external_mosei/models/concat/record.json"),
                     ("P28 gating", "results/p28_external_mosei/models/gating/record.json"),
                     ("P28 attention", "results/p28_external_mosei/models/attention/record.json")):
        records[fam] = (read_json(rel)["checkpoints"], rel)
    for fam, (ckpts, _) in records.items():
        for k, v in ckpts.items():
            n = len(git("log", "--format=%h", "--follow", "--", f"{PRJ}/{v['path']}").split())
            ok = sha256(PROJECT_ROOT / v["path"]) == v["sha256"] and n == 1
            it.add(f"{fam} {k}: checksum matches, committed once", ok, path=v["path"], commits=n)


@item("B5", "MOSEI used the frozen CH-SIMS method and thresholds",
      "P28 candidates use delta = epsilon = 0.4 with the unchanged CandidateSelector; P28's pre-registration precedes its results")
def b5(it: Item) -> None:
    from experiments import p14_candidate_replacements as p14
    from experiments import p28_candidates as p28
    c = read_json("results/p28_external_mosei/candidates.json")
    it.add("P28 candidates.json: delta = epsilon = 0.4", c["delta"] == 0.4 and c["epsilon"] == 0.4, delta=c["delta"], epsilon=c["epsilon"])
    it.add("P28 code constants equal P14's", (p28.DELTA, p28.EPSILON) == (p14.DELTA, p14.EPSILON))
    it.add("P28 imports the unchanged CandidateSelector", "from interventions.counterfactual import" in
           (PROJECT_ROOT / "experiments/p28_candidates.py").read_text(encoding="utf-8"))
    cf = git("log", "--format=%h", "--", f"{PRJ}/interventions/counterfactual.py").split()
    it.add("interventions/counterfactual.py never modified (B3)", len(cf) == 1)
    rows = [r for r in INVENTORY["preregistration"] if r["prompt"] == "P28"]
    it.add("every canonical P28 run after 96679ee or a declared data-audit input (B2)", bool(rows) and all(r["ok"] for r in rows),
           runs=len(rows))


# ----------------------------------------------------------------------------------------------------------------
# C. candidate leakage

def _candidate_pool_checks(it: Item, name: str, cand: pd.DataFrame, man: pd.DataFrame, train: np.ndarray, z: dict[str, np.ndarray]) -> None:
    row_of = pd.Series(np.arange(len(man)), index=man["id"].to_numpy())
    train_ids = set(man.loc[train, "id"])
    splits = dict(zip(man["id"], man["split"]))
    for col in ("candidate_id", "random_candidate_id"):
        c = cand[cand[col].notna()]
        in_train = c[col].isin(train_ids)
        not_self = c[col] != c["id"]
        not_eval = c[col].map(splits) == "train"
        ident = 0
        for m, g in c.groupby("modality"):
            a, b = row_of.loc[g["id"]].to_numpy(), row_of.loc[g[col]].to_numpy()
            ident += int((z[m][a] == z[m][b]).all(axis=1).sum())
        it.add(f"{name} {col}: usable training row, not the original, not validation/test, never identical",
               in_train.all() and not_self.all() and not_eval.all() and ident == 0, rows=len(c),
               not_usable_train=int((~in_train).sum()), is_original=int((~not_self).sum()), identical_to_original=ident,
               missing=int(cand[col].isna().sum()))


@item("C1", "Every candidate is a usable training row",
      "every proposed and random candidate (CH-SIMS and MOSEI) is a usable training row, not the original, not validation/test, "
      "not excluded, never byte-identical to the original in the target modality")
def c1(it: Item) -> None:
    d = chsims()
    cand = pd.read_csv(RESULTS / "p14_candidate_replacements/candidates.csv", dtype={"id": str, "candidate_id": str, "random_candidate_id": str})
    _candidate_pool_checks(it, "CH-SIMS", cand, d["manifest"], d["masks"]["train"], d["z"])
    e = mosei()
    cm = pd.read_csv(RESULTS / "p28_external_mosei/candidates.csv", dtype={"id": str, "candidate_id": str, "random_candidate_id": str})
    _candidate_pool_checks(it, "MOSEI", cm, e["manifest"], e["masks"]["train"], e["z"])


@item("C2", "CH-SIMS candidate replay with the test labels scrambled",
      "the committed P14 code reproduces candidates.csv and selection_probes.json; scrambled test labels leave the output identical")
def c2(it: Item) -> None:
    from experiments import p14_candidate_replacements as p14
    stored_dir = RESULTS / "p14_candidate_replacements"
    stored = pd.read_csv(stored_dir / "candidates.csv", dtype=str, keep_default_na=False)
    for variant in ("true labels", "test labels scrambled"):
        scratch = SCRATCH / ("p14_replay_true" if variant == "true labels" else "p14_replay_scrambled")
        shutil.rmtree(scratch, ignore_errors=True)
        out = output_dir("results", "P14", p14.SLUG, root=scratch)
        shutil.copy2(stored_dir / "spec_evidence.json", out / "spec_evidence.json")
        loader = F.load_labels if variant == "true labels" else scrambled_labels_chsims(F.load_labels)
        with redirected(p14, scratch), patched(F, "load_labels", loader):
            assert p14.main([]) == 0
        new = pd.read_csv(out / "candidates.csv", dtype=str, keep_default_na=False)
        same_bytes = sha256(out / "candidates.csv") == sha256(stored_dir / "candidates.csv")
        cmp = compare_candidates(pd.read_csv(out / "candidates.csv"), pd.read_csv(stored_dir / "candidates.csv"))
        it.add(f"{variant}: candidates.csv reproduced ({len(new)} rows)", same_bytes or cmp["identical"], byte_identical=same_bytes, **cmp)
        probes_new = json.loads((out / "selection_probes.json").read_text(encoding="utf-8"))
        probes_old = read_json("results/p14_candidate_replacements/selection_probes.json")
        diff = max(max_abs(probes_new[m]["coef"], probes_old[m]["coef"]) for m in probes_old)
        it.add(f"{variant}: selection_probes.json reproduced", diff <= TOL_STAT and all(
            probes_new[m]["alpha"] == probes_old[m]["alpha"] for m in probes_old), max_abs=diff)
    it.notes.append(f"Stored candidates.csv has {len(stored)} rows (train, valid and test originals x 3 modalities).")


@item("C3", "MOSEI candidate replay with the test labels scrambled",
      "the committed P28 code, with every test row's label replaced by a random value, reproduces P28's candidates.csv")
def c3(it: Item) -> None:
    from experiments import p28_candidates as p28
    stored_dir = RESULTS / "p28_external_mosei"
    scratch = SCRATCH / "p28_candidates_replay_scrambled"
    shutil.rmtree(scratch, ignore_errors=True)
    out = output_dir("results", "P28", p28.SLUG, root=scratch)
    for name in ("clip_durations.json", "clip_manifest.csv"):
        shutil.copy2(stored_dir / name, out / name)
    with redirected(p28, scratch), patched(MF, "load_labels", scrambled_labels_mosei(MF.load_labels)):
        assert p28.main([]) == 0
    same_bytes = sha256(out / "candidates.csv") == sha256(stored_dir / "candidates.csv")
    cmp = compare_candidates(pd.read_csv(out / "candidates.csv"), pd.read_csv(stored_dir / "candidates.csv"))
    it.add("test labels scrambled: P28 candidates.csv reproduced", same_bytes or cmp["identical"], byte_identical=same_bytes, **cmp)
    new, old = (json.loads(p.read_text(encoding="utf-8")) for p in (out / "selection_probes.json", stored_dir / "selection_probes.json"))
    CTX["p28_probes"] = {}
    for m in old:
        diff = max(max_abs(new[m]["coef"], old[m]["coef"]), abs(new[m]["intercept"] - old[m]["intercept"]))
        CTX["p28_probes"][m] = {"ok": diff <= TOL_STAT and new[m]["alpha"] == old[m]["alpha"], "alpha": new[m]["alpha"], "max_abs": diff}
    it.add("test labels scrambled: P28 selection_probes.json reproduced", all(v["ok"] for v in CTX["p28_probes"].values()),
           probes=CTX["p28_probes"])


@item("C4", "Reuse cut-off tau uses training and validation originals only",
      "tau recomputed from the train/valid rows of candidates.csv equals reuse_cutoff.json; the recorded candidates hash matches")
def c4(it: Item) -> None:
    from analysis.reuse import cutoff
    rec = read_json("results/p16_compare_distribution_shift/reuse_cutoff.json")
    path = RESULTS / "p14_candidate_replacements/candidates.csv"
    it.add("recorded candidates SHA-256 matches", sha256(path) == rec["candidates_sha256"])
    cand = pd.read_csv(path, dtype={"id": str, "candidate_id": str})
    tau = cutoff(cand[cand["split"].isin(["train", "valid"])].reset_index(drop=True))
    it.add("tau recomputed (90th percentile, train + valid)", max_abs([tau[m] for m in sorted(tau)], [rec["tau"][m] for m in sorted(tau)]) <= 1e-12,
           recomputed=tau, stored=rec["tau"])


# ----------------------------------------------------------------------------------------------------------------
# D. inconsistent preprocessing

FROZEN_INPUTS = {"features/normalization_train.json", "features/manifest.csv", "data/splits/exclusions.csv",
                 *(f"features/{m}/ch_sims_{m}_{k}.npy" for m in F.MODALITIES for k in ("raw", "z"))}


@item("D1", "Every consumer used the same frozen preprocessing",
      "every recorded SHA-256 of the normalization, manifest, exclusions and feature arrays equals the current file and the frozen record")
def d1(it: Item) -> None:
    rec = {v["path"]: v["sha256"] for v in read_json("frozen_baseline.json")["preprocessing"].values()}
    spec = F.load_spec()
    rec.update({v["path"]: v["sha256"] for v in spec["arrays"].values()})
    rec[spec["normalization"]["path"]] = spec["normalization"]["sha256"]
    rec[spec["manifest"]["path"]] = spec["manifest"]["sha256"]
    for path in sorted(FROZEN_INPUTS):
        cur = sha256(PROJECT_ROOT / path)
        it.add(f"{path}: frozen record = current file", rec.get(path) == cur, frozen=rec.get(path), current=cur)
    uses = [c for c in CTX.get("checksum_rows", []) if c["path"] in FROZEN_INPUTS]
    bad = [f"{c['recorded_in']} {c['path']}" for c in uses if not c["ok"]]
    it.add(f"all {len(uses)} recorded uses in results files equal the current file", bool(uses) and not bad, mismatches=bad)


@item("D2", "Frozen predictions reproduce",
      "5 seeds on validation and test agree with frozen_reference_predictions.csv within 1e-5")
def d2(it: Item) -> None:
    from models.frozen import FrozenBaseline
    d = chsims()
    ref = pd.read_csv(RESULTS / "p09_freeze_baseline/frozen_reference_predictions.csv", dtype={"id": str})
    worst = 0.0
    for s in SEEDS:
        mdl = FrozenBaseline.load(s)
        for split in ("valid", "test"):
            mask = d["masks"][split]
            pred = mdl.predict_raw({m: d["raw"][m][mask] for m in F.MODALITIES})
            r = ref[(ref["seed"] == s) & (ref["split"] == split)].set_index("id")["pred"]
            worst = max(worst, max_abs(pred, r.loc[d["manifest"].loc[mask, "id"]].to_numpy()))
    it.add("max |difference| over 5 seeds x (valid + test)", worst <= TOL_PRED, max_abs=worst, rows=len(ref))


@item("D3", "Intervention predictions reproduce from committed code (raw-space path)",
      "zero, mean, noise (3 severities, regenerated RNG), proposed and random rebuilt for 5 seeds x 3 modalities on test "
      "through predict_raw agree with the stored predictions within 1e-5")
def d3(it: Item) -> None:
    from interventions.conventional import NOISE_SEVERITY, gaussian_noise, mean_replace, zero_mask
    from models.frozen import FrozenBaseline
    d = chsims()
    man, test = d["manifest"], d["masks"]["test"]
    ids = man.loc[test, "id"].to_numpy()
    r = {m: d["raw"][m][test] for m in F.MODALITIES}
    means = read_json("results/p11_mean_replacement/train_means.json")
    cand = pd.read_csv(RESULTS / "p14_candidate_replacements/candidates.csv", dtype={"id": str, "candidate_id": str, "random_candidate_id": str})
    cand = cand[cand["split"] == "test"]
    row_of = pd.Series(np.arange(len(man)), index=man["id"].to_numpy())
    models = [FrozenBaseline.load(s) for s in SEEDS]
    p19 = pd.read_csv(RESULTS / "p19_compute_cmc/predictions.csv", dtype={"id": str})
    stored = {"zero": ("p10_zero_masking", "zero"), "mean": ("p11_mean_replacement", "train_mean"),
              **{f"noise_{s}": ("p12_noise_intervention", s) for s in NOISE_SEVERITY}}
    own = {k: pd.read_csv(RESULTS / f"{v[0]}/predictions.csv", dtype={"id": str}) for k, v in stored.items()}
    worst19: dict[str, float] = {}
    worst_own: dict[str, float] = {}
    orig_worst = 0.0
    for mdl in models:
        o = mdl.predict_raw(r)
        st = p19[(p19["model_seed"] == mdl.seed) & (p19["condition"] == "original")].set_index("id")["pred"]
        orig_worst = max(orig_worst, max_abs(o, st.loc[ids].to_numpy()))
    for m in F.MODALITIES:
        cm = cand[cand["modality"] == m].set_index("id").loc[ids]
        inputs = {"zero": zero_mask(r, m), "mean": mean_replace(r, m, np.asarray(means[m])),
                  **{f"noise_{s}": gaussian_noise(r, m, d["norm"][m][1], s) for s in NOISE_SEVERITY},
                  "proposed": {**r, m: d["raw"][m][row_of.loc[cm["candidate_id"]].to_numpy()]},
                  "random": {**r, m: d["raw"][m][row_of.loc[cm["random_candidate_id"]].to_numpy()]}}
        for c, r_int in inputs.items():
            for mdl in models:
                pred = mdl.predict_raw(r_int)
                st = p19[(p19["model_seed"] == mdl.seed) & (p19["condition"] == c) & (p19["modality"] == m)].set_index("id")["pred"]
                worst19[c] = max(worst19.get(c, 0.0), max_abs(pred, st.loc[ids].to_numpy()))
                if c in stored:
                    t = own[c]
                    t = t[(t["model_seed"] == mdl.seed) & (t["condition"] == stored[c][1]) & (t["modality"] == m)].set_index("id")["pred"]
                    worst_own[c] = max(worst_own.get(c, 0.0), max_abs(pred, t.loc[ids].to_numpy()))
    it.add("originals vs P19 stored", orig_worst <= TOL_PRED, max_abs=orig_worst)
    for c, w in worst19.items():
        it.add(f"{c} vs P19 predictions.csv", w <= TOL_PRED, max_abs=w)
    for c, w in worst_own.items():
        it.add(f"{c} vs its own prompt's predictions.csv ({stored[c][0]})", w <= TOL_PRED, max_abs=w)


@item("D4", "MOSEI uses the same pipeline",
      "pooling rule identical in both feature specs; MOSEI z = (raw - mu) / sigma; array SHA-256 equal features/mosei/feature_spec.json")
def d4(it: Item) -> None:
    a, b = F.load_spec(), MF.load_spec()
    it.add("pooling rule identical", a["pooling"] == b["pooling"], pooling=a["pooling"])
    it.add("row order rule identical", a["row_order"] == b["row_order"])
    e = mosei()  # load_pooled verifies every array's SHA-256 against features/mosei/feature_spec.json
    it.add("6 MOSEI arrays match their recorded SHA-256 (verified on load)", True)
    for m in MF.MODALITIES:
        mu, sd = e["norm"][m]
        z = ((e["raw"][m].astype(np.float64) - mu) / sd)
        rel = max_rel(z, e["z"][m], np.maximum(np.abs(z), 1.0))
        it.add(f"{m}: z = (raw - mu) / sigma (float32 source, relative)", rel <= TOL_F32_REL, max_rel=rel)


# ----------------------------------------------------------------------------------------------------------------
# E. random seeds

@item("E1", "Every run records its seed",
      "every meta.json records its seed and deterministic: true; multi-seed results use exactly seeds 0-4")
def e1(it: Item) -> None:
    runs = all_runs()
    bad = [r for r, m in runs.items() if not (isinstance(m.get("seed"), dict) and isinstance(m["seed"].get("seed"), int)
                                               and m["seed"].get("deterministic") is True)]
    it.add(f"all {len(runs)} runs record seed and deterministic = true", not bad, runs=len(runs), bad=bad,
           seeds_used=sorted({m["seed"]["seed"] for m in runs.values() if isinstance(m.get("seed"), dict)}))
    cfg = load_config()
    it.add("configured seeds are 0-4", cfg["reproducibility"]["seeds"] == SEEDS)
    found, bad_files = 0, []
    for f in sorted(RESULTS.rglob("*.json")):
        def walk(o: Any) -> None:
            nonlocal found
            if isinstance(o, dict):
                for k, v in o.items():
                    if k == "seeds" and isinstance(v, list) and v and all(isinstance(x, int) for x in v):
                        found += 1
                        if v != SEEDS:
                            bad_files.append(f.relative_to(PROJECT_ROOT).as_posix())
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(json.loads(f.read_text(encoding="utf-8")))
    it.add(f"every 'seeds' list in results files ({found}) equals [0, 1, 2, 3, 4]", found > 0 and not bad_files, bad=bad_files)


@item("E2", "Seeded randomness reproduces",
      "P19's 21 primary CMC estimates and 95% CIs recomputed with derive_seed(0, 'bootstrap', 'P19') within 1e-9; "
      "P00 determinism smoke test PASS")
def e2(it: Item) -> None:
    from analysis.cmc import CONDITIONS, MODALITIES, estimate, load
    ids, cmc_p, _ = load(0)
    n = len(ids)
    boot = numpy_rng(derive_seed(0, "bootstrap", "P19")).integers(0, n, size=(1000, n))
    stored = read_json("results/p19_compute_cmc/cmc.json")["primary"]
    worst, count = 0.0, 0
    for c in CONDITIONS:
        for m in MODALITIES:
            e = estimate(cmc_p[c][m], boot)
            s = stored[c][m]["cmc"]
            worst = max(worst, abs(e["estimate"] - s["estimate"]), max_abs(e["ci"], s["ci"]))
            count += 1
    it.add(f"{count} P19 primary CMC estimates and CIs reproduced", count == 21 and worst <= TOL_STAT, max_abs=worst)
    smoke = read_json("results/p00_create_project/smoke_test.json")
    st = {c["check"]: c["status"] for c in smoke["checks"]}
    it.add("P00 smoke test: deterministic CPU and CUDA training, seeded streams", all(
        st.get(k) == "PASS" for k in ("deterministic_training_cpu", "deterministic_training_cuda", "seeded_random_streams",
                                       "dataloader_shuffle_order")), checks=st)


@item("E3", "The test suite passes", "pytest passes in full")
def e3(it: Item) -> None:
    out = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider"], cwd=PROJECT_ROOT, capture_output=True,
                         text=True, encoding="utf-8", errors="replace")
    tail = out.stdout.strip().splitlines()[-1] if out.stdout.strip() else out.stderr[-300:]
    it.add("pytest exit code 0", out.returncode == 0, summary=tail)


@item("E4", "Retraining reproducibility of the frozen models", "N/A by protocol")
def e4(it: Item) -> None:
    it.na = ("The protocol forbids retraining the frozen baseline after P09, so it is not re-run. Determinism was shown "
             "before freezing: P00 trained twice on CPU (and on CUDA) with bit-identical weights.")


# ----------------------------------------------------------------------------------------------------------------
# F. missing experiment logs

def log_ok(text: str, number: int) -> dict[str, Any]:
    head = text.splitlines()[:6]
    missing = [s for s in LOG_SECTIONS if not re.search(rf"^{re.escape(s)}\s*$", text, re.M)]
    if number >= 15 and not re.search(r"^## In plain words\s*$", text, re.M):
        missing.append("## In plain words")
    title = bool(re.match(rf"^# P{number:02d} — ", head[0])) if head else False
    meta = any(re.match(r"^Issue: #\d+ · PR: #\d+ · Branch: \S+ · Status: (DONE|BLOCKED)", l) for l in head)
    ran = next((l for l in head if l.startswith("Ran: ")), "")
    fp = re.search(r"Machine fingerprint: ([0-9a-f]{16})", ran)
    return {"title": title, "issue_line": meta, "ran_line": bool(ran), "fingerprint": fp.group(1) if fp else None,
            "model_line": "Model: " in ran and "Claude Code" in ran, "missing_sections": missing}


@item("F1", "Every prompt has a complete experiment log",
      "P00-P30 logs exist with the header lines and the eight sections; '## In plain words' from P15 on")
def f1(it: Item) -> None:
    it.found_checks = []
    for n in range(31):
        path = EXPLOG / f"P{n:02d}.md"
        for target, rev in ((it.checks, None), (it.found_checks, BASE_COMMIT)):
            if rev is None:
                text = path.read_text(encoding="utf-8") if path.exists() else None
            else:
                try:
                    text = file_at(rev, f"paper/experiment_log/P{n:02d}.md")
                except RuntimeError:
                    text = None
            if text is None:
                ok = rev is not None and n == 30  # P30's own log cannot exist before P30 ran
                target.append({"check": f"P{n:02d}.md exists", "ok": ok, "note": "written by this prompt" if ok else "missing"})
                continue
            r = log_ok(text, n)
            ok = r["title"] and r["issue_line"] and r["ran_line"] and r["model_line"] and not r["missing_sections"]
            target.append({"check": f"P{n:02d}.md header and sections", "ok": ok, **r})


@item("F2", "Every prompt ran on the one machine",
      "every log header and every meta.json records a4709e9c5b97ab43 = ENVIRONMENT.md = this machine")
def f2(it: Item) -> None:
    from common import environment
    it.add("ENVIRONMENT.md fingerprint", environment.recorded_fingerprint() == FINGERPRINT, recorded=environment.recorded_fingerprint())
    it.add("this machine now", environment.machine_fingerprint() == FINGERPRINT, now=environment.machine_fingerprint())
    bad = [f"P{n:02d}" for n in range(31) if (EXPLOG / f"P{n:02d}.md").exists()
           and log_ok((EXPLOG / f"P{n:02d}.md").read_text(encoding="utf-8"), n)["fingerprint"] != FINGERPRINT]
    it.add("every experiment log header", not bad, bad=bad)
    runs = all_runs()
    badr = [r for r, m in runs.items() if m["environment"].get("machine_fingerprint") != FINGERPRINT
            or m["environment"].get("recorded_fingerprint") != FINGERPRINT]
    it.add(f"every run meta.json ({len(runs)})", not badr, bad=badr)


@item("F3", "Every results folder is complete",
      "each of results/p00_* ... p30_* has a machine-readable file (JSON or CSV) and a report.md")
def f3(it: Item) -> None:
    manifest = json.loads((REPO / "prompts/manifest.json").read_text(encoding="utf-8"))
    entries = manifest if isinstance(manifest, list) else manifest.get("prompts", manifest)
    entries = entries if isinstance(entries, list) else list(entries.values())
    for e in sorted(entries, key=lambda x: x["number"]):
        folder = REPO / e["results_dir"]
        if e["key"] == PROMPT:
            it.add("P30: written by this run (checked after writing)", True, folder=e["results_dir"])
            continue
        files = [p.name for p in folder.iterdir()] if folder.exists() else []
        machine = any(p.suffix in (".json", ".csv") or p.name.endswith(".csv.gz") for p in folder.rglob("*")) if folder.exists() else False
        it.add(f"{e['key']}: {Path(e['results_dir']).name}", folder.exists() and "report.md" in files and machine)


@item("F4", "Every canonical run is accounted for",
      "every canonical run exists and completed on this machine, from a clean tree or with only later-committed output files of an "
      "earlier clean run; every failed or unfinished run is named in its log or unreferenced")
def f4(it: Item) -> None:
    runs, canon = all_runs(), canonical_runs()
    missing = sorted(r for r in canon if r not in runs)
    it.add("every referenced run has a meta.json", not missing, missing=missing)
    for rid in sorted(canon):
        m = runs.get(rid)
        if m is None:
            continue
        g = m["environment"]["git"]
        ok = m["status"] == "completed" and m["environment"]["machine_fingerprint"] == FINGERPRINT
        detail: dict[str, Any] = {"status": m["status"], "dirty": g["dirty"], "commit": g["commit"][:7]}
        if g["dirty"]:
            changed = g.get("changed_files", [])
            outputs = [c for c in changed if c.startswith("?? ") and c.endswith((".json", ".csv"))
                       and ("/features/mosei/" in c or "/results/" in c)]
            later_ok = []
            for c in outputs:  # untracked outputs: committed later, byte-identical to what the producing run recorded
                rel = c[3:].removeprefix(f"{PRJ}/")
                later_ok.append(rel in recorded_output_hashes() and recorded_output_hashes()[rel] == sha256(PROJECT_ROOT / rel))
            code = [c for c in changed if c not in outputs]
            detail.update({"changed_files": changed, "uncommitted_code_or_specs": code})
            ok = ok and not code and all(later_ok)
        it.add(f"canonical {rid}", ok, **detail)
        INVENTORY["runs"].append({"run_id": rid, "canonical": True, **detail})
    for rid, m in sorted(runs.items()):
        if rid == CTX.get("self_run"):  # this audit run is still running while it checks itself
            continue
        if m["status"] == "completed":
            if rid not in canon:
                INVENTORY["runs"].append({"run_id": rid, "canonical": False, "status": "completed", "dirty": m["environment"]["git"]["dirty"],
                                          "commit": m["environment"]["git"]["commit"][:7]})
            continue
        log = EXPLOG / f"{m['prompt']}.md"
        text = log.read_text(encoding="utf-8") if log.exists() else ""
        stamp = re.search(r"_(\d{8}T(\d{6})Z)_", rid)
        hhmmss = f"{stamp.group(2)[:2]}:{stamp.group(2)[2:4]}:{stamp.group(2)[4:]}" if stamp else "?"
        named = rid in text or (stamp and (stamp.group(1) in text or f"{stamp.group(2)}Z" in text or hhmmss in text))
        ok = bool(named) or rid not in canon
        it.add(f"{m['status']} run {rid}", ok, named_in_log=bool(named), referenced=rid in canon)
        INVENTORY["runs"].append({"run_id": rid, "canonical": rid in canon, "status": m["status"], "dirty": m["environment"]["git"]["dirty"],
                                  "commit": m["environment"]["git"]["commit"][:7], "named_in_log": bool(named)})


@functools.lru_cache(maxsize=1)
def recorded_output_hashes() -> dict[str, str]:
    """SHA-256 values that the producing run recorded for its output files (P28 features run: feature_spec.json and the
    files it lists; the model records' feature_spec_sha256)."""
    out: dict[str, str] = {}
    spec = MF.load_spec()
    for key in ("normalization", "manifest", "bandwidth"):
        out[spec[key]["path"]] = spec[key]["sha256"]
    recs = {read_json(f"results/p28_external_mosei/models/{f}/record.json").get("feature_spec_sha256") for f in ("concat", "gating", "attention")}
    if len(recs) == 1:
        out["features/mosei/feature_spec.json"] = recs.pop()
    return out


@item("F5", "Every prompt issue closed through a merged PR",
      "issues P00-P29 are closed, each by a merged PR whose body says 'Closes #issue'")
def f5(it: Item) -> None:
    issues = json.loads((REPO / "prompts/issues.json").read_text(encoding="utf-8"))
    prs = json.loads(subprocess.run(["gh", "pr", "list", "--state", "merged", "--limit", "200", "--json", "number,title,body"],
                                    cwd=REPO, capture_output=True, text=True, encoding="utf-8").stdout)
    states = json.loads(subprocess.run(["gh", "issue", "list", "--label", "prompt", "--state", "all", "--limit", "100",
                                        "--json", "number,state"], cwd=REPO, capture_output=True, text=True, encoding="utf-8").stdout)
    state = {s["number"]: s["state"] for s in states}
    CTX["prs"] = prs
    for n in range(30):
        num = issues[f"P{n:02d}"]
        pr = [p["number"] for p in prs if re.search(rf"\bCloses #{num}\b", p.get("body") or "")]
        it.add(f"P{n:02d} (#{num}) closed by a merged PR", state.get(num) == "CLOSED" and bool(pr), state=state.get(num), prs=pr)


# ----------------------------------------------------------------------------------------------------------------
# G. undocumented thresholds

GATES = {  # gate -> (owner file, JSON path to the outcome, recorded outcome)
    "SR1": ("results/p02_verify_alignment/alignment.json", ("outcome",), "FAIL"),
    "G1": ("results/p16_compare_distribution_shift/shift.json", ("gate_g1", "outcome"), "PASS"),
    "G2": ("results/p17_semantic_minimality/semantic.json", ("gate_g2", "outcome"), "PASS"),
    "G3": ("results/p18_cross_modal_leakage/leakage.json", ("gate_g3", "outcome"), "FAIL"),
    "G4": ("results/p20_attribution_stability/stability.json", ("g4", "outcome"), "PASS"),
    "G5": ("results/p25_cmc_vs_corruption/behavioral.json", ("g5", "outcome"), "FAIL"),
    "G6": ("results/p28_external_mosei/external_mosei.json", ("gates", "G6"), "NEEDS-JUDGEMENT"),
}


@item("G1", "Gate outcomes consistent everywhere",
      "each gate's criterion is in GATE_CRITERIA.md; its outcome agrees across the owner file, P26, P27, RQ summaries and CLAUDE.md")
def g1(it: Item) -> None:
    crit = (PROJECT_ROOT / "analysis/GATE_CRITERIA.md").read_text(encoding="utf-8")
    heads = {"SR1": r"^## SR1: modality alignment", "G1": r"^### G1 \(P16\)", "G2": r"^### G2 \(P17\)", "G3": r"^### G3 \(P18\)",
             "G4": r"^## G4 \(P20\)", "G5": r"^## G5 \(P25\)", "G6": r"^## G6 \(P28\)"}
    p26 = read_json("results/p26_integrated_quality_table/all_rq/integrated.json")["gates"]
    p27 = {}
    for v in read_json("results/p27_statistical_analysis/all_rq/statistics.json")["verdicts"]:
        p27.update(v.get("gates", {}))
    rq = {n: (REPO / f"paper/rq_summaries/RQ{n}.md").read_text(encoding="utf-8") for n in (1, 2, 3, 4)}
    claude = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
    texts = {"G1": (rq[1], r"\*\*G1: PASS\.\*\*"), "G2": (rq[2], r"G2: .*\*\*PASS\*\*"), "G3": (rq[2], r"G3: .*\*\*FAIL\*\*"),
             "G4": (rq[3], r"G4 \(P20\): PASS"), "G5": (rq[4], r"G5 \(P25\): FAIL"), "G6": (claude, r"G6 NEEDS-JUDGEMENT")}
    for g, (rel, path, expected) in GATES.items():
        o: Any = read_json(rel)
        for k in path:
            o = o[k]
        it.add(f"{g}: criterion in GATE_CRITERIA.md", bool(re.search(heads[g], crit, re.M)))
        agree = {"owner": o}
        if g in p26:
            agree["P26"] = p26[g]
        if g in p27:
            agree["P27"] = p27[g]
        if g in texts:
            agree["text"] = expected if re.search(texts[g][1], texts[g][0]) else "not found"
        it.add(f"{g}: recorded {expected} everywhere", all(v == expected for v in agree.values()), **agree)
    it.add("CLAUDE.md decision 7 keeps G5 FAIL", "G5 stays FAIL" in claude)


def thresholds() -> list[dict[str, Any]]:
    """The threshold inventory: value used by the code/config, where it is documented, and the split it was chosen on."""
    from analysis import inference, qualitative, reuse, shift, stability
    from corruption import occlusion
    from experiments import p03_feature_pipeline as p03
    from experiments import p14_candidate_replacements as p14
    from experiments import p14_spec_evidence as p14e
    from experiments import p15_score_inspection as p15
    from experiments import p28_candidates as p28
    from interventions import conventional, counterfactual
    cfg = load_config()
    p02 = load_config("configs/p02_verify_alignment.yaml")["alignment"]
    sel = inspect_default(counterfactual.CandidateSelector.__init__, "ratio_bounds")
    return [
        dict(name="SR1 I2 transcript similarity", value=p02["i2_similarity"], expected=0.9, spec="analysis/GATE_CRITERIA.md", pattern=r"≥ 0\.9", chosen_on="a priori (P02 pre-registration)"),
        dict(name="SR1 I4 capped-audio minimum frames", value=p02["i4_cap_min_frames"], expected=360, spec="analysis/GATE_CRITERIA.md", pattern=r"≥ 360", chosen_on="a priori"),
        dict(name="SR1 I5 margin / minimum", value=(p02["i5_margin"], p02["i5_min_better"]), expected=(0.2, 0.7), spec="analysis/GATE_CRITERIA.md", pattern=r"max\(s_own \+ 0\.2, 0\.7\)", chosen_on="a priori"),
        dict(name="SR1 I6 recall / margin / minimum", value=(p02["i6_min_recall"], p02["i6_margin"], p02["i6_min_better"]), expected=(0.5, 0.3, 0.6), spec="analysis/GATE_CRITERIA.md", pattern=r"R_own ≥ 0\.5[\s\S]*max\(R_own \+ 0\.3, 0\.6\)", chosen_on="a priori"),
        dict(name="Visual dimension drop |value| > 1e6", value=p03.EXTREME_ABS, expected=1e6, spec="features/FEATURE_SPEC.md", pattern=r"\|value\| > 1e6", chosen_on="training split"),
        dict(name="Normalization std floor", value=p03.STD_FLOOR, expected=1e-8, spec="features/FEATURE_SPEC.md", pattern=r"below 1e-8", chosen_on="a priori"),
        dict(name="Baseline grid hidden / dropout / lr", value=(cfg["baseline"]["grid"]["hidden"], cfg["baseline"]["grid"]["dropout"], cfg["baseline"]["grid"]["lr"]), expected=([64, 128, 256], [0.0, 0.3], [0.001, 0.0001]), spec="config.yaml", pattern=r"hidden: \[64, 128, 256\][\s\S]*dropout: \[0\.0, 0\.3\][\s\S]*lr: \[0\.001, 0\.0001\]", chosen_on="validation MAE (selection)"),
        dict(name="Early stopping patience / max epochs", value=(cfg["baseline"]["patience"], cfg["baseline"]["max_epochs"]), expected=(20, 200), spec="config.yaml", pattern=r"max_epochs: 200[\s\S]*patience: 20", chosen_on="a priori (validation MAE monitored)"),
        dict(name="Bootstrap resamples", value=cfg["statistics"]["bootstrap_resamples"], expected=1000, spec="analysis/STATISTICAL_ANALYSIS_PLAN.md", pattern=r"1,000 resamples", chosen_on="a priori (problem statement §7)"),
        dict(name="Noise severities s", value=tuple(conventional.NOISE_SEVERITY.values()), expected=(0.5, 1.0, 2.0), spec="interventions/CONVENTIONAL_SPEC.md", pattern=r"mild s = 0\.5, medium s = 1\.0, severe s = 2\.0", chosen_on="a priori; sigma from training split"),
        dict(name="k-NN neighbours", value=shift.K_NEIGHBOURS, expected=5, spec="analysis/SHIFT_METRICS.md", pattern=r"5 nearest training rows", chosen_on="a priori"),
        dict(name="MMD bandwidth rule", value="median heuristic", expected="median heuristic", spec="analysis/SHIFT_METRICS.md", pattern=r"median heuristic on the \*\*training split only\*\*", chosen_on="training split"),
        dict(name="Candidate delta (attribute change)", value=p14.DELTA, expected=0.4, spec="interventions/CANDIDATE_SPEC.md", pattern=r"δ = 0\.4", chosen_on="a priori"),
        dict(name="Candidate epsilon (non-target)", value=p14.EPSILON, expected=0.4, spec="interventions/CANDIDATE_SPEC.md", pattern=r"ε = 0\.4", chosen_on="validation coverage (training + validation evidence)"),
        dict(name="Candidate nuisance ratio bounds", value=tuple(sel), expected=(0.5, 2.0), spec="interventions/CANDIDATE_SPEC.md", pattern=r"\[0\.5, 2\]", chosen_on="a priori"),
        dict(name="Probe alpha grid", value=tuple(p14e.ALPHAS), expected=(0.1, 1.0, 10.0, 100.0, 1000.0, 10000.0), spec="interventions/CANDIDATE_SPEC.md", pattern=r"\{0\.1, 1, 10, 100, 1000, 10000\}", chosen_on="validation MSE (selection)"),
        dict(name="MOSEI delta / epsilon (frozen)", value=(p28.DELTA, p28.EPSILON), expected=(0.4, 0.4), spec="analysis/EXTERNAL_MOSEI_SPEC.md", pattern=r"δ = 0\.4, ε = 0\.4", chosen_on="frozen from CH-SIMS"),
        dict(name="P15 soundness bands", value=(p15.soundness(0.30), p15.soundness(0.31), p15.soundness(0.50), p15.soundness(0.51)), expected=("sound", "NEEDS-JUDGEMENT", "NEEDS-JUDGEMENT", "unsound"), spec="interventions/INSPECTION_PROTOCOL.md", pattern=r"≤ 30%[\s\S]*> 50%", chosen_on="a priori"),
        dict(name="Reuse cut-off percentile", value=reuse.CUTOFF_PERCENTILE, expected=90, spec="analysis/GATE_CRITERIA.md", pattern=r"\*\*90th percentile\*\*", chosen_on="training + validation originals"),
        dict(name="G4 chance level of pairwise agreement", value=stability.CHANCE["agreement"], expected=0.5, spec="analysis/STABILITY_SPEC.md", pattern=r"\{0, 1/3, 2/3, 1\} \| 0\.5", chosen_on="a priori"),
        dict(name="Corruption severities", value=tuple(occlusion.SEVERITY.values()), expected=(0.25, 0.5, 0.75), spec="corruption/CORRUPTION_SPEC.md", pattern=r"mild 0\.25, medium 0\.50, severe 0\.75", chosen_on="a priori"),
        dict(name="Significance level", value=inference.ALPHA, expected=0.05, spec="analysis/STATISTICAL_ANALYSIS_PLAN.md", pattern=r"0\.05", chosen_on="a priori"),
        dict(name="P29 tails K = ceil(N/10), k = 3 per pole", value=(qualitative.TAIL_DIVISOR, qualitative.PER_STRATUM), expected=(10, 3), spec="analysis/QUALITATIVE_SELECTION_SPEC.md", pattern=r"K = ⌈0\.10 · N⌉[\s\S]*k = \*\*3 units per \(stratum, pole\)\*\*", chosen_on="test pool (illustration only; tunes nothing)"),
        dict(name="P29 label-grid tolerance", value=qualitative.LABEL_TOL, expected=1e-9, spec="analysis/QUALITATIVE_SELECTION_SPEC.md", pattern=r"1e-9", chosen_on="a priori"),
    ]


def inspect_default(fn: Callable[..., Any], name: str) -> Any:
    import inspect
    return inspect.signature(fn).parameters[name].default


@item("G2", "Every threshold documented and equal to the code",
      "each inventory threshold is stated in its spec with the split it was chosen on and equals the value the code uses")
def g2(it: Item) -> None:
    for t in thresholds():
        text = (PROJECT_ROOT / t["spec"]).read_text(encoding="utf-8")
        documented = bool(re.search(t["pattern"], text))
        equal = t["value"] == t["expected"]
        row = {"threshold": t["name"], "code_value": str(t["value"]), "documented_value": str(t["expected"]), "spec": t["spec"],
               "documented": documented, "code_equals_spec": equal, "chosen_on": t["chosen_on"]}
        INVENTORY["thresholds"].append(row)
        it.add(t["name"], documented and equal, **{k: v for k, v in row.items() if k != "threshold"})
    test_based = [r["threshold"] for r in INVENTORY["thresholds"] if "test" in r["chosen_on"]]
    it.add("only P29's illustration thresholds use the test pool", all(x.startswith("P29") for x in test_based), test_based=test_based)


@item("G3", "Every log documents its decisions", "every experiment log has a non-empty '## Decisions and thresholds' section")
def g3(it: Item) -> None:
    for n in range(31):
        path = EXPLOG / f"P{n:02d}.md"
        if not path.exists():
            it.add(f"P{n:02d}", False, reason="log missing")
            continue
        m = re.search(r"^## Decisions and thresholds\s*$(.*?)(?=^## |\Z)", path.read_text(encoding="utf-8"), re.M | re.S)
        lines = [l for l in (m.group(1).splitlines() if m else []) if l.strip()]
        it.add(f"P{n:02d}", len(lines) > 0, lines=len(lines))


# ----------------------------------------------------------------------------------------------------------------
# H. inconsistent feature extraction

@item("H1", "Source releases are the published files",
      "unaligned_39.pkl and unaligned_50.pkl match the published MMSA SHA-256; label.csv and Raw.zip match P01/P28 records")
def h1(it: Item) -> None:
    cfg = load_config()
    cs = cfg["datasets"]["ch_sims"]
    pkl = sha256(ch_sims.resolve(cs["features_pkl"]))
    it.add("CH-SIMS unaligned_39.pkl = published", pkl == cs["source"]["published_sha256"]["Processed/unaligned_39.pkl"], sha256=pkl)
    prov = read_json("results/p01_audit_ch_sims/audit.json")["provenance"]
    for key, rel in (("label.csv", cs["label_csv"]), ("Raw.zip", cs["raw_zip"])):
        cur = sha256(ch_sims.resolve(rel))
        it.add(f"CH-SIMS {key} = P01 record", cur == prov[key]["sha256"], sha256=cur)
    rep = CTX.get("p28_audit_replay")
    if rep is None:
        it.add("MOSEI hashes (from the H5 replay)", False, reason="H5 replay did not run")
        return
    mo = cfg["datasets"]["cmu_mosei"]
    stored = read_json("results/p28_external_mosei/audit.json")
    it.add("MOSEI unaligned_50.pkl = published", rep["pkl_sha256"] == mo["source"]["published_sha256"]["Processed/unaligned_50.pkl"])
    it.add("MOSEI label.csv = P28 record", rep["label_csv_sha256"] == stored["label_csv_sha256"])
    it.add("MOSEI Raw.zip = P28 record", rep["raw_clips"]["raw_zip_sha256"] == stored["raw_clips"]["raw_zip_sha256"])


@item("H2", "CH-SIMS features rebuild exactly",
      "re-pooling the release with the committed P03 code reproduces the 6 arrays bit for bit, the manifest and the normalization; "
      "dropped dims [288, 289, 290]")
def h2(it: Item) -> None:
    from experiments import p03_feature_pipeline as p03
    cfg = load_config()
    manifest, seqs = p03.collect(ch_sims.load_features(ch_sims.resolve(cfg["datasets"]["ch_sims"]["features_pkl"])))
    n = len(manifest)
    manifest["excluded_train_use"] = manifest["id"].isin(ch_sims.excluded_ids("train")).astype(int)
    manifest["excluded_eval_use"] = manifest["id"].isin(ch_sims.excluded_ids("eval")).astype(int)
    train_rows = np.flatnonzero(((manifest["split"] == "train") & (manifest["excluded_train_use"] == 0)).to_numpy())
    frames = np.concatenate([seqs["visual"][k] for k in train_rows])
    dropped = np.flatnonzero((np.abs(frames) > p03.EXTREME_ABS).any(axis=0)).tolist()
    it.add("dropped visual dimensions (training rule)", dropped == [288, 289, 290], dropped=dropped)
    keep_v = np.setdiff1d(np.arange(frames.shape[1]), dropped)
    manifest["visual_degenerate"] = [int(len(s) > 2 and len(np.unique(s, axis=0)) <= 2) for s in seqs["visual"]]
    raw, stats = {}, {}
    for m in F.MODALITIES:
        d = len(keep_v) if m == "visual" else seqs[m][0].shape[1]
        out = np.full((n, d), np.nan)
        missing = np.zeros(n, dtype=int)
        for k, s in enumerate(seqs[m]):
            if len(s) == 0:
                missing[k] = 1
                continue
            out[k] = (s[:, keep_v] if m == "visual" else s).mean(axis=0)
        manifest[f"missing_{m}"] = missing
        raw[m] = out
    for m in F.MODALITIES:
        mu, sd = raw[m][train_rows].mean(axis=0), raw[m][train_rows].std(axis=0)
        sd = np.where(sd < p03.STD_FLOOR, 1.0, sd)
        stats[m] = {"mean": mu.tolist(), "std": sd.tolist(), "n_train": int(len(train_rows))}
        z = ((raw[m] - mu) / sd).astype(np.float32)
        for kind, arr in (("raw", raw[m].astype(np.float32)), ("z", z)):
            stored = np.load(F.array_path(m, kind))
            it.add(f"{m}_{kind} bit-identical", arr.dtype == stored.dtype and arr.shape == stored.shape and np.array_equal(arr, stored),
                   shape=list(arr.shape))
    buf = io.StringIO()
    manifest.to_csv(buf, index=False, lineterminator="\n")
    it.add("manifest.csv identical", buf.getvalue() == F.MANIFEST_CSV.read_text(encoding="utf-8"))
    it.add("normalization_train.json identical", json.dumps(stats) + "\n" == F.NORMALIZATION_JSON.read_text(encoding="utf-8"))
    CTX["missing_flags"] = {m: int(manifest[f"missing_{m}"].sum()) for m in F.MODALITIES}


@item("H3", "Array hashes and dimensions consistent",
      "the 12 feature arrays match their feature specs; model input dims 1,507 and 877 equal the sums of modality dims")
def h3(it: Item) -> None:
    for name, mod, spec in (("CH-SIMS", F, F.load_spec()), ("MOSEI", MF, MF.load_spec())):
        bad = [k for k, v in spec["arrays"].items() if sha256(PROJECT_ROOT / v["path"]) != v["sha256"]]
        it.add(f"{name}: 6 arrays match the feature spec", not bad and len(spec["arrays"]) == 6, mismatches=bad)
        shapes = {k: list(np.load(PROJECT_ROOT / v["path"], mmap_mode="r").shape) for k, v in spec["arrays"].items()}
        it.add(f"{name}: array shapes equal the spec", all(shapes[k] == v["shape"] for k, v in spec["arrays"].items()))
    fz = read_json("frozen_baseline.json")["model"]["in_dim"]
    it.add("CH-SIMS model input 1,507 = 768 + 33 + 706", fz == sum(F.load_spec()["dims"].values()) == 1507)
    mo = read_json("results/p28_external_mosei/models/concat/record.json")["model"]["in_dim"]
    it.add("MOSEI model input 877 = 768 + 74 + 35", mo == sum(MF.load_spec()["dims"].values()) == 877)


@item("H4", "Re-encoding checks recorded as passing",
      "P02 I3, P24 C1-C3 and P28's text-encoder and C1/C2 checks are recorded as passing")
def h4(it: Item) -> None:
    a = read_json("results/p02_verify_alignment/alignment.json")
    i3 = a["counts"]["i3"] if "i3" in a.get("counts", {}) else None
    it.add("P02 I3: stored text features = bert-base-chinese for all 2,281 samples", i3 is not None and _only_ok(i3), counts=i3,
           key_stat=a["key_stats"]["i3"])
    c = read_json("results/p24_controlled_corruption/degradation.json")["checks"]
    it.add("P24 C1 text re-encoding within tolerance", c["C1_text_reencoding_max_abs"] <= c["C1_tolerance"], value=c["C1_text_reencoding_max_abs"])
    it.add("P24 C2 audio/visual pooling exact", c["C2_audio_visual_pooling"] == "exact")
    it.add("P24 C3 originals = P09 reference", c["C3_originals_vs_p09_reference_max_abs"] <= c["C3_tolerance"])
    m = read_json("results/p28_external_mosei/external_mosei.json")["corruption_checks"]
    it.add("P28 C1 text re-encoding within tolerance", m["C1_max_abs_diff"] <= m["C1_tol"], value=m["C1_max_abs_diff"])
    it.add("P28 C2 audio/visual pooling exact", m["C2_exact"] is True)
    t = read_json("results/p28_external_mosei/audit.json")["text_encoder_check_train"]
    cos = min(r["mean_cosine"] for r in t["rows"])
    it.add("P28 bert-base-uncased reproduces stored text features (20 training rows)", len(t["rows"]) == 20 and cos > 0.999999, min_cosine=cos)


def _only_ok(counts: Any) -> bool:
    if isinstance(counts, dict):
        bad = {k: v for k, v in counts.items() if k.upper() not in ("OK", "EXACT", "TOTAL", "N", "CHECKED") and v}
        return not bad
    return False


@item("H5", "MOSEI data audit reproduces from committed code",
      "the committed p28_mosei_audit.py re-run into a scratch folder gives the stored audit.json apart from the run fields")
def h5(it: Item) -> None:
    from experiments import p28_mosei_audit as audit
    scratch = SCRATCH / "p28_audit_replay"
    shutil.rmtree(scratch, ignore_errors=True)
    with redirected(audit, scratch):
        assert audit.main([]) == 0
    new = json.loads((output_dir("results", "P28", audit.SLUG, root=scratch) / "audit.json").read_text(encoding="utf-8"))
    old = read_json("results/p28_external_mosei/audit.json")
    CTX["p28_audit_replay"] = new
    run_fields = {"run_id", "run_dir", "git_commit"}
    keys = sorted((set(new) | set(old)) - run_fields)
    differ = [k for k in keys if not _json_equal(new.get(k), old.get(k))]
    it.add("audit.json equal apart from run_id, run_dir, git_commit", not differ, differing_keys=differ, keys=len(keys))
    it.add("replay ran on committed code", not _replay_dirty(scratch))


def _json_equal(a: Any, b: Any, tol: float = 1e-9) -> bool:
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_json_equal(a[k], b[k], tol) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_json_equal(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, float) or isinstance(b, float):
        try:
            return (math.isnan(a) and math.isnan(b)) or abs(float(a) - float(b)) <= tol * max(1.0, abs(float(b)))
        except TypeError:
            return False
    return a == b


def _replay_dirty(scratch: Path) -> bool:
    metas = list(scratch.glob("logs/*/*/meta.json"))
    changed = []
    for f in metas:
        g = json.loads(f.read_text(encoding="utf-8"))["environment"]["git"]
        changed += [c for c in g.get("changed_files", []) if not c.endswith(("p30_reproducibility_audit.py", "AUDIT_CHECKLIST.md"))
                    and "p30_reproducibility_audit" not in c and "paper/" not in c]
    return bool(changed)


@item("H6", "Missing-modality imputation consistent", "N/A: the imputation never fires")
def h6(it: Item) -> None:
    ch = {m: int(chsims()["manifest"][f"missing_{m}"].sum()) for m in F.MODALITIES}
    mo = {m: int(mosei()["manifest"][f"missing_{m}"].sum()) for m in MF.MODALITIES}
    it.na = (f"FEATURE_SPEC §4 imputation never fires: missing flags CH-SIMS {ch}, CMU-MOSEI {mo}"
             + (f"; the H2 rebuild gives {CTX['missing_flags']}" if "missing_flags" in CTX else "") + ".")
    if any(ch.values()) or any(mo.values()):
        it.na = None
        it.add("missing flags all zero", False, ch_sims=ch, mosei=mo)


# ----------------------------------------------------------------------------------------------------------------
# I. RAMWN / TG-RAMWN

EXCLUDED_RE = re.compile(r"tg[-_ ]?ramwn|ramwn|major-project-phase-2|modality reweighting", re.I)
CODE_EXT = (".py", ".yaml", ".yml", ".json", ".csv", ".sh", ".txt", ".toml", ".cfg", ".ini", ".gz")
OWN_FILES = {f"{PRJ}/experiments/p30_reproducibility_audit.py"}  # holds the search pattern itself
DOC_DIRS = ("docs/", "content/", "prompts/", "paper/", ".claude/")  # the professor's documents, issue bodies, logs, workflow


@item("I1", "Nothing refers to the excluded projects",
      "no tracked code, configuration or result file mentions RAMWN, TG-RAMWN, major-project-phase-2 or 'Modality Reweighting'; "
      "documentation mentions are prohibitions only")
def i1(it: Item) -> None:
    code_hits, doc_hits, contexts = [], [], []
    for p in tracked_files():
        if p in OWN_FILES or p.endswith((".png", ".pt", ".docx", ".gz", ".pdf", ".jpg")):
            continue
        try:
            text = (REPO / p).read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError):
            continue
        lines = text.splitlines()
        for i, line in enumerate(lines, 1):
            if EXCLUDED_RE.search(line):
                is_doc = p.endswith((".md", ".docx")) or p.startswith(DOC_DIRS)
                (doc_hits if is_doc else code_hits).append(f"{p}:{i}: {line.strip()[:160]}")
                if is_doc:  # the sentence may start on an earlier line of the same paragraph
                    contexts.append(" ".join(l.strip() for l in lines[max(0, i - 3):i]))
    neg = re.compile(r"\b(not|never|no|without|exclud|forbid|prohibit|standalone|don't|do not|must not|nothing|none|rather than|"
                     r"avoid|instead of|unlike|separate|independent|reuse)", re.I)
    it.add("no mention in tracked code, configuration or result files", not code_hits, hits=code_hits)
    unclear = [h for h, ctx in zip(doc_hits, contexts) if not neg.search(ctx)]
    it.add(f"documentation mentions ({len(doc_hits)}) are prohibitions or exclusions", not unclear, unclear=unclear)
    it.notes.append(f"{len(doc_hits)} documentation mentions, all listed in checklist.json.")
    it.checks[-1]["mentions"] = doc_hits


@item("I2", "Every import from an allowed source",
      "imports resolve to the standard library, requirements.txt packages or this project's packages; no sys.path change; "
      "no absolute path outside the repository")
def i2(it: Item) -> None:
    req = (PROJECT_ROOT / "requirements.txt").read_text(encoding="utf-8")
    dists = {re.split(r"[=<> ]", l.strip())[0].lower() for l in req.splitlines() if l.strip() and not l.startswith(("#", "-"))}
    import_name = {"scikit-learn": "sklearn", "pyyaml": "yaml"}
    allowed3 = {import_name.get(d, d) for d in dists}
    own = {p.name for p in PROJECT_ROOT.iterdir() if (p / "__init__.py").exists()} | {"tests", "conftest"}
    stdlib = set(sys.stdlib_module_names)
    files = [p for p in tracked_files() if p.endswith(".py")]
    bad, syspath, abspath = [], [], []
    abs_re = re.compile(r"""["'](?:[A-Za-z]:[\\/]|/home/|/Users/|/mnt/)""")  # drive letters and home folders
    for p in files:
        src = (REPO / p).read_text(encoding="utf-8")
        tree = ast.parse(src)
        for node in ast.walk(tree):
            mods = []
            if isinstance(node, ast.Import):
                mods = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                mods = [node.module]
            for mod in mods:
                top = mod.split(".")[0]
                if top not in stdlib and top not in allowed3 and top not in own:
                    bad.append(f"{p}: {mod}")
        if p in OWN_FILES:  # this file holds the search patterns themselves
            continue
        for m in re.finditer(r"sys\.path\.(?:insert|append)\((.*)\)|PYTHONPATH", src):
            syspath.append(f"{p}: {m.group(0)}")
        if abs_re.search(src):
            abspath.append(p)
    it.add(f"{len(files)} Python files: every import allowed", not bad, disallowed=bad, third_party_allowed=sorted(allowed3))
    it.add("no sys.path manipulation", not syspath, files=syspath)
    it.add("no absolute path outside the repository in code", not abspath, files=abspath)
    cfg_hits = [p for p in tracked_files() if p.endswith((".yaml", ".yml")) and abs_re.search((REPO / p).read_text(encoding="utf-8"))]
    it.add("no absolute path in configuration files", not cfg_hits, files=cfg_hits)


@item("I3", "Every model file belongs to this study",
      "every tracked .pt is recorded (path, SHA-256) by a results file written by a logged run on this machine")
def i3(it: Item) -> None:
    rows = CTX.get("checksum_rows", [])
    runs = all_runs()
    for p in [p for p in tracked_files() if p.endswith((".pt", ".pth", ".ckpt", ".safetensors", ".bin"))]:
        rel = p.removeprefix(f"{PRJ}/")
        rec = [r for r in rows if r["path"] == rel and r["ok"]]
        logged = False
        for r in rec:
            d = read_json(r["recorded_in"])
            rid = d.get("run_id")
            logged |= rid in runs and runs[rid]["environment"]["machine_fingerprint"] == FINGERPRINT
        it.add(rel, bool(rec) and logged, recorded_in=sorted({r["recorded_in"] for r in rec}))


METHOD_FILES = ("interventions/counterfactual.py", "interventions/conventional.py", "analysis/cmc.py", "models/frozen.py", "models/mlp.py")
SR6_RE = re.compile(r"reliab|uncertain|trust|gnn|graph|hypergraph|gat_conv|message_pass", re.I)


@item("I4", "SR6: no extra mechanism in the method",
      "no reliability, uncertainty, trust, GNN or hypergraph identifiers in the method code; no graph-learning package required")
def i4(it: Item) -> None:
    for rel in METHOD_FILES:
        tree = ast.parse((PROJECT_ROOT / rel).read_text(encoding="utf-8"))
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                names.add(node.id)
            elif isinstance(node, ast.Attribute):
                names.add(node.attr)
            elif isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)):
                names.add(node.name)
            elif isinstance(node, ast.arg):
                names.add(node.arg)
            elif isinstance(node, ast.alias):
                names.add(node.name)
        hits = sorted(n for n in names if SR6_RE.search(n))
        it.add(f"{rel}: no such identifier", not hits, hits=hits)
    lock = (PROJECT_ROOT / "requirements-lock.txt").read_text(encoding="utf-8").lower()
    graph = [x for x in ("torch-geometric", "torch_geometric", "dgl", "torch-scatter", "torch-sparse", "pyg-lib") if re.search(rf"^{x}==", lock, re.M)]
    it.add("no graph-learning package in requirements-lock.txt", not graph, found=graph)
    imports = [p for p in tracked_files() if p.endswith(".py")
               and re.search(r"^\s*(?:import|from)\s+(?:networkx|torch_geometric|dgl)\b", (REPO / p).read_text(encoding="utf-8"), re.M)]
    it.add("no graph library imported by any project file", not imports, files=imports)
    if re.search(r"^networkx==", lock, re.M):
        it.notes.append("networkx (a graph-analysis library, no learning component) is in requirements-lock.txt only as a "
                        "transitive dependency of PyTorch (pip: 'Required-by: torch'); no project file imports it.")


@item("I5", "Only this study's repository is used", "one remote (this study's), no submodules")
def i5(it: Item) -> None:
    remotes = sorted(set(git("remote", "-v").split()))
    urls = [r for r in remotes if "github.com" in r]
    it.add("one remote: lucenity0/major-project", urls == ["https://github.com/lucenity0/major-project.git"], remotes=urls)
    it.add("no submodules", not (REPO / ".gitmodules").exists() and not git("submodule", "status").strip())


# ----------------------------------------------------------------------------------------------------------------
# J. ground rules

@item("J1", "No AI attribution anywhere",
      "check_attribution.sh --all prints OK; no PR title or body matches attribution_patterns.txt")
def j1(it: Item) -> None:
    bash = shutil.which("bash") or "bash"
    out = subprocess.run([bash, "scripts/check_attribution.sh", "--all"], cwd=REPO, capture_output=True, text=True, encoding="utf-8",
                         errors="replace")
    it.add("check_attribution.sh --all", out.returncode == 0 and "OK" in out.stdout, output=out.stdout.strip()[-200:])
    pats = [re.compile(l.strip(), re.I) for l in (REPO / "scripts/attribution_patterns.txt").read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.startswith("#")]
    prs = CTX.get("prs") or json.loads(subprocess.run(["gh", "pr", "list", "--state", "all", "--limit", "200", "--json", "number,title,body"],
                                                      cwd=REPO, capture_output=True, text=True, encoding="utf-8").stdout)
    hits = [p["number"] for p in prs if any(r.search(f"{p['title']}\n{p.get('body') or ''}") for r in pats)]
    it.add(f"{len(prs)} merged PR titles and bodies", not hits, hits=hits)


@item("J2", "No data, large files or secrets in git",
      "nothing under data/raw or data/processed, no .npy/.npz/.pkl, no blob over 50 MB in history; no token-like secret tracked")
def j2(it: Item) -> None:
    objs = git("rev-list", "--objects", "--all").splitlines()
    paths = {l.split(" ", 1)[0]: l.split(" ", 1)[1] for l in objs if " " in l}
    batch = subprocess.run(["git", "cat-file", "--batch-check=%(objecttype) %(objectname) %(objectsize)"], cwd=REPO,
                           input="\n".join(paths) + "\n", capture_output=True, text=True, encoding="utf-8").stdout.split("\n")
    big, data, arrays = [], [], []
    for line in batch:
        parts = line.split()
        if len(parts) != 3 or parts[0] != "blob":
            continue
        path = paths.get(parts[1], "")
        if int(parts[2]) > 50 * 1024 * 1024:
            big.append(f"{path} ({int(parts[2]) / 2**20:.1f} MB)")
        if re.search(r"(^|/)data/(raw|processed)/", path) and not path.endswith(".gitkeep"):
            data.append(path)
        if path.endswith((".npy", ".npz", ".pkl")):
            arrays.append(path)
    it.add(f"{len(paths)} objects in history: no blob over 50 MB", not big, big=big)
    it.add("no file under data/raw or data/processed ever committed", not data, files=data[:20])
    it.add("no .npy/.npz/.pkl ever committed", not arrays, files=arrays[:20])
    largest = max((int(l.split()[2]) for l in batch if l.startswith("blob")), default=0)
    it.notes.append(f"Largest blob in history: {largest / 2**20:.1f} MB.")
    secret = re.compile(r"ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY|"
                        r"xox[baprs]-[A-Za-z0-9-]{10,}|\bsk-[A-Za-z0-9]{32,}|\bhf_[A-Za-z0-9]{30,}")
    hits = []
    for p in tracked_files():
        if p in OWN_FILES:
            continue
        try:
            if secret.search((REPO / p).read_text(encoding="utf-8")):
                hits.append(p)
        except (UnicodeDecodeError, FileNotFoundError):
            continue
    it.add("no token-like secret in tracked files", not hits, files=hits)


@item("J3", "Every pre-registration commit stays visible", "every pre-registration commit is reachable from main (or HEAD for P30)")
def j3(it: Item) -> None:
    pre = CTX.get("preregistrations") or preregistrations()
    for r in pre:
        ref = "HEAD" if r["prompt"] == PROMPT else "origin/main"
        it.add(f"{r['commit']} {r['prompt']}: reachable from {ref}", is_ancestor(r["commit"], ref), subject=r["subject"])


# ----------------------------------------------------------------------------------------------------------------
# K. transcription and integrity

BASELINES = {"Text": "p05_text_baseline", "Audio": "p06_audio_baseline", "Visual": "p07_visual_baseline", "T+A+V": "p08_multimodal_concat_baseline"}
TABLE_DOCS = ("paper/tables/table_02_baseline_performance.md", "paper/experiment_log/P08.md", "paper/checkpoints/phase-0-1.md",
              "paper/experiment_log/P27.md", f"{PRJ}/results/p27_statistical_analysis/report.md",
              f"{PRJ}/results/p27_statistical_analysis/all_rq/report.md")
METRIC_OF = {"mae": "mae", "pearson": "pearson", "acc-2": "acc2", "f1": "f1"}


def baseline_cells(text: str) -> list[dict[str, Any]]:
    """Every 'mean ± std', CI and seed-std cell of the baseline-performance tables in a document."""
    cells: list[dict[str, Any]] = []
    header: list[str] | None = None
    for line in text.splitlines():
        if not line.startswith("|"):
            header = None if not line.strip() else header
            m = re.search(r"Its test 95% CI is MAE \[([\d.]+), ([\d.]+)\], r \[([\d.]+), ([\d.]+)\], Acc-2 \[([\d.]+), ([\d.]+)\], "
                          r"F1 \[([\d.]+), ([\d.]+)\]", line)
            if m:
                for i, met in enumerate(("mae", "pearson", "acc2", "f1")):
                    for j, end in enumerate(("lower", "upper")):
                        cells.append({"model": "T+A+V", "metric": met, "kind": f"ci_{end}", "shown": m.group(1 + 2 * i + j)})
            continue
        cols = [c.strip().strip("*").strip() for c in line.strip().strip("|").split("|")]
        if any(re.fullmatch(r"mae\s*↓?", c.lower()) for c in cols):  # a header cell is exactly "MAE" (a CI cell starts with "MAE [")
            header = [c.lower().replace("↓", "").replace("↑", "").strip() for c in cols]
            continue
        if header is None or set(line) <= set("|-: "):
            continue
        name = cols[0]
        model = next((k for k in ("T+A+V", "Text", "Audio", "Visual") if name.startswith(k)), None)
        if model is None:
            continue
        for h, c in zip(header, cols):
            key = next((v for k, v in METRIC_OF.items() if h == k or h.startswith(k + " ")), None)  # "pearson r" -> pearson
            pm = re.fullmatch(r"([\d.]+) ± ([\d.]+)", c)
            if key and pm:
                cells += [{"model": model, "metric": key, "kind": "mean", "shown": pm.group(1)},
                          {"model": model, "metric": key, "kind": "std", "shown": pm.group(2)}]
            elif h == "ci":
                for met, lo, hi in re.findall(r"(MAE|r) \[([\d.]+), ([\d.]+)\]", c):
                    k2 = "mae" if met == "MAE" else "pearson"
                    cells += [{"model": model, "metric": k2, "kind": "ci_lower", "shown": lo},
                              {"model": model, "metric": k2, "kind": "ci_upper", "shown": hi}]
            elif h == "seed std":
                for met, v in re.findall(r"(MAE|r) ([\d.]+)", c):
                    cells.append({"model": model, "metric": "mae" if met == "MAE" else "pearson", "kind": "std", "shown": v})
    return cells


def stored_value(model: str, metric: str, kind: str) -> float:
    r = read_json(f"results/{BASELINES[model]}/results.json")
    if kind in ("mean", "std"):
        return r["metrics"]["test"][metric][kind]
    return r["test_ci95"][metric][0 if kind == "ci_lower" else 1]


@item("K1", "Baseline-performance table matches the stored results",
      "every copy (Table 2, P08 log, Phase 0-1 checkpoint, P27 log and reports) matches P05-P08 results.json to the precision shown")
def k1(it: Item) -> None:
    it.found_checks = []
    CTX["k1_mismatches"] = {"as_found": [], "final": []}
    for doc in TABLE_DOCS:
        for target, rev, key in ((it.found_checks, BASE_COMMIT, "as_found"), (it.checks, None, "final")):
            text = file_at(rev, doc) if rev else (REPO / doc).read_text(encoding="utf-8")
            cells = baseline_cells(text)
            bad = []
            for c in cells:
                ok, diff = shown_ok(c["shown"], stored_value(c["model"], c["metric"], c["kind"]))
                if not ok:
                    bad.append({**c, "stored": stored_value(c["model"], c["metric"], c["kind"]), "abs_diff": diff, "doc": doc})
            CTX["k1_mismatches"][key] += bad
            target.append({"check": f"{doc}: {len(cells)} cells", "ok": bool(cells) and not bad, "cells": len(cells), "mismatches": bad})


@item("K2", "FROZEN.md matches", "FROZEN.md's reference performance equals freeze.json")
def k2(it: Item) -> None:
    text = (PROJECT_ROOT / "FROZEN.md").read_text(encoding="utf-8")
    ev = read_json("results/p09_freeze_baseline/freeze.json")["evaluation"]
    for split in ("valid", "test"):
        m = re.search(rf"^\| {split} \| ([\d.]+) / ([\d.]+) / ([\d.]+) / ([\d.]+) \| ([\d.]+) ± ([\d.]+) \| ([\d.]+) ± ([\d.]+) \|", text, re.M)
        if not m:
            it.add(f"{split} row present", False)
            continue
        shown = m.groups()
        stored = [ev[split]["primary"][k] for k in ("mae", "pearson", "acc2", "f1")] + \
                 [ev[split]["mean"]["mae"], ev[split]["std"]["mae"], ev[split]["mean"]["pearson"], ev[split]["std"]["pearson"]]
        res = [shown_ok(s, v) for s, v in zip(shown, stored)]
        it.add(f"{split}: 8 numbers", all(r[0] for r in res), max_abs_diff=max(r[1] for r in res))
    it.add("reproduction max |difference| 9.1e-07 as stated", "9.1e-07" in text and abs(read_json("results/p09_freeze_baseline/freeze.json")["reproduction_max_abs_diff"] - 9.1e-7) < 5e-9)


ALIASES = {"candidates_sha256": "results/p14_candidate_replacements/candidates.csv",
           "p19_predictions_sha256": "results/p19_compute_cmc/predictions.csv"}
BIG_SOURCES = ("data/raw/",)  # source releases: hashed in H1


def checksum_pairs() -> list[dict[str, Any]]:
    pat = re.compile(r"^[0-9a-f]{64}$")
    pairs: list[dict[str, Any]] = []

    def walk(o: Any, where: str, f: Path) -> None:
        rel = f.relative_to(PROJECT_ROOT).as_posix()
        if isinstance(o, dict):
            if isinstance(o.get("path"), str) and isinstance(o.get("sha256"), str) and pat.match(o["sha256"]):
                pairs.append({"recorded_in": rel, "where": where, "path": o["path"], "sha256": o["sha256"]})
            for k, v in o.items():
                if isinstance(v, str) and pat.match(v):
                    if "/" in k and k.endswith((".csv", ".json", ".pt", ".npy", ".md", ".gz")):
                        pairs.append({"recorded_in": rel, "where": f"{where}/{k}", "path": k, "sha256": v})
                    elif k in ALIASES and not rel.startswith("results/p28"):
                        pairs.append({"recorded_in": rel, "where": f"{where}/{k}", "path": ALIASES[k], "sha256": v})
                    elif isinstance(o.get("path"), str) and k.endswith(".csv") and "/" not in k:  # companion files listed under a folder
                        pairs.append({"recorded_in": rel, "where": f"{where}/{k}", "path": f"{o['path']}/{k}", "sha256": v})
                walk(v, f"{where}/{k}", f)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f"{where}[{i}]", f)

    files = sorted(RESULTS.rglob("*.json")) + [PROJECT_ROOT / "frozen_baseline.json", F.SPEC_JSON, MF.FEATURE_DIR / "feature_spec.json"]
    for f in files:
        if "p30_reproducibility_audit" in f.as_posix():
            continue
        walk(json.loads(f.read_text(encoding="utf-8")), "", f)
    return pairs


@item("K3", "No result file changed after it was recorded or consumed",
      "every recorded (path, SHA-256) pair in results/**/*.json and every input-checksum record of P16-P29 matches the current file")
def k3(it: Item) -> None:
    rows = []
    for p in checksum_pairs():
        path = p["path"]
        if path.startswith(BIG_SOURCES) or path.startswith("Processed/"):
            rows.append({**p, "ok": True, "status": "source release (hashed in H1)"})
            continue
        cand = [PROJECT_ROOT / path, REPO / path]
        f = next((c for c in cand if c.is_file()), None)
        if f is None:
            rows.append({**p, "ok": False, "status": "file missing"})
            continue
        cur = sha256(f)
        rows.append({**p, "ok": cur == p["sha256"], "status": "match" if cur == p["sha256"] else f"mismatch (now {cur[:12]})"})
    CTX["checksum_rows"] = rows
    INVENTORY["checksums"] = rows
    bad = [f"{r['recorded_in']}{r['where']} -> {r['path']}: {r['status']}" for r in rows if not r["ok"]]
    it.add(f"{len(rows)} recorded checksums", bool(rows) and not bad, mismatches=bad,
           verified=sum(r["status"] == "match" for r in rows), sources=sum(r["status"].startswith("source") for r in rows))
    p27 = read_json("results/p27_statistical_analysis/statistics.json")["inputs_sha256"]
    it.add(f"P27 inputs ({len(p27)}) unchanged", all(sha256(PROJECT_ROOT / k) == v for k, v in p27.items()))


@item("K4", "P15's ratings untouched (decision 1)",
      "no file under results/p15_manual_inspection/ modified or deleted after the closure decision on 2026-10-27")
def k4(it: Item) -> None:
    folder = f"{PRJ}/results/p15_manual_inspection/"
    before = git("rev-list", "-1", "--before=2026-10-27T00:00:00Z", "origin/main").strip()
    diff = git("diff", "--name-status", before, "HEAD", "--", folder).splitlines()
    changed = [d.split("\t", 1)[1] for d in diff if not d.startswith("A\t")]
    added = [d.split("\t", 1)[1] for d in diff if d.startswith("A\t")]
    by = git("log", "--format=%h %s", f"{before}..HEAD", "--", *changed).splitlines() if changed else []
    it.add("no existing P15 result file modified or deleted" + (f" ({len(changed)} modified by {', '.join(b.split()[0] for b in by)})" if changed else ""),
           not changed, baseline_commit=before[:7], changed=changed, commits=by)
    # what the modification did: every rating, class and timestamp compared with the pre-closure version
    for rel in [c for c in changed if c.endswith("evaluator_results.csv")]:
        old = pd.read_csv(io.StringIO(file_at(before, rel)), dtype=str, keep_default_na=False)
        new = pd.read_csv(REPO / rel, dtype=str, keep_default_na=False)
        cols = [c for c in old.columns if c != "inspector"]
        same = list(old.columns) == list(new.columns) and old[cols].equals(new[cols])
        it.notes.append(f"{Path(rel).name}: {len(new)} rows; every column except 'inspector' identical to the pre-closure version: {same}; "
                        f"'inspector' changed from a personal name (not repeated here) to {sorted(set(new['inspector']))}.")
        CTX["k4_ratings_identical"] = same
    it.notes.append(f"Added after 2026-10-27 (post-hoc scale-direction check): {[Path(a).name for a in added]}")
    s = read_json("results/p15_manual_inspection/summary.json")
    it.add("P15 summary outcome still 'unsound'", s.get("outcome") == "unsound" or "unsound" in json.dumps(s))


# ----------------------------------------------------------------------------------------------------------------
# outputs

ORDER = ["K3", "B2", "C3", "H5", "A1", "A2", "A3", "A4", "A5", "A6", "B1", "B3", "B4", "B5", "C1", "C2", "C4", "D1", "D2", "D3", "D4",
         "E1", "E2", "E3", "E4", "F1", "F2", "F3", "F4", "F5", "G1", "G2", "G3", "H1", "H2", "H3", "H4", "H6", "I1", "I2", "I3", "I4",
         "I5", "J1", "J2", "J3", "K1", "K2", "K4"]  # K3/B2/C3/H5 first: later items reuse what they record


def checklist_table(items: list[Item]) -> list[dict[str, Any]]:
    return [{"id": i.id, "category": CATEGORIES[i.id[0]], "title": i.title, "status_as_found": i.found, "status_final": i.final,
             "stopping_rules": STOPPING_RULE.get(i.id[0], ""), "checks": len(i.checks), "failed": sum(not c["ok"] for c in i.checks),
             "summary": summary_line(i)} for i in items]


def summary_line(i: Item) -> str:
    if i.na:
        return i.na
    if i.error:
        return f"could not be verified: {i.error}"
    failed = [c["check"] for c in i.checks if not c["ok"]]
    found = [] if i.found_checks is None else [c["check"] for c in i.found_checks if not c["ok"]]
    if failed:
        note = next((n for n in i.notes if not n.startswith(("Traceback", "Added", "Amendment"))), "")
        return f"{len(failed)} of {len(i.checks)} checks failed: " + "; ".join(failed[:4]) + (f". Note: {note[:220]}" if note else "")
    if found:
        return f"all {len(i.checks)} checks pass after P30's correction; as found {len(found)} failed: " + "; ".join(found[:3])
    return f"all {len(i.checks)} checks pass"


def fmt_detail(c: dict[str, Any]) -> str:
    keep = {k: v for k, v in c.items() if k not in ("check", "ok", "mentions", "cells", "probes") and v not in (None, [], {})}
    s = json.dumps(keep, ensure_ascii=False, default=str)
    return (s[:300] + " …") if len(s) > 300 else s


def write_report(path: Path, res: dict[str, Any], items: list[Item]) -> None:
    n = {s: sum(i.final == s for i in items) for s in (PASS, FAIL, NA)}
    nf = {s: sum(i.found == s for i in items) for s in (PASS, FAIL, NA)}
    L = [f"# P30 — Reproducibility audit", "",
         f"Run `{res['run_id']}` · commit `{res['git_commit'][:7]}` · checklist pre-registered in `analysis/AUDIT_CHECKLIST.md` "
         f"(commit `{CHECKLIST_COMMIT}`) · as found = `main` at `{BASE_COMMIT}`.", "",
         f"**Final: {n[PASS]} PASS, {n[FAIL]} FAIL, {n[NA]} NOT APPLICABLE** of {len(items)} items "
         f"(as found: {nf[PASS]} PASS, {nf[FAIL]} FAIL, {nf[NA]} N/A). "
         f"{sum(len(i.checks) for i in items)} individual checks.", "",
         "Items that test a stopping rule: A (SR1, SR2), B (SR2, SR3), C (SR2), I (SR6). Every FAIL is assessed for a "
         "stopping-rule violation in the P30 experiment log.", "",
         "## Final reproducibility checklist", "", "| ID | Item | As found | Final | Evidence |", "|---|---|---|---|---|"]
    for i in items:
        L.append(f"| {i.id} | {i.title} | {i.found} | **{i.final}** | {summary_line(i).replace('|', '/')} |")
    L += ["", "## Details", ""]
    for cat, name in CATEGORIES.items():
        L += [f"### {cat}. {name}", ""]
        for i in [x for x in items if x.id.startswith(cat)]:
            L += [f"**{i.id} {i.title}: {i.final}**" + (f" (as found: {i.found})" if i.found != i.final else ""), "",
                  f"Rule: {i.rule}.", ""]
            if i.na:
                L += [f"Not applicable: {i.na}", ""]
            for c in (i.checks if len(i.checks) <= 40 else [c for c in i.checks if not c["ok"]] + [{"check": f"... and {sum(c['ok'] for c in i.checks)} passing checks", "ok": True}]):
                L.append(f"- {'✓' if c['ok'] else '✗'} {c['check']}" + (f": `{fmt_detail(c)}`" if fmt_detail(c) != "{}" else ""))
            if i.found_checks is not None:
                bad = [c for c in i.found_checks if not c["ok"]]
                L += ["", "As found:"] + [f"- ✗ {c['check']}: `{fmt_detail(c)}`" for c in bad] if bad else []
            for note in i.notes:
                if not note.startswith("Traceback"):
                    L.append(f"- Note: {note}")
            if i.error:
                L.append(f"- Error: `{i.error}`")
            L.append("")
    k1 = CTX.get("k1_mismatches", {})
    if k1.get("as_found"):
        L += ["## Corrections made by P30", ""]
        for m in k1["as_found"]:
            L.append(f"- `{m['doc']}`: {m['model']} {m['metric']} {m['kind']} shown as {m['shown']}, stored {m['stored']:.5f} "
                     f"(|difference| {m['abs_diff']:.5f} > half a unit of the last digit).")
        L.append("")
    L += ["## Files", "", "- `checklist.json`, `checklist.csv`: every item with both statuses and every check",
          "- `runs.csv`: every run (canonical or not) with status, tree state and commit",
          "- `preregistration.csv`: every canonical run of a governed prompt against its pre-registration",
          "- `thresholds.csv`: the threshold inventory", "- `checksums.csv`: every recorded checksum and its current state",
          f"- figures: {', '.join(res['figures'])}", ""]
    path.write_text("\n".join(L), encoding="utf-8", newline="\n")


def figures(items: list[Item], fig_dir: Path) -> list[str]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": AXIS, "axes.labelcolor": INK_2, "xtick.color": INK_2,
                         "ytick.color": INK_2, "figure.facecolor": SURFACE, "axes.facecolor": SURFACE})
    out = []
    # 1. checklist overview: one row per category, one cell per item, final status as colour and text
    cats = list(CATEGORIES)
    width = max(sum(i.id.startswith(c) for i in items) for c in cats)
    fig, ax = plt.subplots(figsize=(1.05 * width + 3.4, 0.5 * len(cats) + 1.3))
    short = {PASS: "PASS", FAIL: "FAIL", NA: "N/A"}
    for r, c in enumerate(cats):
        row = [i for i in items if i.id.startswith(c)]
        for k, i in enumerate(row):
            ax.add_patch(plt.Rectangle((k + 0.04, r + 0.06), 0.92, 0.88, color=STATUS_COLOR[i.final], lw=0))
            txt = INK if i.final == NA else "#ffffff"
            changed = i.found != i.final
            ax.text(k + 0.5, r + (0.40 if changed else 0.5), f"{i.id}\n{short[i.final]}", ha="center", va="center", fontsize=7.5,
                    color=txt, fontweight="bold")
            if changed:
                ax.text(k + 0.5, r + 0.82, f"as found: {short[i.found]}", ha="center", va="center", fontsize=6, color=txt)
    ax.set_xlim(0, width)
    ax.set_ylim(len(cats), 0)
    ax.set_yticks([r + 0.5 for r in range(len(cats))], [f"{c}  {CATEGORIES[c]}" for c in cats])
    ax.set_xticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    n = {s: sum(i.final == s for i in items) for s in (PASS, FAIL, NA)}
    fig.suptitle(f"Final reproducibility checklist ({len(items)} items): {n[PASS]} PASS, {n[FAIL]} FAIL, {n[NA]} not applicable",
                 x=0.01, ha="left", color=INK, fontsize=10)
    fig.text(0.01, 0.01, "Colour and label = final status. 'as found' = the status before a P30 correction. "
             "Evidence: results/p30_reproducibility_audit/report.md", ha="left", va="bottom", fontsize=7, color=INK_2)
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    p = fig_dir / "checklist_overview.png"
    fig.savefig(p, dpi=200)
    plt.close(fig)
    out.append(p.relative_to(PROJECT_ROOT).as_posix())
    # 2. pre-registration timeline: canonical run start minus pre-registration commit, per governed prompt
    rows = pd.DataFrame(INVENTORY["preregistration"])
    if len(rows):
        keys = rows[["prompt", "preregistration", "governing_prompt"]].drop_duplicates().sort_values(["prompt", "preregistration"])
        keys = list(keys.itertuples(index=False))
        fig, ax = plt.subplots(figsize=(8.0, 0.26 * len(keys) + 1.5))
        for y, k in enumerate(keys):
            d = rows[(rows["prompt"] == k.prompt) & (rows["preregistration"] == k.preregistration)]
            for _, r in d.iterrows():
                h = r["hours_after_preregistration"]
                x = np.sign(h) * np.log10(1 + abs(h) * 60)  # signed log of minutes
                if r["declared_definition_input"]:
                    ax.scatter(x, y, s=46, facecolors=SURFACE, edgecolors=INK_2, linewidths=1.4, zorder=3)
                else:
                    ax.scatter(x, y, s=46, color="#2a78d6" if r["ok"] else STATUS_COLOR[FAIL], edgecolors=SURFACE, linewidths=1.5, zorder=3)
        ax.axvline(0, color=INK, lw=1)
        ticks = [-60, -10, -1, 0, 1, 10, 60, 600, 6000, 60000]
        ax.set_xticks([np.sign(t) * np.log10(1 + abs(t)) for t in ticks], ["−1 h", "−10 min", "−1 min", "0", "1 min", "10 min", "1 h", "10 h",
                                                                           "100 h", "1000 h"])
        ax.set_yticks(range(len(keys)), [f"{k.prompt} ← {k.preregistration}" + ("" if k.governing_prompt == k.prompt else f" ({k.governing_prompt})")
                                         for k in keys], fontsize=7.5)
        ax.invert_yaxis()
        ax.grid(axis="x", color=GRID, lw=0.6)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.set_xlabel("Canonical run start minus the governing pre-registration commit (signed log scale)")
        ax.scatter([], [], s=46, color="#2a78d6", label="canonical result run")
        ax.scatter([], [], s=46, facecolors=SURFACE, edgecolors=INK_2, linewidths=1.4, label="declared input to the definition (train/valid or release only)")
        ax.legend(loc="lower right", frameon=False, fontsize=7.5)
        ax.set_title("Every governed result run started after its pre-registration", loc="left", color=INK, fontsize=10)
        fig.tight_layout()
        p = fig_dir / "preregistration_timeline.png"
        fig.savefig(p, dpi=200)
        plt.close(fig)
        out.append(p.relative_to(PROJECT_ROOT).as_posix())
    return out


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(argparse.ArgumentParser(description=f"{PROMPT}: {TITLE}"))
    parser.add_argument("--only", nargs="*", help="run only these item ids (development; never for the canonical run)")
    args = parser.parse_args(argv)
    config = config_from_args(args)
    registry = {f.item_id: f for f in globals().values() if callable(f) and hasattr(f, "item_id")}
    assert set(registry) == set(ORDER), sorted(set(registry) ^ set(ORDER))
    with Run(PROMPT, SLUG, "audit", config) as run:
        log = run.logger
        CTX["self_run"] = run.run_id
        SCRATCH.mkdir(parents=True, exist_ok=True)
        for item_id in ORDER:
            if args.only and item_id not in args.only:
                continue
            t0 = dt.datetime.now()
            it = registry[item_id]()
            log.info("%s %-60s %s (as found %s) %5.1fs%s", it.id, it.title[:60], it.final, it.found,
                     (dt.datetime.now() - t0).total_seconds(), f"  ERROR {it.error}" if it.error else "")
        items = [ITEMS[i] for i in sorted(ITEMS, key=lambda x: (x[0], int(x[1:])))]
        out_dir = output_dir("results", PROMPT, SLUG)
        fig_dir = output_dir("figures", PROMPT, SLUG)
        figs = figures(items, fig_dir)
        res = {"prompt": PROMPT, "title": TITLE, "run_id": run.run_id, "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
               "git_commit": run.meta["environment"]["git"]["commit"], "checklist_spec": "analysis/AUDIT_CHECKLIST.md",
               "checklist_commit": CHECKLIST_COMMIT, "as_found_commit": BASE_COMMIT, "partial": bool(args.only),
               "tolerances": {"predictions": TOL_PRED, "statistics": TOL_STAT, "float32_relative": TOL_F32_REL, "candidate_distance": TOL_DIST},
               "summary": {"final": {s: sum(i.final == s for i in items) for s in (PASS, FAIL, NA)},
                           "as_found": {s: sum(i.found == s for i in items) for s in (PASS, FAIL, NA)},
                           "items": len(items), "checks": sum(len(i.checks) for i in items)},
               "stopping_rule_items_failed": [i.id for i in items if i.id[0] in STOPPING_RULE and i.final == FAIL],
               "corrections": CTX.get("k1_mismatches", {}).get("as_found", []),
               "figures": figs, "items": [i.record() for i in items]}
        write_json(out_dir / "checklist.json", res)
        pd.DataFrame(checklist_table(items)).to_csv(out_dir / "checklist.csv", index=False, lineterminator="\n")
        for name, rows in INVENTORY.items():
            pd.DataFrame(rows).to_csv(out_dir / f"{name}.csv", index=False, lineterminator="\n")
        write_report(out_dir / "report.md", res, items)
        assert (out_dir / "checklist.json").exists() and (out_dir / "report.md").exists()
        log.info("final: %s | as found: %s | stopping-rule items failed: %s", res["summary"]["final"], res["summary"]["as_found"],
                 res["stopping_rule_items_failed"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
