# P24 — Create controlled modality corruption: report

Corruption pre-registered in `corruption/CORRUPTION_SPEC.md` (Gate G5 in `analysis/GATE_CRITERIA.md`). Frozen baseline (`frozen_baseline.json`, checksums asserted), primary model seed 0, 5-seed summaries over seeds [0, 1, 2, 3, 4]. Rows: 455 validation, 457 test. 1000 bootstrap resamples per split (derive_seed(0, 'bootstrap', 'P24', split)). Run `logs/p24_controlled_corruption/corruption_20261104T064844Z_seed0`, commit `883b319e62f4`.

- **Corruption:** temporal occlusion: a contiguous block of k = min(T - 1, floor(p T + 0.5)) valid steps is removed, start floor(u (T - k + 1)), u shared by the severities (nested blocks); r_m recomputed from the remaining steps. Severities: mild 0.25, medium 0.5, severe 0.75.
- **Text** is re-encoded by `google-bert/bert-base-chinese` (revision `8f23c25`); audio and visual are re-pooled from the remaining frames.
- **CS:** CS_m = L(y, yhat_corr,m) - L(y, yhat), L = |clip(yhat) - clip(y)|; > 0: the corruption increased the error.
- **Wording:** behavioral sensitivity measure, not a causal effect (SR4).

## Prediction degradation — test (457 rows; primary model; original MAE 0.3920)

| Modality | Severity | Mean CS = MAE change [95% CI] | Prediction shift [95% CI] | Displacement (RMS z) | CS > 0 / < 0 / = 0 | MAE corrupted | 5 seeds mean CS |
|---|---|---|---|---|---|---|---|
| Text | Mild (25%) | +0.0354 [+0.0158, +0.0551] | 0.1859 [0.1713, 0.2006] | 0.673 | 0.52 / 0.42 / 0.06 | 0.4274 | +0.0353 ± 0.0080 |
| Text | Medium (50%) | +0.0653 [+0.0335, +0.0935] | 0.2910 [0.2680, 0.3139] | 1.047 | 0.57 / 0.40 / 0.04 | 0.4572 | +0.0706 ± 0.0134 |
| Text | Severe (75%) | +0.1382 [+0.1019, +0.1756] | 0.3825 [0.3512, 0.4108] | 1.539 | 0.61 / 0.37 / 0.02 | 0.5301 | +0.1312 ± 0.0137 |
| Audio | Mild (25%) | -0.0004 [-0.0017, +0.0011] | 0.0121 [0.0110, 0.0132] | 0.226 | 0.46 / 0.46 / 0.08 | 0.3916 | -0.0006 ± 0.0003 |
| Audio | Medium (50%) | +0.0006 [-0.0018, +0.0030] | 0.0209 [0.0192, 0.0229] | 0.416 | 0.51 / 0.42 / 0.07 | 0.3925 | +0.0000 ± 0.0004 |
| Audio | Severe (75%) | +0.0052 [+0.0015, +0.0091] | 0.0350 [0.0323, 0.0377] | 0.680 | 0.52 / 0.41 / 0.07 | 0.3971 | +0.0041 ± 0.0018 |
| Visual | Mild (25%) | +0.0032 [-0.0005, +0.0069] | 0.0299 [0.0272, 0.0328] | 0.141 | 0.47 / 0.44 / 0.09 | 0.3952 | +0.0020 ± 0.0008 |
| Visual | Medium (50%) | +0.0061 [-0.0008, +0.0127] | 0.0593 [0.0538, 0.0647] | 0.282 | 0.49 / 0.42 / 0.08 | 0.3981 | +0.0026 ± 0.0033 |
| Visual | Severe (75%) | +0.0063 [-0.0046, +0.0164] | 0.0918 [0.0840, 0.1004] | 0.466 | 0.46 / 0.47 / 0.07 | 0.3983 | +0.0066 ± 0.0067 |

**Severity monotonicity (test, paired differences of mean CS; descriptive)**

| Modality | Medium − mild | Severe − medium |
|---|---|---|
| Text | +0.0298 [+0.0052, +0.0538] higher | +0.0729 [+0.0427, +0.1033] higher |
| Audio | +0.0010 [-0.0008, +0.0028] not significant | +0.0046 [+0.0020, +0.0074] higher |
| Visual | +0.0029 [-0.0019, +0.0079] not significant | +0.0002 [-0.0066, +0.0074] not significant |

