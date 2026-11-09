# Final reproducibility audit (P30): pre-registered checklist

Written on 2026-11-09 at the start of P30. It is committed and pushed **in its own commit before the audit script
exists and before any audit result is produced**. The git timestamp is the evidence. P30 has no decision gate. An
audit records and verifies. It never retrains a frozen model, never tunes anything, never changes a stored result and
never changes a gate outcome (SR2, SR3, supervisor decisions 1–8).

## 0. What was already known

While designing the checklist, the following was looked at:
- **P27's flag:** Table 2 shows text Acc-2 as 0.754 ± 0.007, while the stored std is 0.00649 (P27 log). A text search
  found the same row in the P08 log and the Phase 0–1 checkpoint. P27's own table already shows 0.006.
- **Run metadata:** 79 runs under `logs/`, all on fingerprint `a4709e9c5b97ab43` and all with seed 0. 71 completed,
  5 failed and 3 never finished. Five canonical P28 runs were started on an uncommitted tree, and one of them (the
  MOSEI data audit) had uncommitted code.
- **Recorded checksums:** a survey of the `path` + `sha256` pairs in `results/**/*.json` found no mismatch.
- **Timing:** pre-registration commit times were compared with run start times. Runs before a pre-registration exist
  only for P14 (`spec_evidence`), P16 (`reuse_cutoff`) and P28 (the data audit).
- **Code history:** the files that define the interventions were never modified after their first commit.
- **Known properties:** the official CH-SIMS split is at clip level, so 58 of 60 videos occur in all three splits
  (P01). Missing-modality imputation never fires on either dataset.
- **The test suite** passes (163 tests).

None of this changes a rule below, and every check is run again by the audit script.

## 1. Outcome rule and correction policy

- Every item gets exactly one status: **PASS**, **FAIL** or **NOT APPLICABLE** (N/A, with the reason).
  - **PASS:** every check of the item meets its rule.
  - **FAIL:** at least one check misses its rule.
  - **N/A:** the item cannot apply to this study, for a reason stated here before the run.
