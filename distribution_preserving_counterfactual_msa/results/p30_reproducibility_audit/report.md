# P30 — Reproducibility audit

Run `audit_20261109T201311Z_seed0` · commit `075d13a` · checklist pre-registered in `analysis/AUDIT_CHECKLIST.md` (commit `9bb6dbc`) · as found = `main` at `34ca8f8`.

**Final: 44 PASS, 3 FAIL, 2 NOT APPLICABLE** of 49 items (as found: 43 PASS, 4 FAIL, 2 N/A). 551 individual checks.

Items that test a stopping rule: A (SR1, SR2), B (SR2, SR3), C (SR2), I (SR6). Every FAIL is assessed for a stopping-rule violation in the P30 experiment log.

## Final reproducibility checklist

| ID | Item | As found | Final | Evidence |
|---|---|---|---|---|
| A1 | Official CH-SIMS splits used unchanged | PASS | **PASS** | all 3 checks pass |
| A2 | Splits disjoint at sample level; the known duplicate is handled | PASS | **PASS** | all 4 checks pass |
| A3 | Test set unmodified and complete | PASS | **PASS** | all 9 checks pass |
| A4 | CH-SIMS statistics from training rows only | PASS | **PASS** | all 20 checks pass |
| A5 | CMU-MOSEI statistics from training rows only | PASS | **PASS** | all 11 checks pass |
| A6 | Probes fitted on training rows, alpha chosen on validation | PASS | **PASS** | all 15 checks pass |
| B1 | Every trained model family selected on validation only | PASS | **PASS** | all 9 checks pass |
| B2 | Pre-registration precedes the results it governs | PASS | **PASS** | all 28 checks pass |
| B3 | SR3: intervention definitions unchanged after any result | PASS | **PASS** | all 8 checks pass |
| B4 | Frozen models never retrained | PASS | **PASS** | all 32 checks pass |
| B5 | MOSEI used the frozen CH-SIMS method and thresholds | PASS | **PASS** | all 5 checks pass |
| C1 | Every candidate is a usable training row | PASS | **PASS** | all 4 checks pass |
| C2 | CH-SIMS candidate replay with the test labels scrambled | PASS | **PASS** | all 4 checks pass |
| C3 | MOSEI candidate replay with the test labels scrambled | PASS | **PASS** | all 2 checks pass |
| C4 | Reuse cut-off tau uses training and validation originals only | PASS | **PASS** | all 2 checks pass |
| D1 | Every consumer used the same frozen preprocessing | PASS | **PASS** | all 10 checks pass |
| D2 | Frozen predictions reproduce | PASS | **PASS** | all 1 checks pass |
| D3 | Intervention predictions reproduce from committed code (raw-space path) | PASS | **PASS** | all 13 checks pass |
| D4 | MOSEI uses the same pipeline | PASS | **PASS** | all 6 checks pass |
| E1 | Every run records its seed | PASS | **PASS** | all 3 checks pass |
| E2 | Seeded randomness reproduces | PASS | **PASS** | all 2 checks pass |
| E3 | The test suite passes | PASS | **PASS** | all 1 checks pass |
| E4 | Retraining reproducibility of the frozen models | NOT APPLICABLE | **NOT APPLICABLE** | The protocol forbids retraining the frozen baseline after P09, so it is not re-run. Determinism was shown before freezing: P00 trained twice on CPU (and on CUDA) with bit-identical weights. |
| F1 | Every prompt has a complete experiment log | PASS | **PASS** | all 31 checks pass |
| F2 | Every prompt ran on the one machine | PASS | **PASS** | all 4 checks pass |
| F3 | Every results folder is complete | PASS | **PASS** | all 31 checks pass |
| F4 | Every canonical run is accounted for | FAIL | **FAIL** | 1 of 57 checks failed: canonical audit_20261104T142343Z_seed0 |
| F5 | Every prompt issue closed through a merged PR | PASS | **PASS** | all 30 checks pass |
| G1 | Gate outcomes consistent everywhere | PASS | **PASS** | all 15 checks pass |
| G2 | Every threshold documented and equal to the code | PASS | **PASS** | all 25 checks pass |
| G3 | Every log documents its decisions | PASS | **PASS** | all 31 checks pass |
| H1 | Source releases are the published files | PASS | **PASS** | all 6 checks pass |
| H2 | CH-SIMS features rebuild exactly | PASS | **PASS** | all 9 checks pass |
| H3 | Array hashes and dimensions consistent | PASS | **PASS** | all 6 checks pass |
| H4 | Re-encoding checks recorded as passing | PASS | **PASS** | all 7 checks pass |
| H5 | MOSEI data audit reproduces from committed code | PASS | **PASS** | all 2 checks pass |
| H6 | Missing-modality imputation consistent | NOT APPLICABLE | **NOT APPLICABLE** | FEATURE_SPEC §4 imputation never fires: missing flags CH-SIMS {'text': 0, 'audio': 0, 'visual': 0}, CMU-MOSEI {'text': 0, 'audio': 0, 'visual': 0}; the H2 rebuild gives {'text': 0, 'audio': 0, 'visual': 0}. |
| I1 | Nothing refers to the excluded projects | PASS | **PASS** | all 2 checks pass |
| I2 | Every import from an allowed source | FAIL | **FAIL** | 1 of 4 checks failed: no sys.path manipulation |
| I3 | Every model file belongs to this study | PASS | **PASS** | all 45 checks pass |
| I4 | SR6: no extra mechanism in the method | PASS | **PASS** | all 7 checks pass |
| I5 | Only this study's repository is used | PASS | **PASS** | all 2 checks pass |
| J1 | No AI attribution anywhere | PASS | **PASS** | all 2 checks pass |
| J2 | No data, large files or secrets in git | PASS | **PASS** | all 4 checks pass |
| J3 | Every pre-registration commit stays visible | PASS | **PASS** | all 26 checks pass |
| K1 | Baseline-performance table matches the stored results | FAIL | **PASS** | all 6 checks pass after P30's correction; as found 3 failed: paper/tables/table_02_baseline_performance.md: 70 cells; paper/experiment_log/P08.md: 32 cells; paper/checkpoints/phase-0-1.md: 32 cells |
| K2 | FROZEN.md matches | PASS | **PASS** | all 3 checks pass |
| K3 | No result file changed after it was recorded or consumed | PASS | **PASS** | all 2 checks pass |
| K4 | P15's ratings untouched (decision 1) | FAIL | **FAIL** | 1 of 2 checks failed: no existing P15 result file modified or deleted (3 modified by 688c10a). Note: evaluator_results.csv: 300 rows; every column except 'inspector' identical to the pre-closure version: True; 'inspector' changed from a personal name (not repeated here) to ['Mandarin-fluent evaluator']. |

## Details

### A. Data leakage

**A1 Official CH-SIMS splits used unchanged: PASS**

Rule: manifest split equals label.csv mode for all 2,281 ids; sizes 1,368 / 456 / 457.

- ✓ every id in both the manifest and label.csv: `{"ids": 2281}`
- ✓ manifest split equals the released mode: `{"mismatches": 0}`
- ✓ split sizes 1,368 / 456 / 457: `{"sizes": {"train": 1368, "test": 457, "valid": 456}}`

**A2 Splits disjoint at sample level; the known duplicate is handled: PASS**

Rule: no id in two splits; the train copy video_0049$_$0008 is out of training and the candidate pool.

- ✓ ids unique (each id in exactly one split): `{"rows": 2281}`
- ✓ duplicate train copy listed with scope train_and_candidate_pool
- ✓ duplicate train copy not a usable training row
- ✓ duplicate train copy never a candidate
- Note: Descriptive: source videos by the splits they occur in (official clip-level split, P01): {'test+train+valid': 58, 'test+train': 1, 'train+valid': 1}.

**A3 Test set unmodified and complete: PASS**

Rule: no exclusion touches a test row; every test-level prediction file covers exactly the 457 test ids.

- ✓ no exclusion is a test row: `{"exclusions": [{"id": "video_0027$_$0010", "split": "valid"}, {"id": "video_0049$_$0008", "split": "train"}]}`
- ✓ 457 usable test rows
- ✓ P09 reference: every group covers exactly the 457 test ids: `{"groups": 5}`
- ✓ P10: every group covers exactly the 457 test ids: `{"groups": 20}`
- ✓ P11: every group covers exactly the 457 test ids: `{"groups": 20}`
- ✓ P12: every group covers exactly the 457 test ids: `{"groups": 50}`
- ✓ P19: every group covers exactly the 457 test ids: `{"groups": 110}`
- ✓ P23: every group covers exactly the 457 test ids: `{"groups": 220}`
- ✓ P24: every group covers exactly the 457 test ids: `{"groups": 50}`

**A4 CH-SIMS statistics from training rows only: PASS**

Rule: normalization, P11 means, P12 noise sigma and P13 bandwidths recomputed from the 1,367 training rows equal the stored values.

