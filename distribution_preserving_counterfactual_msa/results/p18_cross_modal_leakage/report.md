# P18 — Test cross-modal leakage: report

Gate and reporting rules in `analysis/GATE_CRITERIA.md (G3; P18 reporting; candidate-reuse sensitivity)`. Space: z-scored pooled representation (frozen training normalisation). 457 test rows; 1000 paired bootstrap resamples (derive_seed(0, 'bootstrap', 'P18')). Run `logs/p18_cross_modal_leakage/leakage_20261103T174205Z_seed0`, commit `b3037718de42`. Labels: CH-SIMS regression_labels_T/A/V in [-1, 1], semantic supervision (SR5), not causal ground truth; training labels fit the probes, nothing else reads a label.

**Gate G3: FAIL.** 3 of 6 pre-registered conditions hold; 2 are significant in the opposite direction (visual->text, visual->audio). Under supervisor decision 3 (#16) G3 is recorded, not blocking.

## Frozen probes (training rows only; alpha by validation MSE)

`results/p18_cross_modal_leakage/leakage_probes.json` (sha256 `ac9740e7c493…`). ridge z_m -> l_k, fitted on the 1,367 usable training rows, alpha by validation MSE over [0.1, 1.0, 10.0, 100.0, 1000.0, 10000.0]; own-modality probes identical to P14's selection probes.

| Probe z_m → l_k | Alpha | Validation MSE | Validation Pearson r | Used for |
|---|---:|---:|---:|---|
| text->text | 1000 | 0.1934 | +0.703 | probe target change (descriptive) |
| text->audio | 1000 | 0.2926 | +0.540 | leakage (G3) |
| text->visual | 10000 | 0.4426 | +0.475 | leakage (G3) |
| audio->text | 10000 | 0.3834 | +0.070 | leakage (G3) |
| audio->audio | 1000 | 0.4076 | +0.094 | probe target change (descriptive) |
| audio->visual | 100 | 0.5416 | +0.171 | leakage (G3) |
| visual->text | 1000 | 0.3643 | +0.234 | leakage (G3) |
| visual->audio | 1000 | 0.3336 | +0.441 | leakage (G3) |
| visual->visual | 100 | 0.3902 | +0.548 | probe target change (descriptive) |

## Table 6 — probe target change and cross-modal leakage (mean |Δ probe prediction| [95% CI])

| Intervention | Target change (own probe) | Text leakage ↓ | Audio leakage ↓ | Visual leakage ↓ |
|---|---|---|---|---|
| Text CF | 0.671 [0.636, 0.705] | — | 0.434 [0.409, 0.461] | 0.265 [0.248, 0.283] |
| Audio CF | 0.059 [0.054, 0.064] | 0.016 [0.015, 0.017] | — | 0.144 [0.132, 0.155] |
| Visual CF | 0.580 [0.541, 0.621] | 0.193 [0.180, 0.207] | 0.305 [0.283, 0.328] | — |
| *Text: random training (reference)* | 0.524 [0.487, 0.561] | — | 0.441 [0.410, 0.471] | 0.294 [0.275, 0.313] |
| *Audio: random training (reference)* | 0.077 [0.071, 0.082] | 0.023 [0.021, 0.024] | — | 0.192 [0.178, 0.206] |
| *Visual: random training (reference)* | 0.486 [0.454, 0.520] | 0.174 [0.162, 0.185] | 0.266 [0.246, 0.286] | — |
| *Text: zero* | 0.402 [0.379, 0.426] | — | 0.335 [0.314, 0.358] | 0.218 [0.205, 0.232] |
| *Audio: zero* | 0.182 [0.176, 0.188] | 0.020 [0.019, 0.021] | — | 0.927 [0.911, 0.943] |
| *Visual: zero* | 0.459 [0.424, 0.493] | 0.124 [0.116, 0.133] | 0.421 [0.398, 0.442] | — |
| *Text: mean* | 0.374 [0.350, 0.400] | — | 0.299 [0.278, 0.322] | 0.198 [0.185, 0.212] |
| *Audio: mean* | 0.055 [0.051, 0.059] | 0.017 [0.016, 0.018] | — | 0.135 [0.125, 0.146] |
| *Visual: mean* | 0.334 [0.309, 0.360] | 0.118 [0.110, 0.127] | 0.187 [0.173, 0.201] | — |
| *Text: noise (medium)* | 0.161 [0.149, 0.172] | — | 0.165 [0.153, 0.176] | 0.063 [0.059, 0.067] |
| *Audio: noise (medium)* | 0.063 [0.058, 0.067] | 0.013 [0.012, 0.013] | — | 0.201 [0.187, 0.216] |
| *Visual: noise (medium)* | 0.373 [0.347, 0.398] | 0.095 [0.089, 0.102] | 0.135 [0.125, 0.144] | — |

Target change uses the own-modality probe (= the P14 selection probe), so for the proposed intervention it is partly circular; the label-based target change is Table 5 (P17).

## Gate G3 conditions (paired differences, proposed − random)

| Target m | Leakage into k | Proposed − random [95% CI] | Result | Needed | Holds |
|---|---|---|---|---|---|
| text | audio | -0.006 [-0.039, +0.025] | not significant | lower | no |
| text | visual | -0.029 [-0.051, -0.007] | lower | lower | yes |
| audio | text | -0.007 [-0.009, -0.005] | lower | lower | yes |
| audio | visual | -0.048 [-0.063, -0.034] | lower | lower | yes |
| visual | text | +0.020 [+0.006, +0.034] | higher | lower | **no (opposite)** |
| visual | audio | +0.040 [+0.015, +0.064] | higher | lower | **no (opposite)** |

## Proposed − conventional leakage (descriptive; not part of G3)

| Target m | Leakage into k | − zero | − mean | − noise (medium) |
|---|---|---|---|---|
| text | audio | +0.099 [+0.076, +0.121] higher | +0.135 [+0.115, +0.155] higher | +0.270 [+0.241, +0.300] higher |
| text | visual | +0.047 [+0.030, +0.064] higher | +0.067 [+0.052, +0.082] higher | +0.202 [+0.184, +0.220] higher |
| audio | text | -0.004 [-0.006, -0.003] lower | -0.001 [-0.002, +0.000] not significant | +0.003 [+0.002, +0.005] higher |
| audio | visual | -0.783 [-0.805, -0.760] lower | +0.009 [-0.000, +0.018] not significant | -0.057 [-0.076, -0.039] lower |
| visual | text | +0.069 [+0.059, +0.080] higher | +0.075 [+0.064, +0.086] higher | +0.098 [+0.083, +0.113] higher |
| visual | audio | -0.116 [-0.141, -0.088] lower | +0.119 [+0.102, +0.136] higher | +0.171 [+0.147, +0.195] higher |

## All noise severities (descriptive)

| Intervention | Target change (own probe) | Text leakage ↓ | Audio leakage ↓ | Visual leakage ↓ |
|---|---|---|---|---|
| *Text: noise (mild)* | 0.086 [0.081, 0.092] | — | 0.082 [0.077, 0.088] | 0.029 [0.027, 0.031] |
| *Audio: noise (mild)* | 0.035 [0.033, 0.038] | 0.007 [0.007, 0.008] | — | 0.110 [0.103, 0.117] |
| *Visual: noise (mild)* | 0.184 [0.171, 0.196] | 0.049 [0.046, 0.053] | 0.069 [0.064, 0.074] | — |
| *Text: noise (medium)* | 0.161 [0.149, 0.172] | — | 0.165 [0.153, 0.176] | 0.063 [0.059, 0.067] |
| *Audio: noise (medium)* | 0.063 [0.058, 0.067] | 0.013 [0.012, 0.013] | — | 0.201 [0.187, 0.216] |
| *Visual: noise (medium)* | 0.373 [0.347, 0.398] | 0.095 [0.089, 0.102] | 0.135 [0.125, 0.144] | — |
| *Text: noise (severe)* | 0.336 [0.313, 0.359] | — | 0.316 [0.293, 0.338] | 0.123 [0.115, 0.131] |
| *Audio: noise (severe)* | 0.140 [0.131, 0.150] | 0.026 [0.025, 0.028] | — | 0.442 [0.413, 0.471] |
| *Visual: noise (severe)* | 0.677 [0.627, 0.727] | 0.191 [0.178, 0.205] | 0.267 [0.249, 0.286] | — |

## Validation reference (point estimates; validation chose ε in P14 and the probes' alpha here, so it is not held out)

| Target | Replacement | Rows | Target change (own probe) | Text leakage | Audio leakage | Visual leakage |
|---|---|---:|---:|---:|---:|---:|
| text | Proposed | 455 | 0.665 | — | 0.439 | 0.268 |
| text | Random training (reference) | 455 | 0.492 | — | 0.438 | 0.288 |
| audio | Proposed | 455 | 0.060 | 0.017 | — | 0.149 |
| audio | Random training (reference) | 455 | 0.071 | 0.022 | — | 0.171 |
| visual | Proposed | 455 | 0.595 | 0.197 | 0.311 | — |
| visual | Random training (reference) | 455 | 0.452 | 0.160 | 0.255 | — |

## Candidate reuse (per modality and split)

Cut-off τ (pre-registered in P16 from train/valid only): audio 0.06657, text 0.02857, visual 0.01978.

| Modality | Split | Originals | Distinct candidates | Max reuse | Reuse p50 / p90 / p99 | Top-1 / 5 / 10 share | Served by reuse 1 / 2–5 / 6–10 / 11–20 / >20 | Excluded by τ |
|---|---|---:|---:|---:|---|---|---|---:|
| text | train | 1367 | 235 | 51 | 3 / 14.6 / 39.3 | 0.037 / 0.154 / 0.252 | 0.05 / 0.22 / 0.21 / 0.22 / 0.30 | 0.102 |
| text | valid | 455 | 174 | 25 | 2 / 5.0 / 13.5 | 0.055 / 0.160 / 0.253 | 0.18 / 0.50 / 0.21 / 0.06 / 0.05 | 0.088 |
| text | test | 457 | 156 | 18 | 2 / 6.0 / 14.9 | 0.039 / 0.160 / 0.276 | 0.16 / 0.45 / 0.16 / 0.23 / 0.00 | 0.105 |
| audio | train | 1367 | 197 | 127 | 2 / 16.4 / 80.4 | 0.093 / 0.306 / 0.445 | 0.06 / 0.13 / 0.13 / 0.17 / 0.51 | 0.093 |
| audio | valid | 455 | 118 | 31 | 2 / 10.0 / 28.3 | 0.068 / 0.257 / 0.391 | 0.12 / 0.27 / 0.20 / 0.23 / 0.19 | 0.068 |
| audio | test | 457 | 118 | 47 | 2 / 8.3 / 25.7 | 0.103 / 0.287 / 0.438 | 0.13 / 0.26 / 0.19 / 0.20 / 0.21 | 0.103 |
| visual | train | 1367 | 245 | 45 | 3 / 14.0 / 30.0 | 0.033 / 0.129 / 0.214 | 0.04 / 0.25 / 0.21 / 0.30 / 0.20 | 0.109 |
| visual | valid | 455 | 163 | 14 | 2 / 6.0 / 9.8 | 0.031 / 0.114 / 0.200 | 0.13 / 0.56 / 0.26 / 0.05 / 0.00 | 0.055 |
| visual | test | 457 | 164 | 14 | 2 / 6.0 / 11.0 | 0.031 / 0.118 / 0.206 | 0.14 / 0.54 / 0.23 / 0.08 / 0.00 | 0.079 |

## Reuse sensitivity analysis (descriptive; does not change G3)

Test originals whose candidate is highly reused are excluded; candidates are not re-selected. Rows kept: text 409 of 457, audio 410 of 457, visual 421 of 457.

| Intervention | Target change (own probe) | Text leakage ↓ | Audio leakage ↓ | Visual leakage ↓ |
|---|---|---|---|---|
| Text CF | 0.701 [0.666, 0.738] | — | 0.453 [0.424, 0.482] | 0.278 [0.260, 0.296] |
| Audio CF | 0.061 [0.056, 0.066] | 0.016 [0.015, 0.017] | — | 0.146 [0.134, 0.157] |
| Visual CF | 0.592 [0.554, 0.631] | 0.196 [0.182, 0.210] | 0.306 [0.284, 0.328] | — |
| *Text: random training (reference)* | 0.529 [0.491, 0.569] | — | 0.452 [0.422, 0.485] | 0.302 [0.281, 0.323] |
| *Audio: random training (reference)* | 0.078 [0.072, 0.084] | 0.023 [0.022, 0.025] | — | 0.197 [0.184, 0.213] |
| *Visual: random training (reference)* | 0.480 [0.445, 0.515] | 0.174 [0.161, 0.186] | 0.263 [0.244, 0.283] | — |

| Target m | Leakage into k | Proposed − random [95% CI] | Result | Needed | Holds |
|---|---|---|---|---|---|
| text | audio | +0.001 [-0.036, +0.038] | not significant | lower | no |
| text | visual | -0.024 [-0.048, +0.002] | not significant | lower | no |
| audio | text | -0.007 [-0.009, -0.006] | lower | lower | yes |
| audio | visual | -0.051 [-0.067, -0.037] | lower | lower | yes |
| visual | text | +0.022 [+0.008, +0.037] | higher | lower | **no (opposite)** |
| visual | audio | +0.043 [+0.020, +0.067] | higher | lower | **no (opposite)** |

Descriptive only: on the kept rows the G3 rule would read FAIL (2 of 6 hold, 2 opposite). G3 is judged on the main analysis only.

Figures: `figures/p18_cross_modal_leakage/leakage_by_condition.png`
