# P16 — Compare intervention distribution shift: report

Metrics frozen in `analysis/SHIFT_METRICS.md` (P13); gate and reuse rules in `analysis/GATE_CRITERIA.md (G1; candidate-reuse sensitivity)`. Space: z-scored pooled representation (frozen training normalisation). 457 test rows; 1000 paired bootstrap resamples (derive_seed(0, 'bootstrap', 'P16')). Run `logs/p16_compare_distribution_shift/shift_20261102T073702Z_seed0`, commit `f93418aee092`. Lower shift does not by itself show better attribution.

**Gate G1: PASS.** 9 of the 9 primary paired MMD² differences (proposed − zero/mean/noise-medium) are significantly < 0 and 0 are significantly > 0; the secondary k-NN condition (holds).

## MMD² [95% CI] (primary)

| Intervention | Text | Audio | Visual |
|---|---|---|---|
| Zero | 0.4836 [0.4793, 0.4896] | 1.4531 [1.4366, 1.4709] | 1.5703 [1.5490, 1.5916] |
| Mean | 0.0530 [0.0516, 0.0565] | 0.0615 [0.0578, 0.0671] | 0.0935 [0.0848, 0.1046] |
| Noise (mild) | 0.0006 [0.0008, 0.0010] | 0.0011 [0.0010, 0.0017] | 0.0060 [0.0061, 0.0069] |
| Noise (medium) | 0.0294 [0.0297, 0.0309] | 0.0339 [0.0324, 0.0372] | 0.0852 [0.0831, 0.0901] |
| Noise (severe) | 0.2453 [0.2437, 0.2514] | 0.2596 [0.2517, 0.2720] | 0.4219 [0.4080, 0.4402] |
| Proposed | 0.0089 [0.0085, 0.0125] | 0.0115 [0.0099, 0.0158] | 0.0021 [0.0014, 0.0065] |
| Random training (reference) | 0.0005 [0.0015, 0.0031] | -0.0006 [0.0000, 0.0031] | -0.0004 [-0.0001, 0.0048] |
| Valid vs test (P13 reference) | -0.0002 [0.0010, 0.0023] | 0.0001 [0.0004, 0.0043] | -0.0000 [0.0001, 0.0051] |

## k-NN distance shift [95% CI] (secondary; mean d₅(intervened) − d₅(original), z-units)

| Intervention | Text | Audio | Visual |
|---|---|---|---|
| Zero | 5.641 [5.313, 5.953] | 9.276 [9.195, 9.351] | 114.661 [114.374, 114.947] |
| Mean | -10.327 [-10.656, -10.016] | -1.315 [-1.397, -1.241] | -3.112 [-3.400, -2.826] |
| Noise (mild) | 3.003 [2.956, 3.048] | 0.692 [0.662, 0.726] | 6.076 [5.975, 6.187] |
| Noise (medium) | 10.761 [10.658, 10.864] | 2.390 [2.322, 2.459] | 17.315 [17.142, 17.494] |
| Noise (severe) | 32.614 [32.408, 32.820] | 6.931 [6.790, 7.074] | 42.502 [42.245, 42.759] |
| Proposed | -1.731 [-2.038, -1.392] | -0.237 [-0.320, -0.162] | -0.595 [-0.954, -0.255] |
| Random training (reference) | -0.142 [-0.556, 0.300] | -0.008 [-0.126, 0.095] | 0.143 [-0.268, 0.581] |
| Valid vs test (P13 reference) | -0.117 [-0.561, 0.314] | -0.048 [-0.155, 0.056] | 0.106 [-0.259, 0.525] |

## Paired differences, proposed − conventional (Gate G1)

