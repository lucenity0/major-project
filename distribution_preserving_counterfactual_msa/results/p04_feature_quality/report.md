# P04 — Check feature quality: report

Descriptive checks of the frozen P03 features (run `logs/p04_feature_quality/quality_20261005T160313Z_seed0`, commit `31e77211f5a3`). Nothing here changes preprocessing or any later choice; test-split numbers are reported only.

## Summary

| Modality | Dim | Rows (train/valid/test) | Missing | Degenerate visual | PCA dims for 90% var | Redundant pairs (|r|>0.95) | Non-normal dims (|skew|>2 or kurt>7) |
|---|---:|---|---:|---|---:|---|---|
| text | 768 | 1367/455/457 | 0 | — | 229 | 0 of 294,528 | 0 skew / 0 kurt |
| audio | 33 | 1367/455/457 | 0 | — | 19 | 0 of 528 | 0 skew / 0 kurt |
| visual | 706 | 1367/455/457 | 0 | 14/11/3 | 8 | 17492 of 248,865 | 282 skew / 326 kurt |

## Outliers (z with training statistics)

| Modality | Split | Samples with any |z| > 5 | Share of values |z| > 5 | Median max |z| | Largest |z| |
|---|---|---:|---:|---:|---:|
| text | train | 11 (0.8%) | 0.002% | 3.19 | 7.0 |
| text | valid | 5 (1.1%) | 0.001% | 3.15 | 5.5 |
| text | test | 5 (1.1%) | 0.007% | 3.20 | 6.9 |
| audio | train | 2 (0.1%) | 0.004% | 2.14 | 7.1 |
| audio | valid | 0 (0.0%) | 0.000% | 2.16 | 4.8 |
| audio | test | 1 (0.2%) | 0.007% | 2.19 | 5.7 |
| visual | train | 99 (7.2%) | 0.575% | 2.67 | 10.5 |
| visual | valid | 36 (7.9%) | 1.180% | 2.76 | 14.4 |
| visual | test | 29 (6.3%) | 0.355% | 2.75 | 14.3 |

The 10 most extreme samples per modality are listed in `outliers.csv` (descriptive; nothing is removed).

## Split comparability (per-dimension standardized mean difference vs train)

| Modality | Valid: median / max |SMD| | Valid dims > 0.2 | Test: median / max |SMD| | Test dims > 0.2 |
|---|---|---:|---|---:|
| text | 0.033 / 0.162 | 0 | 0.034 / 0.183 | 0 |
| audio | 0.050 / 0.173 | 0 | 0.045 / 0.125 | 0 |
| visual | 0.055 / 0.174 | 0 | 0.054 / 0.166 | 0 |

## Norm of the z-scored representation

| Modality | Train | Valid | Test |
|---|---|---|---|
| text | 27.43 ± 3.97 | 27.56 ± 3.81 | 27.68 ± 4.06 |
| audio | 5.56 ± 1.46 | 5.61 ± 1.52 | 5.51 ± 1.39 |
| visual | 21.95 ± 14.99 | 23.52 ± 19.26 | 21.14 ± 12.38 |

## Figures

- `figures/p04_feature_quality/pca_by_split.png`
- `figures/p04_feature_quality/max_abs_z_by_split.png`
- `figures/p04_feature_quality/split_smd.png`
