# P17 — Test semantic minimality: report

Gate and reporting rules in `analysis/GATE_CRITERIA.md (G2; P17 reporting; candidate-reuse sensitivity)`. Labels: CH-SIMS regression_labels_T/A/V in [-1, 1], semantic supervision (SR5), not causal ground truth. 457 test rows; 1000 paired bootstrap resamples (derive_seed(0, 'bootstrap', 'P17')). Run `logs/p17_semantic_minimality/semantic_20261103T164056Z_seed0`, commit `b685b7505df6`. Target change and non-target drift are reported separately; no composite.

**Gate G2: PASS.** 15 of 15 pre-registered conditions hold; 0 are significant in the opposite direction. Under supervisor decision 3 (#16) G2 is recorded, not blocking.

## Table 5 — target change and non-target drift (mean |Δ label| [95% CI])

| Intervention | Target change ↑ | Text drift ↓ | Audio drift ↓ | Visual drift ↓ |
|---|---|---|---|---|
| Text CF | 1.100 [1.053, 1.147] | — | 0.558 [0.524, 0.594] | 0.490 [0.455, 0.526] |
| Audio CF | 0.820 [0.770, 0.866] | 0.402 [0.369, 0.434] | — | 0.553 [0.515, 0.594] |
| Visual CF | 1.149 [1.097, 1.202] | 0.378 [0.347, 0.409] | 0.571 [0.536, 0.606] | — |
| *Text: random training (reference)* | 0.698 [0.653, 0.744] | — | 0.709 [0.664, 0.758] | 0.783 [0.727, 0.842] |
| *Audio: random training (reference)* | 0.747 [0.699, 0.795] | 0.738 [0.689, 0.786] | — | 0.811 [0.754, 0.870] |
| *Visual: random training (reference)* | 0.832 [0.776, 0.890] | 0.702 [0.656, 0.749] | 0.732 [0.683, 0.780] | — |

Zero, mean and noise: not applicable. They substitute no natural sample, so the intervened representation has no CH-SIMS annotation.

## Gate G2 conditions (paired differences)

| Target | Cond. | Paired difference | Estimate [95% CI] | Result | Needed | Holds |
|---|---|---|---|---|---|---|
| text | (a) | target change (text) − random's | +0.402 [+0.338, +0.465] | higher | higher | yes |
| text | (b) | drift (audio) − random's | -0.151 [-0.201, -0.100] | lower | lower | yes |
| text | (b) | drift (visual) − random's | -0.293 [-0.355, -0.228] | lower | lower | yes |
| text | (c) | target change (text) − drift (audio) | +0.542 [+0.489, +0.589] | higher | higher | yes |
| text | (c) | target change (text) − drift (visual) | +0.610 [+0.552, +0.668] | higher | higher | yes |
| audio | (a) | target change (audio) − random's | +0.073 [+0.002, +0.143] | higher | higher | yes |
| audio | (b) | drift (text) − random's | -0.336 [-0.389, -0.282] | lower | lower | yes |
| audio | (b) | drift (visual) − random's | -0.259 [-0.326, -0.194] | lower | lower | yes |
| audio | (c) | target change (audio) − drift (text) | +0.418 [+0.366, +0.469] | higher | higher | yes |
| audio | (c) | target change (audio) − drift (visual) | +0.267 [+0.216, +0.319] | higher | higher | yes |
| visual | (a) | target change (visual) − random's | +0.318 [+0.243, +0.390] | higher | higher | yes |
| visual | (b) | drift (text) − random's | -0.325 [-0.374, -0.270] | lower | lower | yes |
| visual | (b) | drift (audio) − random's | -0.161 [-0.213, -0.107] | lower | lower | yes |
| visual | (c) | target change (visual) − drift (text) | +0.772 [+0.714, +0.831] | higher | higher | yes |
| visual | (c) | target change (visual) − drift (audio) | +0.578 [+0.525, +0.632] | higher | higher | yes |

## Sign-flip rate of the target label (descriptive)

sign(l_m(c)) ≠ sign(l_m(x)), P14's definition; an original labelled 0 counts as flipped whenever l_m(c) ≠ 0.

| Target | Replacement | Flip rate [95% CI] | Originals labelled 0 | Flip rate, originals ≠ 0 [95% CI] |
|---|---|---|---:|---|
| text | Proposed | 0.915 [0.888, 0.941] | 103 | 0.890 [0.857, 0.923] (n = 354) |
| text | Random training (reference) | 0.632 [0.586, 0.678] | 103 | 0.571 [0.518, 0.622] (n = 354) |
| audio | Proposed | 0.678 [0.635, 0.720] | 79 | 0.611 [0.560, 0.659] (n = 378) |
| audio | Random training (reference) | 0.624 [0.580, 0.670] | 79 | 0.585 [0.535, 0.636] (n = 378) |
| visual | Proposed | 0.814 [0.779, 0.847] | 66 | 0.783 [0.742, 0.820] (n = 391) |
| visual | Random training (reference) | 0.608 [0.560, 0.650] | 66 | 0.570 [0.519, 0.616] (n = 391) |

## Validation reference (point estimates; validation chose ε in P14, so it is not held out)

| Target | Replacement | Rows | Target change | Text drift | Audio drift | Visual drift | Flip rate |
|---|---|---:|---:|---:|---:|---:|---:|
| text | Proposed | 455 | 1.053 | — | 0.564 | 0.542 | 0.857 |
| text | Random training (reference) | 455 | 0.702 | — | 0.689 | 0.819 | 0.648 |
| audio | Proposed | 455 | 0.815 | 0.408 | — | 0.576 | 0.666 |
| audio | Random training (reference) | 455 | 0.706 | 0.695 | — | 0.825 | 0.615 |
| visual | Proposed | 455 | 1.144 | 0.386 | 0.568 | — | 0.780 |
| visual | Random training (reference) | 455 | 0.804 | 0.709 | 0.708 | — | 0.593 |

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

## Reuse sensitivity analysis (descriptive; does not change G2)

Test originals whose candidate is highly reused are excluded; candidates are not re-selected. Rows kept: text 409 of 457, audio 410 of 457, visual 421 of 457.

| Intervention | Target change ↑ | Text drift ↓ | Audio drift ↓ | Visual drift ↓ |
|---|---|---|---|---|
| Text CF | 1.094 [1.044, 1.145] | — | 0.562 [0.522, 0.600] | 0.503 [0.464, 0.541] |
| Audio CF | 0.781 [0.736, 0.830] | 0.396 [0.363, 0.432] | — | 0.563 [0.520, 0.607] |
| Visual CF | 1.143 [1.088, 1.197] | 0.380 [0.350, 0.412] | 0.576 [0.538, 0.613] | — |
| *Text: random training (reference)* | 0.704 [0.654, 0.752] | — | 0.718 [0.669, 0.769] | 0.805 [0.746, 0.866] |
| *Audio: random training (reference)* | 0.761 [0.711, 0.813] | 0.758 [0.706, 0.810] | — | 0.824 [0.762, 0.881] |
| *Visual: random training (reference)* | 0.833 [0.779, 0.889] | 0.695 [0.646, 0.743] | 0.730 [0.679, 0.780] | — |

| Target | Cond. | Paired difference | Estimate [95% CI] | Result | Needed | Holds |
|---|---|---|---|---|---|---|
| text | (a) | target change (text) − random's | +0.390 [+0.329, +0.458] | higher | higher | yes |
| text | (b) | drift (audio) − random's | -0.156 [-0.211, -0.097] | lower | lower | yes |
| text | (b) | drift (visual) − random's | -0.302 [-0.366, -0.233] | lower | lower | yes |
| text | (c) | target change (text) − drift (audio) | +0.532 [+0.477, +0.586] | higher | higher | yes |
| text | (c) | target change (text) − drift (visual) | +0.591 [+0.534, +0.649] | higher | higher | yes |
| audio | (a) | target change (audio) − random's | +0.020 [-0.050, +0.091] | not significant | higher | no |
| audio | (b) | drift (text) − random's | -0.361 [-0.419, -0.303] | lower | lower | yes |
| audio | (b) | drift (visual) − random's | -0.261 [-0.331, -0.194] | lower | lower | yes |
| audio | (c) | target change (audio) − drift (text) | +0.385 [+0.334, +0.440] | higher | higher | yes |
| audio | (c) | target change (audio) − drift (visual) | +0.218 [+0.168, +0.268] | higher | higher | yes |
| visual | (a) | target change (visual) − random's | +0.310 [+0.237, +0.386] | higher | higher | yes |
| visual | (b) | drift (text) − random's | -0.314 [-0.365, -0.261] | lower | lower | yes |
| visual | (b) | drift (audio) − random's | -0.154 [-0.209, -0.098] | lower | lower | yes |
| visual | (c) | target change (visual) − drift (text) | +0.763 [+0.703, +0.822] | higher | higher | yes |
| visual | (c) | target change (visual) − drift (audio) | +0.567 [+0.510, +0.621] | higher | higher | yes |

Descriptive only: on the kept rows the G2 rule would read NEEDS-JUDGEMENT (14 of 15 hold, 0 opposite). G2 is judged on the main analysis only.

Figures: `figures/p17_semantic_minimality/f4_target_change_vs_drift.png`