**Corruption actually applied (test)**

| Modality | Valid steps T (min / median / max) | Severity | Mean fraction removed k/T | Rows with k = 0 | Rows unchanged |
|---|---|---|---:|---:|---:|
| Text | 1 / 15 / 37 | Mild | 0.260 | 2 | 2 |
| Text | 1 / 15 / 37 | Medium | 0.517 | 2 | 2 |
| Text | 1 / 15 / 37 | Severe | 0.757 | 2 | 2 |
| Audio | 43 / 141 / 400 | Mild | 0.251 | 0 | 0 |
| Audio | 43 / 141 / 400 | Medium | 0.502 | 0 | 0 |
| Audio | 43 / 141 / 400 | Severe | 0.751 | 0 | 0 |
| Visual | 3 / 20 / 55 | Mild | 0.257 | 0 | 3 |
| Visual | 3 / 20 / 55 | Medium | 0.515 | 0 | 3 |
| Visual | 3 / 20 / 55 | Severe | 0.756 | 0 | 3 |

## Prediction degradation — validation (455 rows; primary model; original MAE 0.4172)

| Modality | Severity | Mean CS = MAE change [95% CI] | Prediction shift [95% CI] | Displacement (RMS z) | CS > 0 / < 0 / = 0 | MAE corrupted | 5 seeds mean CS |
|---|---|---|---|---|---|---|---|
| Text | Mild (25%) | +0.0394 [+0.0199, +0.0579] | 0.1856 [0.1704, 0.2010] | 0.677 | 0.56 / 0.39 / 0.05 | 0.4566 | +0.0372 ± 0.0046 |
| Text | Medium (50%) | +0.0710 [+0.0455, +0.0961] | 0.2846 [0.2638, 0.3057] | 1.069 | 0.60 / 0.37 / 0.02 | 0.4882 | +0.0672 ± 0.0056 |
| Text | Severe (75%) | +0.1112 [+0.0744, +0.1485] | 0.3906 [0.3619, 0.4177] | 1.561 | 0.59 / 0.39 / 0.02 | 0.5284 | +0.1183 ± 0.0057 |
| Audio | Mild (25%) | +0.0011 [-0.0002, +0.0025] | 0.0120 [0.0111, 0.0130] | 0.239 | 0.47 / 0.45 / 0.08 | 0.4184 | +0.0005 ± 0.0008 |
| Audio | Medium (50%) | +0.0013 [-0.0012, +0.0037] | 0.0212 [0.0195, 0.0230] | 0.423 | 0.50 / 0.42 / 0.08 | 0.4185 | +0.0001 ± 0.0012 |
| Audio | Severe (75%) | +0.0040 [-0.0002, +0.0080] | 0.0344 [0.0318, 0.0372] | 0.690 | 0.49 / 0.43 / 0.08 | 0.4212 | +0.0018 ± 0.0019 |
| Visual | Mild (25%) | -0.0028 [-0.0071, +0.0015] | 0.0323 [0.0290, 0.0355] | 0.151 | 0.44 / 0.46 / 0.09 | 0.4144 | -0.0016 ± 0.0009 |
| Visual | Medium (50%) | -0.0043 [-0.0123, +0.0033] | 0.0599 [0.0542, 0.0663] | 0.295 | 0.44 / 0.47 / 0.10 | 0.4129 | -0.0020 ± 0.0035 |
| Visual | Severe (75%) | -0.0044 [-0.0171, +0.0084] | 0.1028 [0.0921, 0.1139] | 0.500 | 0.47 / 0.44 / 0.09 | 0.4128 | +0.0001 ± 0.0079 |

**Severity monotonicity (validation, paired differences of mean CS; descriptive)**

| Modality | Medium − mild | Severe − medium |
|---|---|---|
| Text | +0.0316 [+0.0081, +0.0539] higher | +0.0402 [+0.0068, +0.0749] higher |
| Audio | +0.0002 [-0.0016, +0.0019] not significant | +0.0027 [-0.0004, +0.0059] not significant |
| Visual | -0.0015 [-0.0066, +0.0035] not significant | -0.0001 [-0.0081, +0.0082] not significant |