| Modality | Versus | Δ MMD² [95% CI] | Result | Δ k-NN shift [95% CI] | Result | Secondary in G1 |
|---|---|---|---|---|---|---|
| text | Zero | -0.4747 [-0.4791, -0.4688] | lower | -7.372 [-7.620, -7.099] | lower | yes |
| text | Mean | -0.0441 [-0.0464, -0.0406] | lower | +8.596 [+8.349, +8.869] | higher | no (by construction) |
| text | Noise (medium) | -0.0205 [-0.0220, -0.0178] | lower | -12.492 [-12.766, -12.207] | lower | yes |
| audio | Zero | -1.4416 [-1.4592, -1.4235] | lower | -9.513 [-9.558, -9.468] | lower | yes |
| audio | Mean | -0.0500 [-0.0545, -0.0451] | lower | +1.078 [+1.034, +1.124] | higher | no (by construction) |
| audio | Noise (medium) | -0.0224 [-0.0260, -0.0180] | lower | -2.627 [-2.709, -2.546] | lower | yes |
| visual | Zero | -1.5682 [-1.5890, -1.5449] | lower | -115.256 [-115.494, -115.014] | lower | yes |
| visual | Mean | -0.0914 [-0.1007, -0.0826] | lower | +2.517 [+2.280, +2.759] | higher | no (by construction) |
| visual | Noise (medium) | -0.0831 [-0.0879, -0.0784] | lower | -17.910 [-18.184, -17.654] | lower | yes |

## Candidate reuse (per modality and split)

Cut-off τ (pre-registered from train/valid only): audio 0.06657, text 0.02857, visual 0.01978.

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

## Reuse sensitivity analysis (descriptive; does not change G1)

Test originals whose candidate is highly reused are excluded; candidates are not re-selected. Rows kept: text 409 of 457, audio 410 of 457, visual 421 of 457.

| Intervention | Text MMD² | Audio MMD² | Visual MMD² |
|---|---|---|---|
| Zero | 0.4804 [0.4761, 0.4870] | 1.4393 [1.4212, 1.4589] | 1.5616 [1.5408, 1.5844] |
| Mean | 0.0537 [0.0521, 0.0573] | 0.0653 [0.0609, 0.0719] | 0.0985 [0.0894, 0.1106] |
| Noise (medium) | 0.0291 [0.0294, 0.0308] | 0.0329 [0.0312, 0.0365] | 0.0836 [0.0818, 0.0888] |
| Proposed | 0.0075 [0.0074, 0.0111] | 0.0089 [0.0077, 0.0128] | 0.0014 [0.0010, 0.0051] |
| Random training (reference) | 0.0006 [0.0016, 0.0036] | -0.0005 [0.0001, 0.0036] | -0.0001 [-0.0001, 0.0061] |

| Modality | Versus | Δ MMD² [95% CI] | Result | Δ k-NN shift [95% CI] | Result |
|---|---|---|---|---|---|
| text | Zero | -0.4730 [-0.4778, -0.4666] | lower | -7.254 [-7.525, -6.987] | lower |
| text | Mean | -0.0462 [-0.0483, -0.0428] | lower | +8.714 [+8.444, +8.982] | higher |
| text | Noise (medium) | -0.0216 [-0.0228, -0.0189] | lower | -12.388 [-12.686, -12.107] | lower |
| audio | Zero | -1.4304 [-1.4496, -1.4096] | lower | -9.486 [-9.540, -9.436] | lower |
| audio | Mean | -0.0564 [-0.0609, -0.0510] | lower | +1.106 [+1.051, +1.156] | higher |
| audio | Noise (medium) | -0.0239 [-0.0277, -0.0197] | lower | -2.639 [-2.725, -2.545] | lower |
| visual | Zero | -1.5601 [-1.5821, -1.5373] | lower | -115.025 [-115.251, -114.790] | lower |
| visual | Mean | -0.0971 [-0.1068, -0.0870] | lower | +2.748 [+2.523, +2.984] | higher |
| visual | Noise (medium) | -0.0822 [-0.0869, -0.0777] | lower | -17.723 [-17.985, -17.473] | lower |

Descriptive only: on the kept rows the G1 rule would read PASS (9 of 9 lower, 0 higher). G1 is judged on the main analysis only.

Bandwidths (P13): text 38.679, audio 7.693, visual 26.710. Proposed/random rows whose training row has an identical twin in the training set (kept as a neighbour): text 1/1, audio 0/1, visual 0/4.

Figures: `figures/p16_compare_distribution_shift/f2_original_vs_intervened.png`, `figures/p16_compare_distribution_shift/f3_distribution_shift_comparison.png`
