# P13 — Measure distribution shift: report

Definitions pre-registered in `analysis/SHIFT_METRICS.md`; space: z-scored pooled representation (frozen training normalisation); 457 test rows; 1000 paired bootstrap resamples. Run `logs/p13_distribution_shift/shift_20261005T165909Z_seed0`, commit `26a15e19fbff`. Lower shift does not by itself show better attribution.

| Modality | Intervention | MMD² [95% CI] | k-NN distance shift [95% CI] | d₅ original → intervened | Prediction shift | MAE change |
|---|---|---|---|---|---|---|
| text | valid vs test (reference) | -0.0002 [0.0010, 0.0023] | -0.117 [-0.561, +0.314] | 30.08 → 29.96 | — | — |
| audio | valid vs test (reference) | 0.0001 [0.0004, 0.0043] | -0.048 [-0.155, +0.056] | 4.14 → 4.09 | — | — |
| visual | valid vs test (reference) | -0.0000 [0.0001, 0.0051] | +0.106 [-0.259, +0.525] | 11.58 → 11.69 | — | — |
| text | zero (zero) | 0.4836 [0.4800, 0.4896] | +5.641 [+5.341, +5.960] | 29.96 → 35.60 | 0.410 | +0.158 |
| text | mean (train_mean) | 0.0530 [0.0515, 0.0564] | -10.327 [-10.627, -10.009] | 29.96 → 19.64 | 0.375 | +0.139 |
| text | noise (mild) | 0.0006 [0.0008, 0.0010] | +3.003 [+2.960, +3.047] | 29.96 → 32.97 | 0.102 | +0.008 |
| text | noise (medium) | 0.0294 [0.0297, 0.0310] | +10.761 [+10.663, +10.864] | 29.96 → 40.72 | 0.202 | +0.029 |
| text | noise (severe) | 0.2453 [0.2442, 0.2515] | +32.614 [+32.432, +32.825] | 29.96 → 62.58 | 0.399 | +0.111 |
| audio | zero (zero) | 1.4531 [1.4377, 1.4703] | +9.276 [+9.204, +9.350] | 4.09 → 13.37 | 0.442 | +0.090 |
| audio | mean (train_mean) | 0.0615 [0.0584, 0.0669] | -1.315 [-1.387, -1.241] | 4.09 → 2.78 | 0.062 | +0.007 |
| audio | noise (mild) | 0.0011 [0.0010, 0.0017] | +0.692 [+0.659, +0.725] | 4.09 → 4.79 | 0.026 | -0.001 |
| audio | noise (medium) | 0.0339 [0.0323, 0.0374] | +2.390 [+2.324, +2.462] | 4.09 → 6.48 | 0.049 | +0.009 |
| audio | noise (severe) | 0.2596 [0.2523, 0.2722] | +6.931 [+6.796, +7.076] | 4.09 → 11.02 | 0.096 | +0.007 |
| visual | zero (zero) | 1.5703 [1.5496, 1.5929] | +114.661 [+114.387, +114.931] | 11.69 → 126.35 | 1.543 | +0.405 |
| visual | mean (train_mean) | 0.0935 [0.0849, 0.1045] | -3.112 [-3.386, -2.843] | 11.69 → 8.57 | 0.200 | +0.048 |
| visual | noise (mild) | 0.0060 [0.0061, 0.0069] | +6.076 [+5.985, +6.188] | 11.69 → 17.76 | 0.062 | +0.005 |
| visual | noise (medium) | 0.0852 [0.0833, 0.0904] | +17.315 [+17.141, +17.497] | 11.69 → 29.00 | 0.117 | +0.017 |
| visual | noise (severe) | 0.4219 [0.4085, 0.4409] | +42.502 [+42.245, +42.751] | 11.69 → 54.19 | 0.242 | +0.062 |

Bandwidths (median pairwise training distance, z-space): text 38.679, audio 7.693, visual 26.710.

Figure: `figures/p13_distribution_shift/mmd_by_intervention.png`