- ✓ 1,367 usable training rows
- ✓ text: normalization mean from training rows (float32 source, relative): `{"max_rel": 2.5349257575047243e-09}`
- ✓ text: normalization std from training rows (float32 source, relative): `{"max_rel": 4.093618616435142e-09}`
- ✓ text: normalization n_train = 1,367
- ✓ text: P11 training means recomputed (P11's procedure: float64 mean of the stored training rows): `{"max_abs": 0.0}`
- ✓ text: P11 training means equal the normalization means (float32 source, relative): `{"max_rel": 2.5349257575047243e-09}`
- ✓ text: P13 bandwidth (median training distance, P13's procedure): `{"recomputed": 38.6790244453404, "stored": 38.6790244453404}`
- ✓ audio: normalization mean from training rows (float32 source, relative): `{"max_rel": 1.5023688640382357e-09}`
- ✓ audio: normalization std from training rows (float32 source, relative): `{"max_rel": 2.1997835928972416e-09}`
- ✓ audio: normalization n_train = 1,367
- ✓ audio: P11 training means recomputed (P11's procedure: float64 mean of the stored training rows): `{"max_abs": 0.0}`
- ✓ audio: P11 training means equal the normalization means (float32 source, relative): `{"max_rel": 1.5023688640382357e-09}`
- ✓ audio: P13 bandwidth (median training distance, P13's procedure): `{"recomputed": 7.692686687645675, "stored": 7.692686687645675}`
- ✓ visual: normalization mean from training rows (float32 source, relative): `{"max_rel": 9.187306550294796e-09}`
- ✓ visual: normalization std from training rows (float32 source, relative): `{"max_rel": 1.7862697124168348e-08}`
- ✓ visual: normalization n_train = 1,367
- ✓ visual: P11 training means recomputed (P11's procedure: float64 mean of the stored training rows): `{"max_abs": 0.0}`
- ✓ visual: P11 training means equal the normalization means (float32 source, relative): `{"max_rel": 9.187306550294796e-09}`
- ✓ visual: P13 bandwidth (median training distance, P13's procedure): `{"recomputed": 26.710151141079855, "stored": 26.710151141079855}`
- ✓ P12 noise sigma is the training std of normalization_train.json: `{"scale_rule": "s x training std per dimension (features/normalization_train.json)"}`

**A5 CMU-MOSEI statistics from training rows only: PASS**

Rule: normalization and bandwidths recomputed from the 16,326 MOSEI training rows equal features/mosei/.

- ✓ 16,326 usable training rows
- ✓ bandwidth computed on 16,326 training rows
- ✓ text: normalization mean (relative): `{"max_rel": 8.904352113903355e-10}`
- ✓ text: normalization std (relative): `{"max_rel": 1.32012659916278e-09}`
- ✓ text: bandwidth (median training distance, P28's procedure): `{"recomputed": 38.85787057004798, "stored": 38.85787057004798}`
- ✓ audio: normalization mean (relative): `{"max_rel": 1.8842167912318158e-09}`
- ✓ audio: normalization std (relative): `{"max_rel": 9.235456981274771e-09}`
- ✓ audio: bandwidth (median training distance, P28's procedure): `{"recomputed": 10.610262550442899, "stored": 10.610262550442899}`
- ✓ visual: normalization mean (relative): `{"max_rel": 5.4193931741554e-10}`
- ✓ visual: normalization std (relative): `{"max_rel": 1.0473139439720433e-09}`
- ✓ visual: bandwidth (median training distance, P28's procedure): `{"recomputed": 7.605855040381266, "stored": 7.605855040381266}`

**A6 Probes fitted on training rows, alpha chosen on validation: PASS**

Rule: refitted P14 selection probes, P18 leakage probes and P28 MOSEI selection probes give the stored alpha and coefficients.

- ✓ P14 selection probe text: `{"alpha": 1000.0, "max_abs": 0.0}`
- ✓ P14 selection probe audio: `{"alpha": 1000.0, "max_abs": 0.0}`
- ✓ P14 selection probe visual: `{"alpha": 100.0, "max_abs": 0.0}`
- ✓ P18 leakage probe text->text: `{"alpha": 1000.0, "max_abs": 0.0}`
- ✓ P18 leakage probe text->audio: `{"alpha": 1000.0, "max_abs": 0.0}`
- ✓ P18 leakage probe text->visual: `{"alpha": 10000.0, "max_abs": 0.0}`
- ✓ P18 leakage probe audio->text: `{"alpha": 10000.0, "max_abs": 0.0}`
- ✓ P18 leakage probe audio->audio: `{"alpha": 1000.0, "max_abs": 0.0}`
- ✓ P18 leakage probe audio->visual: `{"alpha": 100.0, "max_abs": 0.0}`
- ✓ P18 leakage probe visual->text: `{"alpha": 1000.0, "max_abs": 0.0}`
- ✓ P18 leakage probe visual->audio: `{"alpha": 1000.0, "max_abs": 0.0}`
- ✓ P18 leakage probe visual->visual: `{"alpha": 100.0, "max_abs": 0.0}`
- ✓ P28 MOSEI selection probe text (refitted in the C3 replay): `{"alpha": 1000.0, "max_abs": 0.0}`
- ✓ P28 MOSEI selection probe audio (refitted in the C3 replay): `{"alpha": 0.1, "max_abs": 0.0}`
- ✓ P28 MOSEI selection probe visual (refitted in the C3 replay): `{"alpha": 10000.0, "max_abs": 0.0}`

### B. Test-set tuning

**B1 Every trained model family selected on validation only: PASS**

Rule: selected configuration = arg-min mean validation MAE (ties to grid order); no test column in any grid file.

- ✓ P05 text: selected = validation arg-min, no test column: `{"argmin": 3, "selected": 3, "configs": 12, "seeds": [0, 1, 2, 3, 4]}`
- ✓ P06 audio: selected = validation arg-min, no test column: `{"argmin": 2, "selected": 2, "configs": 12, "seeds": [0, 1, 2, 3, 4]}`
- ✓ P07 visual: selected = validation arg-min, no test column: `{"argmin": 2, "selected": 2, "configs": 12, "seeds": [0, 1, 2, 3, 4]}`
- ✓ P08 concatenation: selected = validation arg-min, no test column: `{"argmin": 2, "selected": 2, "configs": 12, "seeds": [0, 1, 2, 3, 4]}`
- ✓ P21 gating: selected = validation arg-min, no test column: `{"argmin": 7, "selected": 7, "configs": 12, "seeds": [0, 1, 2, 3, 4]}`
- ✓ P22 attention: selected = validation arg-min, no test column: `{"argmin": 11, "selected": 11, "configs": 12, "seeds": [0, 1, 2, 3, 4]}`
- ✓ P28 concatenation: selected = validation arg-min, no test column: `{"argmin": 7, "selected": 7, "configs": 12, "seeds": [0, 1, 2, 3, 4]}`
- ✓ P28 gating: selected = validation arg-min, no test column: `{"argmin": 3, "selected": 3, "configs": 12, "seeds": [0, 1, 2, 3, 4]}`
- ✓ P28 attention: selected = validation arg-min, no test column: `{"argmin": 3, "selected": 3, "configs": 12, "seeds": [0, 1, 2, 3, 4]}`

**B2 Pre-registration precedes the results it governs: PASS**

Rule: every canonical run of a governed prompt started after its first pre-registration, on a descendant commit; earlier runs only as declared definition inputs.

- ✓ P02: governed by daee976 (P02, 2026-10-01T16:14:30Z): `{"canonical_runs": 1}`
- ✓ P03: governed by ea69fcc (P03, 2026-10-05T15:52:57Z): `{"canonical_runs": 1}`
- ✓ P05: governed by d45e4fa (P05, 2026-10-05T16:09:46Z): `{"canonical_runs": 1}`
- ✓ P06: governed by d45e4fa (P06, 2026-10-05T16:09:46Z): `{"canonical_runs": 1}`
- ✓ P07: governed by d45e4fa (P07, 2026-10-05T16:09:46Z): `{"canonical_runs": 1}`
- ✓ P08: governed by d45e4fa (P08, 2026-10-05T16:09:46Z): `{"canonical_runs": 1}`
- ✓ P10: governed by 885f565 (P10, 2026-10-05T16:45:56Z): `{"canonical_runs": 1}`
- ✓ P13: governed by 56cb6e2 (P13, 2026-10-05T16:55:21Z): `{"canonical_runs": 1}`
- ✓ P14: governed by adb8490 (P14, 2026-10-05T17:08:58Z): `{"canonical_runs": 2, "declared_inputs": ["spec_evidence_20261005T170630Z_seed0"]}`
- ✓ P15: governed by cb03a86 (P15, 2026-10-05T17:15:04Z): `{"canonical_runs": 6}`
- ✓ P16: governed by adb8490 (P14, 2026-10-05T17:08:58Z): `{"canonical_runs": 2, "declared_inputs": ["reuse_cutoff_20261102T072325Z_seed0"]}`
- ✓ P16: governed by e8d3d44 (P16, 2026-11-02T07:24:07Z): `{"canonical_runs": 2, "declared_inputs": ["reuse_cutoff_20261102T072325Z_seed0"]}`
- ✓ P17: governed by adb8490 (P14, 2026-10-05T17:08:58Z): `{"canonical_runs": 1}`
- ✓ P17: governed by 0923796 (P17, 2026-11-03T16:36:12Z): `{"canonical_runs": 1}`
- ✓ P18: governed by adb8490 (P14, 2026-10-05T17:08:58Z): `{"canonical_runs": 1}`
- ✓ P18: governed by f775767 (P18, 2026-11-03T17:37:51Z): `{"canonical_runs": 1}`
- ✓ P19: governed by 2bfd823 (P19, 2026-11-03T18:06:11Z): `{"canonical_runs": 1}`
- ✓ P20: governed by 8cdc59b (P20, 2026-11-03T18:29:10Z): `{"canonical_runs": 1}`
- ✓ P21: governed by 0350686 (P21, 2026-11-03T18:49:57Z): `{"canonical_runs": 2}`
- ✓ P22: governed by 0450e65 (P22, 2026-11-03T19:09:51Z): `{"canonical_runs": 1}`
- ✓ P23: governed by 6cce348 (P23, 2026-11-04T06:10:35Z): `{"canonical_runs": 1}`
- ✓ P24: governed by a545c4d (P24, 2026-11-04T06:43:40Z): `{"canonical_runs": 1}`
- ✓ P25: governed by a545c4d (P24, 2026-11-04T06:43:40Z): `{"canonical_runs": 1}`
- ✓ P26: governed by b34e4b3 (P26, 2026-11-04T07:58:06Z): `{"canonical_runs": 1}`
- ✓ P27: governed by 7845147 (P27, 2026-11-04T08:19:14Z): `{"canonical_runs": 1}`
- ✓ P28: governed by 96679ee (P28, 2026-11-04T14:27:23Z): `{"canonical_runs": 11, "declared_inputs": ["audit_20261104T142343Z_seed0"]}`
- ✓ P29: governed by 7f24c6f (P29, 2026-11-09T15:50:20Z): `{"canonical_runs": 1}`
- ✓ P30: governed by 9bb6dbc (P30, 2026-11-09T16:22:33Z): `{"canonical_runs": 1}`
- Note: Amendment 0a433e4 (P15, 2026-10-07T17:36:08Z) governs only the runs made after it: ['evaluator_package_20261015T183252Z_seed0', 'evaluator_score_20261025T094901Z_seed0', 'evaluator_score_20261025T110839Z_seed0', 'posthoc_20261008T115116Z_seed0', 'scale_check_20261102T070239Z_seed0', 'score_20261008T114907Z_seed0']
- Note: Amendment 9d07bb8 (P15, 2026-10-15T18:27:04Z) governs only the runs made after it: ['evaluator_package_20261015T183252Z_seed0', 'evaluator_score_20261025T094901Z_seed0', 'evaluator_score_20261025T110839Z_seed0', 'scale_check_20261102T070239Z_seed0']

**B3 SR3: intervention definitions unchanged after any result: PASS**

Rule: the six intervention-defining files have exactly one commit; every later commit to another pre-registered spec is named in its owning prompt's log.

- ✓ interventions/counterfactual.py: one commit, never modified: `{"commits": ["f48280c P14: add candidate-selection core and train/validation evidence script (Refs #15)"]}`
- ✓ interventions/conventional.py: one commit, never modified: `{"commits": ["9034091 P10: add conventional interventions, shared runner and zero masking (Refs #11)"]}`
- ✓ interventions/CANDIDATE_SPEC.md: one commit, never modified: `{"commits": ["adb8490 P14: pre-register candidate-selection spec, shift-metric amendment and gate criteria G1-G3 (Refs #15)"]}`
- ✓ interventions/CONVENTIONAL_SPEC.md: one commit, never modified: `{"commits": ["885f565 P10: pre-register the conventional intervention definitions (zero, mean, noise) (Refs #11)"]}`
- ✓ corruption/occlusion.py: one commit, never modified: `{"commits": ["883b319 P24: temporal-occlusion corruption, sensitivity loader, experiment and tests (Refs #25)"]}`
- ✓ corruption/CORRUPTION_SPEC.md: one commit, never modified: `{"commits": ["a545c4d P24: pre-register the controlled corruption spec and the Gate G5 criterion (Refs #25)"]}`
- ✓ analysis/QUALITATIVE_SELECTION_SPEC.md: later commit fe6b71f named in P29.md: `{"subject": "P29: selection module, tests and experiment; spec note on the C1 label-grid comparison found in a trial run (Refs #30)"}`
- ✓ analysis/SHIFT_METRICS.md: later commit 08260bf named in P16.md: `{"subject": "P16: fix leave-one-out self-match detection in the k-NN shift to match the SHIFT_METRICS amendment (Refs #17)"}`

**B4 Frozen models never retrained: PASS**

Rule: frozen_baseline.json checksums match; FrozenBaseline.load() passes for seeds 0-4; each checkpoint committed once; P21, P22, P28 checkpoints match their records and were committed once.

- ✓ all 15 frozen_baseline.json SHA-256 values match
- ✓ FrozenBaseline.load() asserts pass for seeds 0-4
- ✓ frozen (P08) seed0: checksum matches, committed once: `{"path": "results/p08_multimodal_concat_baseline/checkpoints/seed0.pt", "commits": 1}`
- ✓ frozen (P08) seed1: checksum matches, committed once: `{"path": "results/p08_multimodal_concat_baseline/checkpoints/seed1.pt", "commits": 1}`
- ✓ frozen (P08) seed2: checksum matches, committed once: `{"path": "results/p08_multimodal_concat_baseline/checkpoints/seed2.pt", "commits": 1}`
- ✓ frozen (P08) seed3: checksum matches, committed once: `{"path": "results/p08_multimodal_concat_baseline/checkpoints/seed3.pt", "commits": 1}`
- ✓ frozen (P08) seed4: checksum matches, committed once: `{"path": "results/p08_multimodal_concat_baseline/checkpoints/seed4.pt", "commits": 1}`
- ✓ P21 gating seed0: checksum matches, committed once: `{"path": "results/p21_gating_model/checkpoints/seed0.pt", "commits": 1}`
- ✓ P21 gating seed1: checksum matches, committed once: `{"path": "results/p21_gating_model/checkpoints/seed1.pt", "commits": 1}`
- ✓ P21 gating seed2: checksum matches, committed once: `{"path": "results/p21_gating_model/checkpoints/seed2.pt", "commits": 1}`
- ✓ P21 gating seed3: checksum matches, committed once: `{"path": "results/p21_gating_model/checkpoints/seed3.pt", "commits": 1}`
- ✓ P21 gating seed4: checksum matches, committed once: `{"path": "results/p21_gating_model/checkpoints/seed4.pt", "commits": 1}`
- ✓ P22 attention seed0: checksum matches, committed once: `{"path": "results/p22_attention_model/checkpoints/seed0.pt", "commits": 1}`
- ✓ P22 attention seed1: checksum matches, committed once: `{"path": "results/p22_attention_model/checkpoints/seed1.pt", "commits": 1}`
- ✓ P22 attention seed2: checksum matches, committed once: `{"path": "results/p22_attention_model/checkpoints/seed2.pt", "commits": 1}`
- ✓ P22 attention seed3: checksum matches, committed once: `{"path": "results/p22_attention_model/checkpoints/seed3.pt", "commits": 1}`
- ✓ P22 attention seed4: checksum matches, committed once: `{"path": "results/p22_attention_model/checkpoints/seed4.pt", "commits": 1}`
- ✓ P28 concatenation seed0: checksum matches, committed once: `{"path": "results/p28_external_mosei/models/concat/seed0.pt", "commits": 1}`
- ✓ P28 concatenation seed1: checksum matches, committed once: `{"path": "results/p28_external_mosei/models/concat/seed1.pt", "commits": 1}`
- ✓ P28 concatenation seed2: checksum matches, committed once: `{"path": "results/p28_external_mosei/models/concat/seed2.pt", "commits": 1}`
- ✓ P28 concatenation seed3: checksum matches, committed once: `{"path": "results/p28_external_mosei/models/concat/seed3.pt", "commits": 1}`
- ✓ P28 concatenation seed4: checksum matches, committed once: `{"path": "results/p28_external_mosei/models/concat/seed4.pt", "commits": 1}`
- ✓ P28 gating seed0: checksum matches, committed once: `{"path": "results/p28_external_mosei/models/gating/seed0.pt", "commits": 1}`
- ✓ P28 gating seed1: checksum matches, committed once: `{"path": "results/p28_external_mosei/models/gating/seed1.pt", "commits": 1}`
- ✓ P28 gating seed2: checksum matches, committed once: `{"path": "results/p28_external_mosei/models/gating/seed2.pt", "commits": 1}`
- ✓ P28 gating seed3: checksum matches, committed once: `{"path": "results/p28_external_mosei/models/gating/seed3.pt", "commits": 1}`
- ✓ P28 gating seed4: checksum matches, committed once: `{"path": "results/p28_external_mosei/models/gating/seed4.pt", "commits": 1}`
- ✓ P28 attention seed0: checksum matches, committed once: `{"path": "results/p28_external_mosei/models/attention/seed0.pt", "commits": 1}`
- ✓ P28 attention seed1: checksum matches, committed once: `{"path": "results/p28_external_mosei/models/attention/seed1.pt", "commits": 1}`
- ✓ P28 attention seed2: checksum matches, committed once: `{"path": "results/p28_external_mosei/models/attention/seed2.pt", "commits": 1}`
- ✓ P28 attention seed3: checksum matches, committed once: `{"path": "results/p28_external_mosei/models/attention/seed3.pt", "commits": 1}`
- ✓ P28 attention seed4: checksum matches, committed once: `{"path": "results/p28_external_mosei/models/attention/seed4.pt", "commits": 1}`

**B5 MOSEI used the frozen CH-SIMS method and thresholds: PASS**

Rule: P28 candidates use delta = epsilon = 0.4 with the unchanged CandidateSelector; P28's pre-registration precedes its results.

- ✓ P28 candidates.json: delta = epsilon = 0.4: `{"delta": 0.4, "epsilon": 0.4}`
- ✓ P28 code constants equal P14's
- ✓ P28 imports the unchanged CandidateSelector
- ✓ interventions/counterfactual.py never modified (B3)
- ✓ every canonical P28 run after 96679ee or a declared data-audit input (B2): `{"runs": 11}`

### C. Candidate leakage

**C1 Every candidate is a usable training row: PASS**

Rule: every proposed and random candidate (CH-SIMS and MOSEI) is a usable training row, not the original, not validation/test, not excluded, never byte-identical to the original in the target modality.

- ✓ CH-SIMS candidate_id: usable training row, not the original, not validation/test, never identical: `{"rows": 6837, "not_usable_train": 0, "is_original": 0, "identical_to_original": 0, "missing": 0}`
- ✓ CH-SIMS random_candidate_id: usable training row, not the original, not validation/test, never identical: `{"rows": 6837, "not_usable_train": 0, "is_original": 0, "identical_to_original": 0, "missing": 0}`
- ✓ MOSEI candidate_id: usable training row, not the original, not validation/test, never identical: `{"rows": 19590, "not_usable_train": 0, "is_original": 0, "identical_to_original": 0, "missing": 0}`
- ✓ MOSEI random_candidate_id: usable training row, not the original, not validation/test, never identical: `{"rows": 19590, "not_usable_train": 0, "is_original": 0, "identical_to_original": 0, "missing": 0}`

**C2 CH-SIMS candidate replay with the test labels scrambled: PASS**

Rule: the committed P14 code reproduces candidates.csv and selection_probes.json; scrambled test labels leave the output identical.

- ✓ true labels: candidates.csv reproduced (6837 rows): `{"byte_identical": true, "identical": true, "exact_column_mismatches": 0, "max_abs_numeric": 0.0, "rows": 6837}`
- ✓ true labels: selection_probes.json reproduced: `{"max_abs": 0.0}`
- ✓ test labels scrambled: candidates.csv reproduced (6837 rows): `{"byte_identical": true, "identical": true, "exact_column_mismatches": 0, "max_abs_numeric": 0.0, "rows": 6837}`
- ✓ test labels scrambled: selection_probes.json reproduced: `{"max_abs": 0.0}`
- Note: Stored candidates.csv has 6837 rows (train, valid and test originals x 3 modalities).

**C3 MOSEI candidate replay with the test labels scrambled: PASS**

Rule: the committed P28 code, with every test row's label replaced by a random value, reproduces P28's candidates.csv.

- ✓ test labels scrambled: P28 candidates.csv reproduced: `{"byte_identical": true, "identical": true, "exact_column_mismatches": 0, "max_abs_numeric": 0.0, "rows": 19590}`
- ✓ test labels scrambled: P28 selection_probes.json reproduced

**C4 Reuse cut-off tau uses training and validation originals only: PASS**

Rule: tau recomputed from the train/valid rows of candidates.csv equals reuse_cutoff.json; the recorded candidates hash matches.

- ✓ recorded candidates SHA-256 matches
- ✓ tau recomputed (90th percentile, train + valid): `{"recomputed": {"audio": 0.06656912948061448, "text": 0.02857142857142857, "visual": 0.01978021978021978}, "stored": {"audio": 0.06656912948061448, "text": 0.02857142857142857, "visual": 0.01978021978021978}}`

### D. Inconsistent preprocessing

**D1 Every consumer used the same frozen preprocessing: PASS**

Rule: every recorded SHA-256 of the normalization, manifest, exclusions and feature arrays equals the current file and the frozen record.

- ✓ data/splits/exclusions.csv: frozen record = current file: `{"frozen": "3f73fbfda85b445252e5c110fb9e3170c489c9c5f3ce1bf8c39474f1abc51782", "current": "3f73fbfda85b445252e5c110fb9e3170c489c9c5f3ce1bf8c39474f1abc51782"}`
- ✓ features/audio/ch_sims_audio_raw.npy: frozen record = current file: `{"frozen": "9ac86e889ce653b4583ad17c10a254df81068c4af2fb0ff7fb01952531caee73", "current": "9ac86e889ce653b4583ad17c10a254df81068c4af2fb0ff7fb01952531caee73"}`
- ✓ features/audio/ch_sims_audio_z.npy: frozen record = current file: `{"frozen": "58595089835b27b7711058389c265eb922d9f2eb54303ad8cc840ca7a0fd6a03", "current": "58595089835b27b7711058389c265eb922d9f2eb54303ad8cc840ca7a0fd6a03"}`
- ✓ features/manifest.csv: frozen record = current file: `{"frozen": "fbaab9f28baac30db9e1fcd7d1d7da7cb36b32c9de23417f427bda4d33cdc81b", "current": "fbaab9f28baac30db9e1fcd7d1d7da7cb36b32c9de23417f427bda4d33cdc81b"}`
- ✓ features/normalization_train.json: frozen record = current file: `{"frozen": "e2c824176c9370993e5ae90dfc7850b8b7da11d6bd69ecaf9e9cb498d8290130", "current": "e2c824176c9370993e5ae90dfc7850b8b7da11d6bd69ecaf9e9cb498d8290130"}`
- ✓ features/text/ch_sims_text_raw.npy: frozen record = current file: `{"frozen": "4afccf2b58912131cc45c4fa82b9a4e172fc94494338ede79af72e27a4f0380c", "current": "4afccf2b58912131cc45c4fa82b9a4e172fc94494338ede79af72e27a4f0380c"}`
- ✓ features/text/ch_sims_text_z.npy: frozen record = current file: `{"frozen": "66e95ec499ed8bf2e19ff639ced12e81ce7a989d3442b38fbf3ce90b92e33371", "current": "66e95ec499ed8bf2e19ff639ced12e81ce7a989d3442b38fbf3ce90b92e33371"}`
- ✓ features/visual/ch_sims_visual_raw.npy: frozen record = current file: `{"frozen": "e259f26996e3ac5607d8fa05d868ba1baed3a5e4169e27b515ffbf154df9b83e", "current": "e259f26996e3ac5607d8fa05d868ba1baed3a5e4169e27b515ffbf154df9b83e"}`
- ✓ features/visual/ch_sims_visual_z.npy: frozen record = current file: `{"frozen": "a41be3141b5a9f3a515a8fdec9d8a39a3aa19a495e39ef556980ce7795d4f689", "current": "a41be3141b5a9f3a515a8fdec9d8a39a3aa19a495e39ef556980ce7795d4f689"}`
- ✓ all 43 recorded uses in results files equal the current file

**D2 Frozen predictions reproduce: PASS**

Rule: 5 seeds on validation and test agree with frozen_reference_predictions.csv within 1e-5.

- ✓ max |difference| over 5 seeds x (valid + test): `{"max_abs": 4.9995422357618224e-08, "rows": 4560}`

**D3 Intervention predictions reproduce from committed code (raw-space path): PASS**

Rule: zero, mean, noise (3 severities, regenerated RNG), proposed and random rebuilt for 5 seeds x 3 modalities on test through predict_raw agree with the stored predictions within 1e-5.

- ✓ originals vs P19 stored: `{"max_abs": 4.9995422357618224e-08}`
- ✓ zero vs P19 predictions.csv: `{"max_abs": 4.998950958734483e-08}`
- ✓ mean vs P19 predictions.csv: `{"max_abs": 4.999008178241393e-08}`
- ✓ noise_mild vs P19 predictions.csv: `{"max_abs": 4.999618530288075e-08}`
- ✓ noise_medium vs P19 predictions.csv: `{"max_abs": 4.9998855611299575e-08}`
- ✓ noise_severe vs P19 predictions.csv: `{"max_abs": 4.998016356339008e-08}`
- ✓ proposed vs P19 predictions.csv: `{"max_abs": 4.9990987779913176e-08}`
- ✓ random vs P19 predictions.csv: `{"max_abs": 4.99996185565621e-08}`
- ✓ zero vs its own prompt's predictions.csv (p10_zero_masking): `{"max_abs": 4.998950958734483e-08}`
- ✓ mean vs its own prompt's predictions.csv (p11_mean_replacement): `{"max_abs": 4.999008178241393e-08}`
- ✓ noise_mild vs its own prompt's predictions.csv (p12_noise_intervention): `{"max_abs": 4.999618530288075e-08}`
- ✓ noise_medium vs its own prompt's predictions.csv (p12_noise_intervention): `{"max_abs": 4.9998855611299575e-08}`
- ✓ noise_severe vs its own prompt's predictions.csv (p12_noise_intervention): `{"max_abs": 4.998016356339008e-08}`

**D4 MOSEI uses the same pipeline: PASS**

Rule: pooling rule identical in both feature specs; MOSEI z = (raw - mu) / sigma; array SHA-256 equal features/mosei/feature_spec.json.

- ✓ pooling rule identical: `{"pooling": "mean over valid steps (text: attention-mask tokens incl. [CLS]/[SEP]; audio/visual: first *_lengths frames)"}`
- ✓ row order rule identical
- ✓ 6 MOSEI arrays match their recorded SHA-256 (verified on load)
- ✓ text: z = (raw - mu) / sigma (float32 source, relative): `{"max_rel": 3.895278891768611e-07}`
- ✓ audio: z = (raw - mu) / sigma (float32 source, relative): `{"max_rel": 6.171406929933454e-07}`
- ✓ visual: z = (raw - mu) / sigma (float32 source, relative): `{"max_rel": 1.7810303237297929e-07}`

### E. Random seeds

**E1 Every run records its seed: PASS**

Rule: every meta.json records its seed and deterministic: true; multi-seed results use exactly seeds 0-4.

- ✓ all 87 runs record seed and deterministic = true: `{"runs": 87, "seeds_used": [0]}`
- ✓ configured seeds are 0-4
- ✓ every 'seeds' list in results files (17) equals [0, 1, 2, 3, 4]

**E2 Seeded randomness reproduces: PASS**

Rule: P19's 21 primary CMC estimates and 95% CIs recomputed with derive_seed(0, 'bootstrap', 'P19') within 1e-9; P00 determinism smoke test PASS.

- ✓ 21 P19 primary CMC estimates and CIs reproduced: `{"max_abs": 0.0}`
- ✓ P00 smoke test: deterministic CPU and CUDA training, seeded streams: `{"checks": {"python_version": "PASS", "directory_structure": "PASS", "locked_packages": "PASS", "core_imports": "PASS", "same_machine": "PASS", "seeded_random_streams": "PASS", "dataloader_shuffle_order": "PASS", "deterministic_training_cpu": "PASS", "deterministic_training_cuda": "PASS", "config_ro …`

**E3 The test suite passes: PASS**

Rule: pytest passes in full.

- ✓ pytest exit code 0: `{"summary": "168 passed in 18.07s"}`

**E4 Retraining reproducibility of the frozen models: NOT APPLICABLE**

Rule: N/A by protocol.

Not applicable: The protocol forbids retraining the frozen baseline after P09, so it is not re-run. Determinism was shown before freezing: P00 trained twice on CPU (and on CUDA) with bit-identical weights.


### F. Missing experiment logs

**F1 Every prompt has a complete experiment log: PASS**

Rule: P00-P30 logs exist with the header lines and the eight sections; '## In plain words' from P15 on.

- ✓ P00.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P01.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P02.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P03.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P04.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P05.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P06.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P07.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P08.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P09.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P10.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P11.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P12.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P13.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P14.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P15.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P16.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P17.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P18.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P19.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P20.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P21.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P22.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P23.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P24.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P25.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P26.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P27.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P28.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P29.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`
- ✓ P30.md header and sections: `{"title": true, "issue_line": true, "ran_line": true, "fingerprint": "a4709e9c5b97ab43", "model_line": true}`

**F2 Every prompt ran on the one machine: PASS**

Rule: every log header and every meta.json records a4709e9c5b97ab43 = ENVIRONMENT.md = this machine.

- ✓ ENVIRONMENT.md fingerprint: `{"recorded": "a4709e9c5b97ab43"}`
- ✓ this machine now: `{"now": "a4709e9c5b97ab43"}`
- ✓ every experiment log header
- ✓ every run meta.json (87)

**F3 Every results folder is complete: PASS**

Rule: each of results/p00_* ... p30_* has a machine-readable file (JSON or CSV) and a report.md.

- ✓ P00: p00_create_project
- ✓ P01: p01_audit_ch_sims
- ✓ P02: p02_verify_alignment
- ✓ P03: p03_feature_pipeline
- ✓ P04: p04_feature_quality
- ✓ P05: p05_text_baseline
- ✓ P06: p06_audio_baseline
- ✓ P07: p07_visual_baseline
- ✓ P08: p08_multimodal_concat_baseline
- ✓ P09: p09_freeze_baseline
- ✓ P10: p10_zero_masking
- ✓ P11: p11_mean_replacement
- ✓ P12: p12_noise_intervention
- ✓ P13: p13_distribution_shift
- ✓ P14: p14_candidate_replacements
- ✓ P15: p15_manual_inspection
- ✓ P16: p16_compare_distribution_shift
- ✓ P17: p17_semantic_minimality
- ✓ P18: p18_cross_modal_leakage
- ✓ P19: p19_compute_cmc
- ✓ P20: p20_attribution_stability
- ✓ P21: p21_gating_model
- ✓ P22: p22_attention_model
- ✓ P23: p23_weight_contribution_gap
- ✓ P24: p24_controlled_corruption
- ✓ P25: p25_cmc_vs_corruption
- ✓ P26: p26_integrated_quality_table
- ✓ P27: p27_statistical_analysis
- ✓ P28: p28_external_mosei
- ✓ P29: p29_qualitative_analysis
- ✓ P30: written by this run (checked after writing): `{"folder": "distribution_preserving_counterfactual_msa/results/p30_reproducibility_audit/"}`

**F4 Every canonical run is accounted for: FAIL**

Rule: every canonical run exists and completed on this machine, from a clean tree or with only later-committed output files of an earlier clean run; every failed or unfinished run is named in its log or unreferenced.

- ✗ canonical audit_20261104T142343Z_seed0: `{"status": "completed", "dirty": true, "commit": "3da711c", "changed_files": ["M distribution_preserving_counterfactual_msa/analysis/GATE_CRITERIA.md", "M distribution_preserving_counterfactual_msa/experiments/p28_mosei_audit.py", "?? distribution_preserving_counterfactual_msa/analysis/EXTERNAL_MOSE …`
- ✓ ... and 56 passing checks

**F5 Every prompt issue closed through a merged PR: PASS**

Rule: issues P00-P29 are closed, each by a merged PR whose body says 'Closes #issue'.

- ✓ P00 (#1) closed by a merged PR: `{"state": "CLOSED", "prs": [33]}`
- ✓ P01 (#2) closed by a merged PR: `{"state": "CLOSED", "prs": [34]}`
- ✓ P02 (#3) closed by a merged PR: `{"state": "CLOSED", "prs": [35]}`
- ✓ P03 (#4) closed by a merged PR: `{"state": "CLOSED", "prs": [36]}`
- ✓ P04 (#5) closed by a merged PR: `{"state": "CLOSED", "prs": [37]}`
- ✓ P05 (#6) closed by a merged PR: `{"state": "CLOSED", "prs": [38]}`
- ✓ P06 (#7) closed by a merged PR: `{"state": "CLOSED", "prs": [39]}`
- ✓ P07 (#8) closed by a merged PR: `{"state": "CLOSED", "prs": [40]}`
- ✓ P08 (#9) closed by a merged PR: `{"state": "CLOSED", "prs": [41]}`
- ✓ P09 (#10) closed by a merged PR: `{"state": "CLOSED", "prs": [42]}`
- ✓ P10 (#11) closed by a merged PR: `{"state": "CLOSED", "prs": [43]}`
- ✓ P11 (#12) closed by a merged PR: `{"state": "CLOSED", "prs": [44]}`
- ✓ P12 (#13) closed by a merged PR: `{"state": "CLOSED", "prs": [45]}`
- ✓ P13 (#14) closed by a merged PR: `{"state": "CLOSED", "prs": [46]}`
- ✓ P14 (#15) closed by a merged PR: `{"state": "CLOSED", "prs": [47]}`
- ✓ P15 (#16) closed by a merged PR: `{"state": "CLOSED", "prs": [48]}`
- ✓ P16 (#17) closed by a merged PR: `{"state": "CLOSED", "prs": [50]}`
- ✓ P17 (#18) closed by a merged PR: `{"state": "CLOSED", "prs": [51]}`
- ✓ P18 (#19) closed by a merged PR: `{"state": "CLOSED", "prs": [52]}`
- ✓ P19 (#20) closed by a merged PR: `{"state": "CLOSED", "prs": [53]}`
- ✓ P20 (#21) closed by a merged PR: `{"state": "CLOSED", "prs": [54]}`
- ✓ P21 (#22) closed by a merged PR: `{"state": "CLOSED", "prs": [55]}`
- ✓ P22 (#23) closed by a merged PR: `{"state": "CLOSED", "prs": [56]}`
- ✓ P23 (#24) closed by a merged PR: `{"state": "CLOSED", "prs": [57]}`
- ✓ P24 (#25) closed by a merged PR: `{"state": "CLOSED", "prs": [58]}`
- ✓ P25 (#26) closed by a merged PR: `{"state": "CLOSED", "prs": [59]}`
- ✓ P26 (#27) closed by a merged PR: `{"state": "CLOSED", "prs": [61]}`
- ✓ P27 (#28) closed by a merged PR: `{"state": "CLOSED", "prs": [62]}`
- ✓ P28 (#29) closed by a merged PR: `{"state": "CLOSED", "prs": [63]}`
- ✓ P29 (#30) closed by a merged PR: `{"state": "CLOSED", "prs": [65]}`

### G. Undocumented thresholds

**G1 Gate outcomes consistent everywhere: PASS**

Rule: each gate's criterion is in GATE_CRITERIA.md; its outcome agrees across the owner file, P26, P27, RQ summaries and CLAUDE.md.

- ✓ SR1: criterion in GATE_CRITERIA.md
- ✓ SR1: recorded FAIL everywhere: `{"owner": "FAIL"}`
- ✓ G1: criterion in GATE_CRITERIA.md
- ✓ G1: recorded PASS everywhere: `{"owner": "PASS", "P26": "PASS", "P27": "PASS", "text": "PASS"}`
- ✓ G2: criterion in GATE_CRITERIA.md
- ✓ G2: recorded PASS everywhere: `{"owner": "PASS", "P26": "PASS", "P27": "PASS", "text": "PASS"}`
- ✓ G3: criterion in GATE_CRITERIA.md
- ✓ G3: recorded FAIL everywhere: `{"owner": "FAIL", "P26": "FAIL", "P27": "FAIL", "text": "FAIL"}`
- ✓ G4: criterion in GATE_CRITERIA.md
- ✓ G4: recorded PASS everywhere: `{"owner": "PASS", "P26": "PASS", "P27": "PASS", "text": "PASS"}`
- ✓ G5: criterion in GATE_CRITERIA.md
- ✓ G5: recorded FAIL everywhere: `{"owner": "FAIL", "P26": "FAIL", "P27": "FAIL", "text": "FAIL"}`
- ✓ G6: criterion in GATE_CRITERIA.md
- ✓ G6: recorded NEEDS-JUDGEMENT everywhere: `{"owner": "NEEDS-JUDGEMENT", "text": "NEEDS-JUDGEMENT"}`
- ✓ CLAUDE.md decision 7 keeps G5 FAIL

**G2 Every threshold documented and equal to the code: PASS**

Rule: each inventory threshold is stated in its spec with the split it was chosen on and equals the value the code uses.

- ✓ SR1 I2 transcript similarity: `{"code_value": "0.9", "documented_value": "0.9", "spec": "analysis/GATE_CRITERIA.md", "documented": true, "code_equals_spec": true, "chosen_on": "a priori (P02 pre-registration)"}`
- ✓ SR1 I4 capped-audio minimum frames: `{"code_value": "360", "documented_value": "360", "spec": "analysis/GATE_CRITERIA.md", "documented": true, "code_equals_spec": true, "chosen_on": "a priori"}`
- ✓ SR1 I5 margin / minimum: `{"code_value": "(0.2, 0.7)", "documented_value": "(0.2, 0.7)", "spec": "analysis/GATE_CRITERIA.md", "documented": true, "code_equals_spec": true, "chosen_on": "a priori"}`
- ✓ SR1 I6 recall / margin / minimum: `{"code_value": "(0.5, 0.3, 0.6)", "documented_value": "(0.5, 0.3, 0.6)", "spec": "analysis/GATE_CRITERIA.md", "documented": true, "code_equals_spec": true, "chosen_on": "a priori"}`
- ✓ Visual dimension drop |value| > 1e6: `{"code_value": "1000000.0", "documented_value": "1000000.0", "spec": "features/FEATURE_SPEC.md", "documented": true, "code_equals_spec": true, "chosen_on": "training split"}`
- ✓ Normalization std floor: `{"code_value": "1e-08", "documented_value": "1e-08", "spec": "features/FEATURE_SPEC.md", "documented": true, "code_equals_spec": true, "chosen_on": "a priori"}`
- ✓ Baseline grid hidden / dropout / lr: `{"code_value": "([64, 128, 256], [0.0, 0.3], [0.001, 0.0001])", "documented_value": "([64, 128, 256], [0.0, 0.3], [0.001, 0.0001])", "spec": "config.yaml", "documented": true, "code_equals_spec": true, "chosen_on": "validation MAE (selection)"}`
- ✓ Early stopping patience / max epochs: `{"code_value": "(20, 200)", "documented_value": "(20, 200)", "spec": "config.yaml", "documented": true, "code_equals_spec": true, "chosen_on": "a priori (validation MAE monitored)"}`
- ✓ Bootstrap resamples: `{"code_value": "1000", "documented_value": "1000", "spec": "analysis/STATISTICAL_ANALYSIS_PLAN.md", "documented": true, "code_equals_spec": true, "chosen_on": "a priori (problem statement §7)"}`
- ✓ Noise severities s: `{"code_value": "(0.5, 1.0, 2.0)", "documented_value": "(0.5, 1.0, 2.0)", "spec": "interventions/CONVENTIONAL_SPEC.md", "documented": true, "code_equals_spec": true, "chosen_on": "a priori; sigma from training split"}`
- ✓ k-NN neighbours: `{"code_value": "5", "documented_value": "5", "spec": "analysis/SHIFT_METRICS.md", "documented": true, "code_equals_spec": true, "chosen_on": "a priori"}`
- ✓ MMD bandwidth rule: `{"code_value": "median heuristic", "documented_value": "median heuristic", "spec": "analysis/SHIFT_METRICS.md", "documented": true, "code_equals_spec": true, "chosen_on": "training split"}`
- ✓ Candidate delta (attribute change): `{"code_value": "0.4", "documented_value": "0.4", "spec": "interventions/CANDIDATE_SPEC.md", "documented": true, "code_equals_spec": true, "chosen_on": "a priori"}`
- ✓ Candidate epsilon (non-target): `{"code_value": "0.4", "documented_value": "0.4", "spec": "interventions/CANDIDATE_SPEC.md", "documented": true, "code_equals_spec": true, "chosen_on": "validation coverage (training + validation evidence)"}`
- ✓ Candidate nuisance ratio bounds: `{"code_value": "(0.5, 2.0)", "documented_value": "(0.5, 2.0)", "spec": "interventions/CANDIDATE_SPEC.md", "documented": true, "code_equals_spec": true, "chosen_on": "a priori"}`
- ✓ Probe alpha grid: `{"code_value": "(0.1, 1.0, 10.0, 100.0, 1000.0, 10000.0)", "documented_value": "(0.1, 1.0, 10.0, 100.0, 1000.0, 10000.0)", "spec": "interventions/CANDIDATE_SPEC.md", "documented": true, "code_equals_spec": true, "chosen_on": "validation MSE (selection)"}`
- ✓ MOSEI delta / epsilon (frozen): `{"code_value": "(0.4, 0.4)", "documented_value": "(0.4, 0.4)", "spec": "analysis/EXTERNAL_MOSEI_SPEC.md", "documented": true, "code_equals_spec": true, "chosen_on": "frozen from CH-SIMS"}`
- ✓ P15 soundness bands: `{"code_value": "('sound', 'NEEDS-JUDGEMENT', 'NEEDS-JUDGEMENT', 'unsound')", "documented_value": "('sound', 'NEEDS-JUDGEMENT', 'NEEDS-JUDGEMENT', 'unsound')", "spec": "interventions/INSPECTION_PROTOCOL.md", "documented": true, "code_equals_spec": true, "chosen_on": "a priori"}`
- ✓ Reuse cut-off percentile: `{"code_value": "90", "documented_value": "90", "spec": "analysis/GATE_CRITERIA.md", "documented": true, "code_equals_spec": true, "chosen_on": "training + validation originals"}`
- ✓ G4 chance level of pairwise agreement: `{"code_value": "0.5", "documented_value": "0.5", "spec": "analysis/STABILITY_SPEC.md", "documented": true, "code_equals_spec": true, "chosen_on": "a priori"}`
- ✓ Corruption severities: `{"code_value": "(0.25, 0.5, 0.75)", "documented_value": "(0.25, 0.5, 0.75)", "spec": "corruption/CORRUPTION_SPEC.md", "documented": true, "code_equals_spec": true, "chosen_on": "a priori"}`
- ✓ Significance level: `{"code_value": "0.05", "documented_value": "0.05", "spec": "analysis/STATISTICAL_ANALYSIS_PLAN.md", "documented": true, "code_equals_spec": true, "chosen_on": "a priori"}`
- ✓ P29 tails K = ceil(N/10), k = 3 per pole: `{"code_value": "(10, 3)", "documented_value": "(10, 3)", "spec": "analysis/QUALITATIVE_SELECTION_SPEC.md", "documented": true, "code_equals_spec": true, "chosen_on": "test pool (illustration only; tunes nothing)"}`
- ✓ P29 label-grid tolerance: `{"code_value": "1e-09", "documented_value": "1e-09", "spec": "analysis/QUALITATIVE_SELECTION_SPEC.md", "documented": true, "code_equals_spec": true, "chosen_on": "a priori"}`
- ✓ only P29's illustration thresholds use the test pool: `{"test_based": ["P29 tails K = ceil(N/10), k = 3 per pole"]}`

**G3 Every log documents its decisions: PASS**

Rule: every experiment log has a non-empty '## Decisions and thresholds' section.

- ✓ P00: `{"lines": 28}`
- ✓ P01: `{"lines": 10}`
- ✓ P02: `{"lines": 10}`
- ✓ P03: `{"lines": 19}`
- ✓ P04: `{"lines": 3}`
- ✓ P05: `{"lines": 11}`
- ✓ P06: `{"lines": 6}`
- ✓ P07: `{"lines": 2}`
- ✓ P08: `{"lines": 3}`
- ✓ P09: `{"lines": 9}`
- ✓ P10: `{"lines": 7}`
- ✓ P11: `{"lines": 2}`
- ✓ P12: `{"lines": 4}`
- ✓ P13: `{"lines": 7}`
- ✓ P14: `{"lines": 18}`
- ✓ P15: `{"lines": 19}`
- ✓ P16: `{"lines": 18}`
- ✓ P17: `{"lines": 13}`
- ✓ P18: `{"lines": 16}`
- ✓ P19: `{"lines": 17}`
- ✓ P20: `{"lines": 18}`
- ✓ P21: `{"lines": 19}`
- ✓ P22: `{"lines": 25}`
- ✓ P23: `{"lines": 25}`
- ✓ P24: `{"lines": 41}`
- ✓ P25: `{"lines": 20}`
- ✓ P26: `{"lines": 19}`
- ✓ P27: `{"lines": 16}`
- ✓ P28: `{"lines": 29}`
- ✓ P29: `{"lines": 22}`
- ✓ P30: `{"lines": 18}`

### H. Inconsistent feature extraction

**H1 Source releases are the published files: PASS**

Rule: unaligned_39.pkl and unaligned_50.pkl match the published MMSA SHA-256; label.csv and Raw.zip match P01/P28 records.

- ✓ CH-SIMS unaligned_39.pkl = published: `{"sha256": "c9e20c13ec0454d98bb9c1e520e490c75146bfa2dfeeea78d84de047dbdd442f"}`
- ✓ CH-SIMS label.csv = P01 record: `{"sha256": "c7cdb97d9270b8cd975fd01cbf9b79e3526162be73634a50e0c622acdf16ae15"}`
- ✓ CH-SIMS Raw.zip = P01 record: `{"sha256": "350095692dfbe434cf0908d4f6d1cfa076af85f34dbab06d5e9f150a17e50470"}`
- ✓ MOSEI unaligned_50.pkl = published
- ✓ MOSEI label.csv = P28 record
- ✓ MOSEI Raw.zip = P28 record

**H2 CH-SIMS features rebuild exactly: PASS**

Rule: re-pooling the release with the committed P03 code reproduces the 6 arrays bit for bit, the manifest and the normalization; dropped dims [288, 289, 290].

- ✓ dropped visual dimensions (training rule): `{"dropped": [288, 289, 290]}`
- ✓ text_raw bit-identical: `{"shape": [2281, 768]}`
- ✓ text_z bit-identical: `{"shape": [2281, 768]}`
- ✓ audio_raw bit-identical: `{"shape": [2281, 33]}`
- ✓ audio_z bit-identical: `{"shape": [2281, 33]}`
- ✓ visual_raw bit-identical: `{"shape": [2281, 706]}`
- ✓ visual_z bit-identical: `{"shape": [2281, 706]}`
- ✓ manifest.csv identical
- ✓ normalization_train.json identical

**H3 Array hashes and dimensions consistent: PASS**

Rule: the 12 feature arrays match their feature specs; model input dims 1,507 and 877 equal the sums of modality dims.

- ✓ CH-SIMS: 6 arrays match the feature spec
- ✓ CH-SIMS: array shapes equal the spec
- ✓ MOSEI: 6 arrays match the feature spec
- ✓ MOSEI: array shapes equal the spec
- ✓ CH-SIMS model input 1,507 = 768 + 33 + 706
- ✓ MOSEI model input 877 = 768 + 74 + 35

**H4 Re-encoding checks recorded as passing: PASS**

Rule: P02 I3, P24 C1-C3 and P28's text-encoder and C1/C2 checks are recorded as passing.

- ✓ P02 I3: stored text features = bert-base-chinese for all 2,281 samples: `{"counts": {"OK": 2281}, "key_stat": "median cos_own 1.0000 vs median max control 0.5245"}`
- ✓ P24 C1 text re-encoding within tolerance: `{"value": 1.2429555257043035e-05}`
- ✓ P24 C2 audio/visual pooling exact
- ✓ P24 C3 originals = P09 reference
- ✓ P28 C1 text re-encoding within tolerance: `{"value": 4.519202879493811e-05}`
- ✓ P28 C2 audio/visual pooling exact
- ✓ P28 bert-base-uncased reproduces stored text features (20 training rows): `{"min_cosine": 0.9999999999949603}`

**H5 MOSEI data audit reproduces from committed code: PASS**

Rule: the committed p28_mosei_audit.py re-run into a scratch folder gives the stored audit.json apart from the run fields.

- ✓ audit.json equal apart from run_id, run_dir, git_commit: `{"keys": 9}`
- ✓ replay ran on committed code

**H6 Missing-modality imputation consistent: NOT APPLICABLE**

Rule: N/A: the imputation never fires.

Not applicable: FEATURE_SPEC §4 imputation never fires: missing flags CH-SIMS {'text': 0, 'audio': 0, 'visual': 0}, CMU-MOSEI {'text': 0, 'audio': 0, 'visual': 0}; the H2 rebuild gives {'text': 0, 'audio': 0, 'visual': 0}.


### I. Accidental reuse of RAMWN/TG-RAMWN artifacts

**I1 Nothing refers to the excluded projects: PASS**

Rule: no tracked code, configuration or result file mentions RAMWN, TG-RAMWN, major-project-phase-2 or 'Modality Reweighting'; documentation mentions are prohibitions only.

- ✓ no mention in tracked code, configuration or result files
- ✓ documentation mentions (37) are prohibitions or exclusions
- Note: 37 documentation mentions, all listed in checklist.json.

**I2 Every import from an allowed source: FAIL**

Rule: imports resolve to the standard library, requirements.txt packages or this project's packages; no sys.path change; no absolute path outside the repository.

- ✓ 117 Python files: every import allowed: `{"third_party_allowed": ["matplotlib", "numpy", "pandas", "pytest", "scipy", "sklearn", "torch", "tqdm", "transformers", "yaml"]}`
- ✗ no sys.path manipulation: `{"files": ["paper/supervisor/build_p15_inspection_report.py: sys.path.insert(0, str(DPC))"]}`
- ✓ no absolute path outside the repository in code
- ✓ no absolute path in configuration files

**I3 Every model file belongs to this study: PASS**

Rule: every tracked .pt is recorded (path, SHA-256) by a results file written by a logged run on this machine.

- ✓ ... and 45 passing checks

**I4 SR6: no extra mechanism in the method: PASS**

Rule: no reliability, uncertainty, trust, GNN or hypergraph identifiers in the method code; no graph-learning package required.

- ✓ interventions/counterfactual.py: no such identifier
- ✓ interventions/conventional.py: no such identifier
- ✓ analysis/cmc.py: no such identifier
- ✓ models/frozen.py: no such identifier
- ✓ models/mlp.py: no such identifier
- ✓ no graph-learning package in requirements-lock.txt
- ✓ no graph library imported by any project file
- Note: networkx (a graph-analysis library, no learning component) is in requirements-lock.txt only as a transitive dependency of PyTorch (pip: 'Required-by: torch'); no project file imports it.

**I5 Only this study's repository is used: PASS**

Rule: one remote (this study's), no submodules.

- ✓ one remote: lucenity0/major-project: `{"remotes": ["https://github.com/lucenity0/major-project.git"]}`
- ✓ no submodules

### J. Repository ground rules (issue notes)

**J1 No AI attribution anywhere: PASS**

Rule: check_attribution.sh --all prints OK; no PR title or body matches attribution_patterns.txt.

- ✓ check_attribution.sh --all: `{"output": "no-ai-attribution: OK (236 commit(s) checked)"}`
- ✓ 33 merged PR titles and bodies

**J2 No data, large files or secrets in git: PASS**

Rule: nothing under data/raw or data/processed, no .npy/.npz/.pkl, no blob over 50 MB in history; no token-like secret tracked.

- ✓ 1895 objects in history: no blob over 50 MB
- ✓ no file under data/raw or data/processed ever committed
- ✓ no .npy/.npz/.pkl ever committed
- ✓ no token-like secret in tracked files
- Note: Largest blob in history: 12.9 MB.

**J3 Every pre-registration commit stays visible: PASS**

Rule: every pre-registration commit is reachable from main (or HEAD for P30).

- ✓ daee976 P02: reachable from origin/main: `{"subject": "P02: pre-register SR1 alignment criteria (Refs #3)"}`
- ✓ ea69fcc P03: reachable from origin/main: `{"subject": "P03: pre-register the fixed feature pipeline specification (Refs #4)"}`
- ✓ d45e4fa P05: reachable from origin/main: `{"subject": "config.yaml: baseline training protocol (P05-P08)"}`
- ✓ d45e4fa P06: reachable from origin/main: `{"subject": "config.yaml: baseline training protocol (P05-P08)"}`
- ✓ d45e4fa P07: reachable from origin/main: `{"subject": "config.yaml: baseline training protocol (P05-P08)"}`
- ✓ d45e4fa P08: reachable from origin/main: `{"subject": "config.yaml: baseline training protocol (P05-P08)"}`
- ✓ 885f565 P10: reachable from origin/main: `{"subject": "P10: pre-register the conventional intervention definitions (zero, mean, noise) (Refs #11)"}`
- ✓ 56cb6e2 P13: reachable from origin/main: `{"subject": "P13: pre-register distribution-shift metric definitions (MMD, k-NN distance) (Refs #14)"}`
- ✓ adb8490 P14: reachable from origin/main: `{"subject": "P14: pre-register candidate-selection spec, shift-metric amendment and gate criteria G1-G3 (Refs #15)"}`
- ✓ cb03a86 P15: reachable from origin/main: `{"subject": "P15: pre-register the manual inspection protocol, criteria and soundness rule (Refs #16)"}`
- ✓ 0a433e4 P15: reachable from origin/main: `{"subject": "P15: pre-register protocol amendment 1 (supervisor decision: visual C1-C4, audio non-semantic aspects only, text not inspected) (Refs #16)"}`
- ✓ 9d07bb8 P15: reachable from origin/main: `{"subject": "P15: pre-register protocol amendment 2 (Mandarin-fluent evaluator, all 300 pairs, original rule) (Refs #16)"}`
- ✓ e8d3d44 P16: reachable from origin/main: `{"subject": "P16: pre-register the highly-reused candidate cut-off (train/valid only) and P16 reporting (Refs #17)"}`
- ✓ 0923796 P17: reachable from origin/main: `{"subject": "P17: pre-register descriptive reporting for semantic minimality (Refs #18)"}`
- ✓ f775767 P18: reachable from origin/main: `{"subject": "P18: pre-register the leakage probes and reporting before any P18 statistic (Refs #19)"}`
- ✓ 2bfd823 P19: reachable from origin/main: `{"subject": "P19: pre-register CMC definitions, normalization and reporting (Refs #20)"}`
- ✓ 8cdc59b P20: reachable from origin/main: `{"subject": "P20: pre-register stability definitions and the Gate G4 criterion (Refs #21)"}`
- ✓ 0350686 P21: reachable from origin/main: `{"subject": "P21: pre-register the gating model specification (Refs #22)"}`
- ✓ 0450e65 P22: reachable from origin/main: `{"subject": "P22: pre-register the attention model specification (Refs #23)"}`
- ✓ 6cce348 P23: reachable from origin/main: `{"subject": "P23: pre-register the weight-contribution comparison (Refs #24)"}`
- ✓ a545c4d P24: reachable from origin/main: `{"subject": "P24: pre-register the controlled corruption spec and the Gate G5 criterion (Refs #25)"}`
- ✓ b34e4b3 P26: reachable from origin/main: `{"subject": "P26: pre-register the integrated table's statistics, layout and markers (Refs #27)"}`
- ✓ 7845147 P27: reachable from origin/main: `{"subject": "P27: pre-register the statistical analysis plan (p-values, multiplicity, effect sizes, verdict rule) (Refs #28)"}`
- ✓ 96679ee P28: reachable from origin/main: `{"subject": "P28: pre-register the MOSEI application of the frozen method and the Gate G6 criterion (Refs #29)"}`
- ✓ 7f24c6f P29: reachable from origin/main: `{"subject": "P29: pre-register the qualitative example selection rule (Refs #30)"}`
- ✓ 9bb6dbc P30: reachable from HEAD: `{"subject": "P30: pre-register the reproducibility audit checklist and its PASS/FAIL/N/A rules (Refs #31)"}`

### K. Transcription and integrity

**K1 Baseline-performance table matches the stored results: PASS** (as found: FAIL)

Rule: every copy (Table 2, P08 log, Phase 0-1 checkpoint, P27 log and reports) matches P05-P08 results.json to the precision shown.

- ✓ paper/tables/table_02_baseline_performance.md: 70 cells
- ✓ paper/experiment_log/P08.md: 32 cells
- ✓ paper/checkpoints/phase-0-1.md: 32 cells
- ✓ paper/experiment_log/P27.md: 32 cells
- ✓ distribution_preserving_counterfactual_msa/results/p27_statistical_analysis/report.md: 32 cells
- ✓ distribution_preserving_counterfactual_msa/results/p27_statistical_analysis/all_rq/report.md: 32 cells

As found:
- ✗ paper/tables/table_02_baseline_performance.md: 70 cells: `{"mismatches": [{"model": "Text", "metric": "acc2", "kind": "std", "shown": "0.007", "stored": 0.006491202176889008, "abs_diff": 0.0005087978231109918, "doc": "paper/tables/table_02_baseline_performance.md"}]}`
- ✗ paper/experiment_log/P08.md: 32 cells: `{"mismatches": [{"model": "Text", "metric": "acc2", "kind": "std", "shown": "0.007", "stored": 0.006491202176889008, "abs_diff": 0.0005087978231109918, "doc": "paper/experiment_log/P08.md"}]}`
- ✗ paper/checkpoints/phase-0-1.md: 32 cells: `{"mismatches": [{"model": "Text", "metric": "acc2", "kind": "std", "shown": "0.007", "stored": 0.006491202176889008, "abs_diff": 0.0005087978231109918, "doc": "paper/checkpoints/phase-0-1.md"}]}`

**K2 FROZEN.md matches: PASS**

Rule: FROZEN.md's reference performance equals freeze.json.

- ✓ valid: 8 numbers: `{"max_abs_diff": 4.710040180067043e-05}`
- ✓ test: 8 numbers: `{"max_abs_diff": 3.8336292104868e-05}`
- ✓ reproduction max |difference| 9.1e-07 as stated

**K3 No result file changed after it was recorded or consumed: PASS**

Rule: every recorded (path, SHA-256) pair in results/**/*.json and every input-checksum record of P16-P29 matches the current file.

- ✓ 248 recorded checksums: `{"verified": 241, "sources": 7}`
- ✓ P27 inputs (5) unchanged

**K4 P15's ratings untouched (decision 1): FAIL**

Rule: no file under results/p15_manual_inspection/ modified or deleted after the closure decision on 2026-10-27.

- ✗ no existing P15 result file modified or deleted (3 modified by 688c10a): `{"baseline_commit": "2896f8f", "changed": ["distribution_preserving_counterfactual_msa/results/p15_manual_inspection/evaluator_report.md", "distribution_preserving_counterfactual_msa/results/p15_manual_inspection/evaluator_results.csv", "distribution_preserving_counterfactual_msa/results/p15_manual_ …`
- ✓ P15 summary outcome still 'unsound'
- Note: evaluator_results.csv: 300 rows; every column except 'inspector' identical to the pre-closure version: True; 'inspector' changed from a personal name (not repeated here) to ['Mandarin-fluent evaluator'].
- Note: Added after 2026-10-27 (post-hoc scale-direction check): ['scale_direction_check.json', 'scale_direction_check.md']

## Corrections made by P30

- `paper/tables/table_02_baseline_performance.md`: Text acc2 std shown as 0.007, stored 0.00649 (|difference| 0.00051 > half a unit of the last digit).
- `paper/experiment_log/P08.md`: Text acc2 std shown as 0.007, stored 0.00649 (|difference| 0.00051 > half a unit of the last digit).
- `paper/checkpoints/phase-0-1.md`: Text acc2 std shown as 0.007, stored 0.00649 (|difference| 0.00051 > half a unit of the last digit).

## Files

- `checklist.json`, `checklist.csv`: every item with both statuses and every check
- `runs.csv`: every run (canonical or not) with status, tree state and commit
- `preregistration.csv`: every canonical run of a governed prompt against its pre-registration
- `thresholds.csv`: the threshold inventory
- `checksums.csv`: every recorded checksum and its current state
- figures: figures/p30_reproducibility_audit/checklist_overview.png, figures/p30_reproducibility_audit/preregistration_timeline.png
