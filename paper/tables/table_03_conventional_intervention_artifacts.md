# Table 3 — Conventional intervention artifacts

**Purpose:** Distribution and prediction shifts

**Filled by:** P10, P11, P12, P13 · **Source:** problem statement §6 Experiment 5

Values are copied from the owning prompt's `results/` output. Format: mean ± std (seeds) or estimate [95% CI]. Leave a cell as `—` if not applicable and explain below.

| **Intervention** | **Modality** | **Distribution Shift** | **Prediction Shift** | **MAE Change** |
|----|----|----|----|----|
| Zero | Text | (P13) | 0.410 [0.385, 0.438] | +0.158 [+0.123, +0.194] |
| Zero | Audio | (P13) | 0.442 [0.431, 0.453] | +0.090 [+0.056, +0.121] |
| Zero | Visual | (P13) | 1.543 [1.517, 1.571] | +0.405 [+0.338, +0.472] |
| Mean | Text | (P13) | 0.375 [0.349, 0.400] | +0.139 [+0.103, +0.173] |
| Mean | Audio | (P13) | 0.062 [0.057, 0.066] | +0.007 [+0.000, +0.013] |
| Mean | Visual | (P13) | 0.200 [0.185, 0.214] | +0.048 [+0.028, +0.070] |
| Noise | Text | (P13) | 0.202 [0.187, 0.215] | +0.029 [+0.011, +0.049] |
| Noise | Audio | (P13) | 0.049 [0.046, 0.052] | +0.009 [+0.004, +0.014] |
| Noise | Visual | (P13) | 0.117 [0.108, 0.125] | +0.017 [+0.004, +0.028] |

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
- These are prediction changes under intervention, not causal effects (SR4).