- **Two columns.** The checklist shows the status **as found** (the state of `main` when P30 started, commit
  `34ca8f8`) and the **final** status (after P30's corrections).
- **The only correction P30 makes** is to a document where a number differs from the stored result through a pure
  transcription or rounding error. The document is corrected to the stored value, with a dated note saying what
  changed and why. The item keeps FAIL as found and becomes PASS in the final column only if no other check fails.
- **Everything else is reported, not fixed:** a missing log, a run on an unclean tree, a threshold without
  documentation, or a reproduction that does not match. Such an item stays FAIL in both columns. P30 reports it in
  its log and the Phase 8 checkpoint, for the team to decide. A FAIL here is not a gate outcome, and it changes no
  result.
- **Tolerances.** These are fixed now:
  - **Predictions** recomputed on CPU: max |difference| ≤ 1e-5 (P09 found 9.1e-7 between CPU and CUDA).
  - **Recomputed statistics** (means, standard deviations, bandwidths, CIs, probe coefficients): max |difference|
    ≤ 1e-9. For float32 sources the limit is ≤ 1e-6 relative to the value.
  - **Candidate replays:** identical ids, stages and flags, and distances within 1e-6 (stored rounded to 6 decimals).
  - **Document numbers:** |shown − stored| ≤ half a unit of the last digit shown, plus 1e-12.

## 2. The checklist

The items follow the prompt's nine categories, then the issue's notes, then two groups for transcription and
integrity. "Canonical run" means a run whose `run_id` or `run_dir` is named in a file under `results/`.

### A. Data leakage

| ID | Check | PASS rule |
|---|---|---|
| A1 | The official CH-SIMS splits are used unchanged. | For all 2,281 ids, the manifest split equals the `mode` column of the released `label.csv`. Sizes are 1,368 / 456 / 457. |
| A2 | The splits are disjoint at sample level, and the known duplicate is handled. | No id is in two splits. The train copy `video_0049$_$0008` of test clip `video_0049$_$0007` is excluded from training and from the candidate pool. Video overlap across splits is reported descriptively, because the official split is at clip level (P01). |
| A3 | The test set is unmodified and complete. | No exclusion touches a test row. Every test-level prediction file (P09 reference, P10, P11, P12, P19, P23, P24) covers exactly the 457 test ids. |
| A4 | CH-SIMS statistics come from training rows only. | Recomputed from the 1,367 usable training rows, all of these equal the stored values: the normalization μ and σ, P11's training means, P12's noise σ (the normalization std), and P13's bandwidths. |
| A5 | CMU-MOSEI statistics come from training rows only. | Recomputed from the 16,326 MOSEI training rows, the normalization μ and σ and the bandwidths equal `features/mosei/`. |
| A6 | Probes are fitted on training rows, with alpha chosen on validation. | Refitted now, P14's selection probes, P18's leakage probes and P28's MOSEI selection probes give the stored alpha and coefficients. |

### B. Test-set tuning

| ID | Check | PASS rule |
|---|---|---|
| B1 | Every trained model family was selected on validation only. | For P05, P06, P07, P08, P21, P22 and P28 (concatenation, gating, attention), the selected configuration is the arg-min of mean validation MAE in `grid_validation.csv` (ties go to grid order). No grid file has a test column. |
| B2 | Pre-registration comes before the results it governs. | For every `PNN: pre-register …` commit (and the `config.yaml` baseline protocol for P05–P08), every canonical run of the governed prompt started after the commit and ran on a commit that descends from it. P16–P18 are governed by P14's G1–G3, and P25 by P24's G5. Runs before a pre-registration are allowed only as declared inputs to the definition, computed on train or validation data or on the release itself: P14 `spec_evidence`, P16 `reuse_cutoff` and the P28 data audit. |
| B3 | SR3: the intervention definitions are unchanged after any result. | No commit after their first commit touches `interventions/counterfactual.py`, `interventions/conventional.py`, `interventions/CANDIDATE_SPEC.md`, `interventions/CONVENTIONAL_SPEC.md`, `corruption/occlusion.py` or `corruption/CORRUPTION_SPEC.md`. Every later commit to another pre-registered spec is named, by hash, in its owning prompt's log. |
| B4 | The frozen models were never retrained. | All SHA-256 values in `frozen_baseline.json` match. `FrozenBaseline.load()` passes for seeds 0–4. Each frozen checkpoint was committed once and never modified. The P21, P22 and P28 checkpoints match their records and were also committed once. |
| B5 | MOSEI used the frozen CH-SIMS method and thresholds. | P28's candidates use δ = ε = 0.4 and the unchanged `CandidateSelector` (B3). The P28 pre-registration precedes every MOSEI feature, model and statistic (B2). |

### C. Candidate leakage

| ID | Check | PASS rule |
|---|---|---|
| C1 | Every candidate is a training row. | Every proposed and random candidate (CH-SIMS: all rows of `candidates.csv`; MOSEI: all rows of P28's) is a usable training row of its dataset. It is never the original, never a validation or test row, never an excluded row, and never byte-identical to the original in the target modality. |
| C2 | CH-SIMS replay with the test labels scrambled. | The committed P14 code reproduces `candidates.csv` and `selection_probes.json`. Replacing every test row's M, T, A and V label with random values leaves the output identical. |
| C3 | MOSEI replay with the test labels scrambled. | The same check for P28: the committed code reproduces P28's `candidates.csv`, and scrambled test-row labels leave it identical. |
| C4 | The reuse cut-off τ uses only training and validation originals. | τ recomputed from the training and validation rows of `candidates.csv` (P16's rule, 90th percentile) equals `reuse_cutoff.json`, and the recorded candidates hash matches. |

### D. Inconsistent preprocessing

| ID | Check | PASS rule |
|---|---|---|
| D1 | Every consumer used the same frozen preprocessing. | Every recorded SHA-256 of `normalization_train.json`, `manifest.csv`, `exclusions.csv` and the feature arrays, in any results file, equals the current file and the frozen record. |
| D2 | The frozen predictions reproduce. | For 5 seeds on validation and test, the predictions agree with `frozen_reference_predictions.csv` within 1e-5. |
| D3 | The intervention predictions reproduce from committed code, through the raw-space path. | Zero (P10), mean (P11), noise at 3 severities with the regenerated RNG (P12), and the proposed and random replacements (P19) are rebuilt for 5 seeds × 3 modalities on test, through `predict_raw`. All agree with the stored predictions within 1e-5. |
| D4 | MOSEI uses the same pipeline. | The pooling rule is identical in both feature specs. MOSEI z = (raw − μ) / σ with its training statistics. The array SHA-256 values equal `features/mosei/feature_spec.json`. |

### E. Random seeds

| ID | Check | PASS rule |
|---|---|---|
| E1 | Every run records its seed. | Every `meta.json` records its seed and `deterministic: true`. Multi-seed results use exactly the configured seeds 0–4. |
| E2 | Seeded randomness reproduces. | P19's 21 primary CMC estimates and their 95% CIs are recomputed from the stored predictions, with `derive_seed(0, "bootstrap", "P19")`, within 1e-9. The noise and random-replacement RNGs are covered by D3, C2 and C3. P00's determinism smoke test is recorded PASS. |
| E3 | The test suite passes. | `pytest` passes in full. |
| E4 | Retraining reproducibility. | **N/A:** the protocol forbids retraining the frozen baseline after P09, so it is not re-run. Determinism was shown before freezing: P00 trained twice on CPU and got bit-identical weights. |

### F. Missing experiment logs

| ID | Check | PASS rule |
|---|---|---|
| F1 | Every prompt has a complete experiment log. | `paper/experiment_log/P00.md` … `P30.md` all exist. Each has the header lines and the eight `CLAUDE.md` sections, and from P15 on also `## In plain words`. |
| F2 | Every prompt ran on the one machine. | Every log header and every `meta.json` records fingerprint `a4709e9c5b97ab43`, which equals `ENVIRONMENT.md` and this machine now. |
| F3 | Every results folder is complete. | Each of `results/p00_*` … `results/p30_*` has a machine-readable file (JSON or CSV) and a `report.md`. |
| F4 | Every canonical run is accounted for. | Every canonical run exists, completed on this machine, from a clean tree, or from a tree whose only changes were output files of an earlier clean run, committed later byte-identical. Every failed or unfinished run is named in its prompt's log (by run id or start time) or is not referenced by any result. |
| F5 | Every prompt issue is closed through a merged PR. | Issues P00–P29 are closed, each by a merged PR whose body says `Closes #issue`. |

### G. Undocumented thresholds

| ID | Check | PASS rule |
|---|---|---|
| G1 | Gate outcomes are consistent everywhere. | Each gate (SR1, G1–G6) has its criterion in `GATE_CRITERIA.md` (timing: B2). Its recorded outcome agrees across the owner's result file, P26, P27, the RQ summaries and the `CLAUDE.md` decisions. |
| G2 | Every threshold is documented and matches the code. | Each entry of the threshold inventory (in the audit script, listed in the report) is stated in its spec, together with the split it was chosen on, and equals the value the code or configuration uses. Only P29's decile thresholds use the test pool, and they select illustrations only. |
| G3 | Every log documents its decisions. | Every experiment log has a non-empty `## Decisions and thresholds` section. |

### H. Inconsistent feature extraction

| ID | Check | PASS rule |
|---|---|---|
| H1 | The source releases are the published files. | `unaligned_39.pkl` (CH-SIMS) and `unaligned_50.pkl` (MOSEI) match their published MMSA SHA-256. Both `label.csv` files and `Raw.zip` files match the hashes P01 and P28 recorded. |
| H2 | The CH-SIMS features rebuild exactly. | Re-pooling the release with the committed P03 code reproduces all 6 arrays bit for bit, plus the manifest and the normalization. The dropped visual dimensions are [288, 289, 290]. |
| H3 | Array hashes and dimensions are consistent. | All 12 feature arrays match their feature specs. The model input dimensions (1,507 and 877) equal the sums of the modality dimensions. |
| H4 | The re-encoding checks were recorded as passing. | P02 I3 (BERT cosine 1.0000), P24 C1–C3, and P28's text-encoder and C1/C2 checks are recorded as passing in their result files. |
| H5 | The MOSEI data audit reproduces from committed code. | Its canonical run started on an uncommitted tree, so the committed `experiments/p28_mosei_audit.py` is re-run into a scratch folder. Its `audit.json` equals the stored one, apart from the run fields. |
| H6 | Missing-modality imputation is consistent. | **N/A:** the imputation (FEATURE_SPEC §4) never fires. Every `missing_*` flag is 0 in both manifests, and the audit confirms this. |

### I. Accidental reuse of RAMWN / TG-RAMWN artifacts

| ID | Check | PASS rule |
|---|---|---|
| I1 | Nothing refers to the excluded projects. | No tracked code, configuration or result file mentions RAMWN, TG-RAMWN, `major-project-phase-2` or "Modality Reweighting". Mentions in documentation are prohibitions only, and each is listed. |
| I2 | Every import comes from an allowed source. | Every import in the project's Python code resolves to the standard library, a `requirements.txt` package or this project's own packages. There is no `sys.path` change and no absolute path outside the repository. |
| I3 | Every model file belongs to this study. | Every tracked `.pt` file is recorded (path and SHA-256) by a results file of this study, written by a logged run on this machine. |
| I4 | SR6: the method adds no extra mechanism. | The method code (`interventions/`, `analysis/cmc.py`, `models/frozen.py`, `models/mlp.py`) has no reliability, uncertainty, trust, GNN or hypergraph identifiers, and no graph-learning package is required. |
| I5 | Only this study's repository is used. | The repository has one remote (this study's) and no submodules. |

### J. Repository ground rules (issue notes)

| ID | Check | PASS rule |
|---|---|---|
| J1 | No AI attribution anywhere. | `bash scripts/check_attribution.sh --all` prints OK. No PR title or body matches `scripts/attribution_patterns.txt`. |
| J2 | No data, large files or secrets in git. | Nothing under `data/raw` or `data/processed`, no `.npy`, `.npz` or `.pkl`, and no blob over 50 MB is anywhere in git history. No tracked file contains a token-like secret. |
| J3 | Every pre-registration commit stays visible. | Every pre-registration commit is reachable from `main` (merge commits, no squash). |

### K. Transcription and integrity

| ID | Check | PASS rule |
|---|---|---|
| K1 | The baseline-performance table matches the stored results. | Every copy (Table 2, the P08 log, the Phase 0–1 checkpoint, the P27 log and reports) matches P05–P08 `results.json` to the precision shown. |
| K2 | FROZEN.md matches. | `FROZEN.md`'s reference performance equals `freeze.json`. |
| K3 | No result file changed after it was recorded or consumed. | Every recorded (path, SHA-256) pair in `results/**/*.json`, and every input-checksum record of P16–P29, matches the current file. |
| K4 | P15's ratings are untouched (decision 1). | No file under `results/p15_manual_inspection/` changed after the closure decision on 2026-10-27. |

## 3. What P30 writes

- `results/p30_reproducibility_audit/`:
  - `checklist.json` and `checklist.csv`: every item, with both statuses and its evidence
  - `report.md`: the final checklist and the details
  - inventories: `runs.csv`, `preregistration.csv`, `thresholds.csv`, `checksums.csv`
- `figures/p30_reproducibility_audit/`: the checklist overview and the pre-registration timeline.
- The audit is one logged run (`experiments/p30_reproducibility_audit.py`). Replays write only to the scratch folder
  `data/processed/p30_reproducibility_audit/` (git-ignored) and never to another prompt's results or logs.
