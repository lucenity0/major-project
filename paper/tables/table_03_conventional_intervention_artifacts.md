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
| Noise | Text |  |  |  |
| Noise | Audio |  |  |  |
| Noise | Visual |  |  |  |

## Notes

- **Definitions** (`distribution_preserving_counterfactual_msa/interventions/CONVENTIONAL_SPEC.md`, pre-registered):
  - Each intervention replaces the raw pooled representation of one modality on all 457 test rows. The frozen
    baseline (primary seed 0) is not retrained.
  - **Prediction shift** = mean |ŷ' − ŷ|.
  - **MAE change** = MAE(ŷ') − MAE(ŷ), using the MMSA MAE as in Table 2.
  - **Format:** estimate [95% bootstrap CI, 1,000 resamples].
  - **Noise rows** show the medium severity (s = 1.0 × training std).
  - **Distribution shift** is filled by P13.
- These are prediction changes under intervention, not causal effects (SR4).
