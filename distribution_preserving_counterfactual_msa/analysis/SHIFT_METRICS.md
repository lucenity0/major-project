# Distribution-shift metrics (P13): pre-registered definitions

Committed before any distribution-shift statistic was computed. **P16 must reuse exactly these definitions**
(implemented in `analysis/shift.py`) when it compares the proposed intervention with zero, mean and noise. They do
not depend on any test result.

## What is compared

For each target modality m and each intervention condition, two sets of the modality's pooled representation are
compared over the same 457 test rows:
- **X** = the original representations
- **Y** = the intervened representations

Both are taken in the **z-scored space**: the frozen training-split normalization from `features/normalization_train.json`.

- **Why z-space:** distances there weigh every dimension on its training scale. In the raw space, the pixel-scale
  visual landmark coordinates would dominate.
- **What the interventions are:** the conventional conditions are zero masking, mean replacement, and noise at mild,
  medium and severe, as defined in `interventions/CONVENTIONAL_SPEC.md`. They are regenerated exactly, with the
  same RNG seeds as P12.

## Primary metric: MMD

- **Estimator:** the squared Maximum Mean Discrepancy with the unbiased U-statistic,
  MMD²_u = mean_{i≠j} k(x_i, x_j) + mean_{i≠j} k(y_i, y_j) − 2 · mean_{i,j} k(x_i, y_j).
- **Kernel:** Gaussian RBF, k(a, b) = exp(−‖a − b‖² / (2 σ_m²)).
- **Bandwidth:** σ_m is the median heuristic on the **training split only**: the median Euclidean distance over all
  pairs of the 1,367 usable training rows' z_m. It is fixed per modality before any test data is touched.
- **Reported:** MMD²_u with its 95% CI.

## Secondary metric: k-NN distance to the training data

- **Per sample:** d_5(v) = the mean Euclidean distance in z-space from v to its 5 nearest training rows (the 1,367
  usable training rows of z_m).
- **Reported:** the mean over test rows of d_5(y_i) − d_5(x_i), with its 95% CI. Positive values mean the intervention
  moved representations away from the training data.

Why this one: MMD measures a global change between distributions, while this measures how far each intervened
sample sits from naturally occurring data, which is the property the study cares about. No other distance is
reported (protocol: "only one additional complementary distance metric").

## Uncertainty

- **Bootstrap:** 1,000 paired resamples of the 457 test rows. The same resampled rows are used for X and Y.
- **CIs:** percentile 95% CIs for both metrics.
- **RNG:** `default_rng(derive_seed(0, "bootstrap", "P13"))`. For MMD²_u, the U-statistic is recomputed on each
  resample, treating repeated rows at different positions as distinct.

## Reference row (natural variation)

For scale, the same two metrics are also computed between the **validation** rows (X) and the **test** rows (Y),
with no intervention. This is the natural difference between two held-out samples of the data. The k-NN statistic
here is mean d_5(test) − mean d_5(valid).

## Interpretation

These metrics measure how far an intervention moves a representation from the data distribution. Lower shift does
**not** by itself show better attribution (protocol Prompt 13).

## Amendment (P14, committed before any shift of the proposed intervention was computed)

When an intervened representation is **identical to a training row**, as in the proposed counterfactual
replacement, which reuses training representations, that row is excluded from its own neighbour set when computing
d_5. The 5 nearest *other* training rows are used. Without this, a replacement would score distance 0 to itself.
That would measure membership in the training set, not typicality. Everything else is unchanged, and P13's numbers
are unaffected, because no conventional intervention reproduces a training row.

## Implementation note (P16, committed before any shift of the proposed intervention was computed)

The definitions above are unchanged. Only the implementation of the amendment was corrected.
- **The bug.** `TrainNeighbours.distance` recognised "the row itself" as a neighbour at distance exactly 0. The
  brute-force distances carry rounding error of about 1e-6, so a training row's distance to itself is usually not
  exactly 0. Checked on training rows only: exact 0 for just 15% (text), 61% (audio) and 8% (visual) of rows. Most
  replacements would therefore have counted themselves, which biases d_5 of the proposed intervention downwards.
- **The fix.** The caller now passes which training row each replacement is (`own_row`), and that row is left out
  by identity.
  - An original that merely duplicates a training row is not a replacement, so its plain 5 nearest rows are used.
    This affects 11 validation and 4 test rows, which are exact copies of a training row in some modality.
- **P13 is unaffected.** All P13 inputs (validation and test originals, zero, mean, all noise levels) give
  bit-identical d_5 values under the old and the new code. The old rule never triggered on them.
