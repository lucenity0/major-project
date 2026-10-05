# Table 3 — Conventional intervention artifacts

**Purpose:** Distribution and prediction shifts

**Filled by:** P10, P11, P12, P13 · **Source:** problem statement §6 Experiment 5

Values are copied from the owning prompt's `results/` output. Format: mean ± std (seeds) or estimate [95% CI]. Leave a cell as `—` if not applicable and explain below.

| **Intervention** | **Modality** | **Distribution Shift** | **Prediction Shift** | **MAE Change** |
|----|----|----|----|----|
| Zero | Text | MMD² 0.484 [0.480, 0.490]; k-NN +5.6 | 0.410 [0.385, 0.438] | +0.158 [+0.123, +0.194] |
| Zero | Audio | MMD² 1.453 [1.438, 1.470]; k-NN +9.3 | 0.442 [0.431, 0.453] | +0.090 [+0.056, +0.121] |
| Zero | Visual | MMD² 1.570 [1.550, 1.593]; k-NN +114.7 | 1.543 [1.517, 1.571] | +0.405 [+0.338, +0.472] |
| Mean | Text | MMD² 0.053 [0.052, 0.056]; k-NN -10.3 | 0.375 [0.349, 0.400] | +0.139 [+0.103, +0.173] |
| Mean | Audio | MMD² 0.062 [0.058, 0.067]; k-NN -1.3 | 0.062 [0.057, 0.066] | +0.007 [+0.000, +0.013] |
| Mean | Visual | MMD² 0.094 [0.085, 0.104]; k-NN -3.1 | 0.200 [0.185, 0.214] | +0.048 [+0.028, +0.070] |
| Noise | Text | MMD² 0.029 [0.030, 0.031]; k-NN +10.8 | 0.202 [0.187, 0.215] | +0.029 [+0.011, +0.049] |
| Noise | Audio | MMD² 0.034 [0.032, 0.037]; k-NN +2.4 | 0.049 [0.046, 0.052] | +0.009 [+0.004, +0.014] |
| Noise | Visual | MMD² 0.085 [0.083, 0.090]; k-NN +17.3 | 0.117 [0.108, 0.125] | +0.017 [+0.004, +0.028] |

## Notes

- **Definitions** (`distribution_preserving_counterfactual_msa/interventions/CONVENTIONAL_SPEC.md`, pre-registered):
  - Each intervention replaces the raw pooled representation of one modality on all 457 test rows. The frozen
    baseline (primary seed 0) is not retrained.
  - **Prediction shift** = mean |ŷ' − ŷ|.
  - **MAE change** = MAE(ŷ') − MAE(ŷ), using the MMSA MAE as in Table 2.
  - **Format:** estimate [95% bootstrap CI, 1,000 resamples].
  - **Noise rows** show the medium severity (s = 1.0 × training std).
  - **Distribution shift** is filled by P13.
- **Noise, all severities** (prediction shift, then MAE change, primary model):
  - text: mild 0.102 / +0.008; medium 0.202 / +0.029; severe 0.399 / +0.111
  - audio: mild 0.026 / -0.001; medium 0.049 / +0.009; severe 0.096 / +0.007
  - visual: mild 0.062 / +0.005; medium 0.117 / +0.017; severe 0.242 / +0.062
- **Distribution shift** (P13, pre-registered in `distribution_preserving_counterfactual_msa/analysis/SHIFT_METRICS.md`):
  - **MMD²:** unbiased MMD² with an RBF kernel in the training-normalized z-space, between the original and the
    intervened test representations. The bandwidth is the median training pairwise distance: text 38.68, audio 7.69,
    visual 26.71.
  - **k-NN:** the mean change in distance to the 5 nearest training representations.
  - **CI:** 95% paired bootstrap, 1,000 resamples.
  - **Reference (validation vs test, no intervention):** MMD² text -0.0002, audio +0.0001, visual -0.0000.
  - **Caveat:** for near-zero MMD² (the reference and mild noise), the bootstrap U-statistic is biased upward, so the
    percentile CI can lie above the point estimate. The pre-registered method was kept unchanged.
  - **Mean replacement:** its k-NN distance shift is negative, because the training mean lies closer to the
    training data than a typical sample. MMD still detects the collapse of all samples onto one point.
- These are prediction changes under intervention, not causal effects (SR4).
