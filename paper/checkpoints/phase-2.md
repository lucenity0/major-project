# Supervisor checkpoint — after Phase 2

**Evidence required (protocol):** "Evidence that conventional interventions can create measurable distribution shift."

**Status: the evidence is present and strong.**

Every intervention was applied to one modality of the raw pooled representation, on all 457 test rows. The frozen
baseline's primary seed was used, with no retraining. Shift is measured in the training-normalized z-space with the
pre-registered metrics (`distribution_preserving_counterfactual_msa/analysis/SHIFT_METRICS.md`, `56cb6e2`):
- MMD²: unbiased, RBF kernel with a training-median bandwidth
- k-NN: the change in mean distance to the 5 nearest training rows

Both have 95% paired bootstrap CIs.

## Evidence

| Modality | Intervention | MMD² [95% CI] | k-NN distance shift | Prediction shift | MAE change |
|---|---|---|---|---|---|
| Text | **Zero** | **0.484** [0.480, 0.490] | +5.6 | 0.410 | +0.158 |
| Text | Mean | 0.053 [0.052, 0.056] | −10.3 | 0.375 | +0.139 |
| Text | Noise mild / medium / severe | 0.001 / 0.029 / 0.245 | +3.0 / +10.8 / +32.6 | 0.10 / 0.20 / 0.40 | +0.008 / +0.029 / +0.111 |
| Audio | **Zero** | **1.453** [1.438, 1.470] | +9.3 | 0.442 | +0.090 |
| Audio | Mean | 0.062 [0.058, 0.067] | −1.3 | 0.062 | +0.007 |
| Audio | Noise mild / medium / severe | 0.001 / 0.034 / 0.260 | +0.7 / +2.4 / +6.9 | 0.03 / 0.05 / 0.10 | −0.001 / +0.009 / +0.007 |
| Visual | **Zero** | **1.570** [1.550, 1.593] | **+114.7** | **1.543** | **+0.405** |
| Visual | Mean | 0.094 [0.085, 0.104] | −3.1 | 0.200 | +0.048 |
| Visual | Noise mild / medium / severe | 0.006 / 0.085 / 0.422 | +6.1 / +17.3 / +42.5 | 0.06 / 0.12 / 0.24 | +0.005 / +0.017 / +0.062 |
| *Reference: valid vs test* | none | ≈ 0 (−0.0002 to +0.0001) | −0.1 to +0.1 | — | — |

Sources:
- `distribution_preserving_counterfactual_msa/results/p13_distribution_shift/report.md`
- the P10–P12 results
- `paper/tables/table_03_conventional_intervention_artifacts.md`
- figure `figures/p13_distribution_shift/mmd_by_intervention.png`

## What the evidence shows (descriptive, SR4)

1. **Zero masking creates the largest shift for every modality.** Its MMD² is 0.48–1.57, against about 0 for natural
   validation/test variation. For visual, the zero vector lies about 115 z-units farther from any training sample
   than real samples do, and predictions move by 1.54 on a [−1, 1] scale.
2. **Noise shift grows steadily with severity.** Severe noise produces shift comparable to or larger than mean
   replacement.
3. **Mean replacement collapses every sample onto one central point.** MMD detects this (0.05–0.09). The k-NN metric
   does not: the mean lies closer to the training data than a typical sample does. The two pre-registered metrics are
   genuinely complementary.
4. **The apparent modality importance depends on the intervention.**
   - Audio's MAE change is +0.090 under zero masking but +0.007 under mean replacement.
   - Visual's is +0.405 against +0.048.
   - This motivates the study's question. Whether it is caused by distribution shift is tested later (P16–P25), not
     claimed here.

## Gate outcomes so far

| Gate | Prompt | Outcome |
|---|---|---|
| SR1 alignment | P02 | FAIL under pre-registered criteria → resolved by supervisor decision (#3) |
| — (no gate in Phase 2) | P10–P13 | — |

## Negative or unexpected results

- **Bootstrap bias near zero.** For near-zero MMD² (the reference and mild noise), the pre-registered bootstrap of the
  U-statistic is biased upward, and the 95% CI lies slightly above the point estimate. The definition was not
  changed. P16 uses the identical method, so comparisons stay like-for-like.
- **Seed instability.** Zero-masking effects are unstable across the 5 frozen seeds: the visual prediction shift is
  0.77 ± 0.45. Mean replacement is stable.
- **Small noise effects.** Noise rarely changes the MAE significantly at mild severity.

## Open concerns

- **Visual distances.** Visual distances are dominated by a few directions (P04: 8 principal components give 90% of
  the variance). The 28 degenerate visual samples sit in the original test set as well.
- **Choosing P16's comparison point.** P16 compares the proposed intervention against these numbers. A
  noise-severity reference for the decision gate G1 must be fixed in `analysis/GATE_CRITERIA.md` before P16's
  results exist.

## Decisions needed from the supervisor

None blocking.