**Corruption actually applied (validation)**

| Modality | Valid steps T (min / median / max) | Severity | Mean fraction removed k/T | Rows with k = 0 | Rows unchanged |
|---|---|---|---:|---:|---:|
| Text | 2 / 14 / 37 | Mild | 0.261 | 0 | 0 |
| Text | 2 / 14 / 37 | Medium | 0.520 | 0 | 0 |
| Text | 2 / 14 / 37 | Severe | 0.760 | 0 | 0 |
| Audio | 37 / 141 / 400 | Mild | 0.251 | 0 | 0 |
| Audio | 37 / 141 / 400 | Medium | 0.502 | 0 | 0 |
| Audio | 37 / 141 / 400 | Severe | 0.751 | 0 | 0 |
| Visual | 2 / 20 / 55 | Mild | 0.258 | 0 | 11 |
| Visual | 2 / 20 / 55 | Medium | 0.514 | 0 | 11 |
| Visual | 2 / 20 / 55 | Severe | 0.755 | 0 | 11 |

## 5 frozen seed models (mean ± std of the per-model mean, ddof = 1)

| Split | Modality | Severity | Mean CS | Prediction shift |
|---|---|---|---|---|
| Test | Text | Mild | +0.0353 ± 0.0080 | 0.1843 ± 0.0070 |
| Test | Text | Medium | +0.0706 ± 0.0134 | 0.2890 ± 0.0087 |
| Test | Text | Severe | +0.1312 ± 0.0137 | 0.3977 ± 0.0251 |
| Test | Audio | Mild | -0.0006 ± 0.0003 | 0.0116 ± 0.0014 |
| Test | Audio | Medium | +0.0000 ± 0.0004 | 0.0207 ± 0.0025 |
| Test | Audio | Severe | +0.0041 ± 0.0018 | 0.0343 ± 0.0039 |
| Test | Visual | Mild | +0.0020 ± 0.0008 | 0.0327 ± 0.0040 |
| Test | Visual | Medium | +0.0026 ± 0.0033 | 0.0655 ± 0.0089 |
| Test | Visual | Severe | +0.0066 ± 0.0067 | 0.1050 ± 0.0167 |
| Validation | Text | Mild | +0.0372 ± 0.0046 | 0.1933 ± 0.0090 |
| Validation | Text | Medium | +0.0672 ± 0.0056 | 0.2954 ± 0.0108 |
| Validation | Text | Severe | +0.1183 ± 0.0057 | 0.4201 ± 0.0340 |
| Validation | Audio | Mild | +0.0005 ± 0.0008 | 0.0117 ± 0.0011 |
| Validation | Audio | Medium | +0.0001 ± 0.0012 | 0.0211 ± 0.0022 |
| Validation | Audio | Severe | +0.0018 ± 0.0019 | 0.0332 ± 0.0038 |
| Validation | Visual | Mild | -0.0016 ± 0.0009 | 0.0362 ± 0.0062 |
| Validation | Visual | Medium | -0.0020 ± 0.0035 | 0.0674 ± 0.0138 |
| Validation | Visual | Severe | +0.0001 ± 0.0079 | 0.1135 ± 0.0295 |

## Checks (all asserted by the run)

- C1: re-encoding the uncorrupted text reproduces the stored r_T, max |difference| 1.2e-05 (tolerance 1e-04).
- C2: uncorrupted audio and visual pooling reproduces the stored r_A and r_V (exact).
- C3: originals vs P09 frozen reference predictions, max |difference| 5.0e-08.
- C4: blocks nested; k = 0 only where T = 1. C5: non-target modalities unchanged (exact).
- Stored (7 decimals) vs in-memory predictions: max |difference| 5.0e-08. Every number above is computed from the stored file through `analysis.sensitivity.per_sample`.

No relationship between CS and any CMC is computed here. That is P25 (Table 9, Gate G5).

Per-sample predictions: `results/p24_controlled_corruption/predictions.csv` (sha256 `15df8013f174…`, 45600 rows; ids and predictions only; labels are never stored). Blocks: `results/p24_controlled_corruption/corruption_blocks.csv` (sha256 `f174addd5c6b…`). Figures: `figures/p24_controlled_corruption/degradation_curve.png`, `figures/p24_controlled_corruption/cs_distributions.png`
