# Supplementary S1 — Feature statistics

**Purpose:** Fixed T/A/V feature pipeline

**Filled by:** P03, P04 · **Source:** problem statement §6 Experiment 2

Values are copied from the owning prompt's `results/` output. Format: mean ± std (seeds) or estimate [95% CI]. Leave a cell as `—` if not applicable and explain below.

| **Modality** | **Dimension** | **Samples** | **Missing** | **Mean norm** | **Std norm** |
|--------------|---------------|-------------|-------------|---------------|--------------|
| Text         | 768           | 2,281       | 0           | 16.48         | 0.65         |
| Audio        | 33            | 2,281       | 0           | 331.38        | 81.95        |
| Visual       | 706           | 2,281       | 0           | 2,558.38      | 154.33       |

## Notes

- **Source** (P03, `features/FEATURE_SPEC.md`): the official MMSA CH-SIMS v1 features. Text features are
  bert-base-chinese last hidden states, with exact equality verified in P02. Audio is 33-d LibROSA at 22.05 kHz
  (log F0, 20 MFCC, 12 CQT). Visual is 709-d OpenFace 2.0.
- **Representation:** the mean over valid time steps (text tokens incl. [CLS]/[SEP]; audio and visual frames).
  Visual dimensions 288–290 are dropped by a training-split rule because they hold non-physical values
  (|value| > 10⁶) in 9.5% of samples, which leaves 706 dimensions.
- **Norm** = the L2 norm of the raw pooled representation, computed over all 2,281 samples before z-scoring. The
  models use per-dimension z-scores computed from the 1,367 training rows used (after exclusions). The visual norm
  is dominated by the landmark-coordinate dimensions, which are in pixels.
- **Missing** = a modality with no valid time step: none. 28 samples (train 14, valid 11, test 3) have degenerate
  visual sequences (≤ 2 distinct frames). They are flagged in `features/manifest.csv` but not counted as missing.
- **Descriptive quality checks** (P04, `results/p04_feature_quality/`, training statistics). Nothing was changed as
  a result.
  - **Text and audio** are well behaved: no strongly non-normal dimension, and no redundant pair (|r| > 0.95).
    Samples with any |z| > 5: text 0.8–1.1%, audio 0–0.2%.
  - **Visual** is highly redundant: 8 principal components give 90% of the variance, and 17,492 of 248,865 dimension
    pairs have |r| > 0.95, consistent with landmark coordinates. It is heavy-tailed: 282 dimensions have
    |skew| > 2, and 6.3–7.9% of samples have some |z| > 5.
  - **The 28 degenerate visual sequences** all lie in the outlying tail of the visual PCA.
  - **Validation and test resemble train:** no dimension in any modality has |standardized mean difference| > 0.2.
