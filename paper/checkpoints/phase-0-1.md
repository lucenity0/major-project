# Supervisor checkpoint — after Phase 0–1

**Evidence required (protocol):** "Dataset audit, alignment report, fixed features, unimodal and multimodal baseline."

Prompts P00–P09 all ran on the machine with fingerprint `a4709e9c5b97ab43`, with no AI attribution in git history.

## 1. Dataset audit: complete (P01, #2, PR #34)

- **Source.** CH-SIMS v1 from the official MMSA release. The SHA-256 of `unaligned_39.pkl` matches the published hash.
- **Splits.** 2,281 samples, official split 1,368 / 456 / 457, verified in both label.csv and the pkl.
- **Quality.** No missing modalities. Labels lie in [−1, 1] with 11 levels. There are no speaker IDs, and the split
  is at clip level.
- **Findings:**
  - 216 samples (9.5%) have non-physical values in visual dimensions 288–290.
  - One clip is released twice under two IDs, across train/test.
- **Files:** `distribution_preserving_counterfactual_msa/results/p01_audit_ch_sims/report.md` ·
  `paper/tables/table_01_dataset_statistics.md` · `paper/experiment_log/P01.md`

## 2. Alignment report: complete; the gate was resolved by the supervisor (P02, #3, PR #35)

- **Criteria and outcome.** The SR1 criteria were pre-registered (`analysis/GATE_CRITERIA.md`, `daee976`). The
  outcome was **FAIL**, with 33 ERROR samples.
- **Resolution (2026-10-05, @lucenity0).** A listening check confirmed **one** genuine misalignment,
  `video_0027$_$0010`. It is excluded. 32 flags are documented false alarms and are kept. The train copy of the
  duplicated test clip is excluded from training.
- **Exclusion list:** `data/splits/exclusions.csv` (`6635571`).
- **Strong positive checks:**
  - stored BERT tokens reproduce a fresh tokenization (2,271 exact, 10 near)
  - text features equal bert-base-chinese outputs (cosine 1.000)
  - audio length tracks duration (median deviation 0.3%)
  - visual length tracks duration (ρ = 0.988)
- **Files:** `distribution_preserving_counterfactual_msa/results/p02_verify_alignment/{report.md, resolution.md}` ·
  `paper/experiment_log/P02.md`

## 3. Fixed features: complete (P03 #4 / PR #36, P04 #5 / PR #37)

- **Specification.** `features/FEATURE_SPEC.md` was committed before any array existed. It covers:
  - the official features
  - mean pooling over valid steps
  - visual dimensions 288–290 dropped by a training-only rule
  - z-scores from the 1,367 training rows
  - interventions acting on raw pooled features
- **Representation sizes.** Text 768-d, audio 33-d, visual 706-d. Every array is SHA-256-verified on load, and three
  builds were identical.
- **Quality (P04).** Text and audio are well behaved. Visual is highly redundant (8 principal components give 90% of
  the variance) and heavy-tailed. The splits are comparable: no dimension has |SMD| > 0.2.
- **Files:** `distribution_preserving_counterfactual_msa/results/p03_feature_pipeline/`,
  `.../results/p04_feature_quality/` · `paper/tables/supp_s1_feature_statistics.md`

## 4. Unimodal and multimodal baseline: complete; frozen (P05–P09, #6–#10)

Shared protocol, fixed before any training: target M, L1 loss, a 12-point grid, seeds 0–4, and selection by
validation MAE. The test set was evaluated once per model, after selection.

| Model (test, 5 seeds) | MAE ↓ | Pearson ↑ | Acc-2 | F1 |
|---|---|---|---|---|
| Text | 0.450 ± 0.005 | 0.573 ± 0.011 | 0.754 ± 0.006 | 0.756 ± 0.007 |
| Audio | 0.557 ± 0.003 | 0.184 ± 0.017 | 0.645 ± 0.010 | 0.608 ± 0.012 |
| Visual | 0.509 ± 0.004 | 0.468 ± 0.006 | 0.759 ± 0.011 | 0.752 ± 0.013 |
| **T+A+V (plain concatenation)** | **0.399 ± 0.004** | **0.668 ± 0.008** | **0.804 ± 0.012** | **0.805 ± 0.012** |

Corrected in P30 (2026-11-09): text Acc-2 std was shown as 0.007. The stored value is 0.00649 (`distribution_preserving_counterfactual_msa/results/p05_text_baseline/results.json`, test acc2 std over seeds 0–4), which rounds to 0.006. Only the rounding of this one cell changed.

- **Frozen (P09).** The T+A+V model is frozen in `distribution_preserving_counterfactual_msa/FROZEN.md` and
  `frozen_baseline.json`. All 5 seeds are frozen; the primary is seed 0, with test MAE 0.392 and r 0.680.
- **Checks.** The loader asserts every checksum, and the frozen CPU inference reproduces P08 to within 9e-7.
- **Files:** `paper/tables/table_02_baseline_performance.md` · `paper/experiment_log/P05.md` … `P09.md`

## Gate outcomes so far

| Gate | Prompt | Criterion | Outcome |
|---|---|---|---|
| SR1 alignment | P02 | `analysis/GATE_CRITERIA.md` (SR1): FAIL if any ERROR in I1–I8 | **FAIL** (33 ERROR) → **resolved by supervisor decision** (#3): 1 confirmed error excluded, 32 false alarms kept |

## Negative or unexpected results

- **Visual feature defect** in 9.5% of samples. It was handled by dropping 3 dimensions, decided on training data.
  28 samples with degenerate visual sequences are kept and flagged.
- **A test clip duplicated in train**, excluded from training. **One transcript/audio misalignment**, excluded.
- **Miscalibrated P02 rules.** The I5 and I6 ERROR rules were miscalibrated: under a null, they flag more samples
  than they flagged for real. This is documented post hoc; the criteria were not rewritten.
- **Audio is a weak predictor** of the multimodal label: r = 0.18, and its Acc-2 is below the majority-class rate.
- **Validation was harder than test** for the visual and concatenation models.
- **Visual features are low in effective dimensionality** (8 principal components give 90% of the variance).

## Open concerns

- **Unimodal target.** The baselines predict the multimodal label M. The protocol doesn't specify the target; this
  was flagged on #6 with no objection so far.
- **Visual distances.** Distance-based distribution metrics on visual features (P13/P16) will be dominated by a few
  directions. The degenerate visual samples are an outlying cluster that could inflate shift measures. Both should
  be considered when P13 pre-registers its metrics.
- **Laptop limitations.** Windows Smart App Control blocks some compiled packages (PyAV), and process launches are
  slow (about 5 s per ffmpeg call). This is workable but slows media-level steps.
- **Upcoming steps that need a person:** P15 (manual inspection of 100 pairs per modality) and P28 (CMU-MOSEI
  download, if its source needs a licence step).

## Decisions needed from the supervisor

None blocking. Please confirm, or object on the issue, to:
- (a) the multimodal target M for unimodal baselines (#6)
- (b) keeping the 28 degenerate visual samples, flagged rather than excluded
