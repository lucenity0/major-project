# External validation on CMU-MOSEI (P28): specification

Written on 2026-11-04 at the start of P28, before any MOSEI model was trained and before any MOSEI intervention,
prediction or statistic was computed. It is committed and pushed in its own commit, together with the Gate G6
criterion (`analysis/GATE_CRITERIA.md`, section "G6 (P28)"), before the results it governs. Under SR3 nothing below is
changed after any MOSEI result is observed, and nothing is tuned on the MOSEI test split (the prompt: "Do not retune
the method using test results from CMU-MOSEI").

The CH-SIMS method, thresholds and specification files are frozen and are applied unchanged: `features/FEATURE_SPEC.md`,
`interventions/CONVENTIONAL_SPEC.md`, `interventions/CANDIDATE_SPEC.md`, `analysis/SHIFT_METRICS.md`,
`analysis/CMC_SPEC.md`, `analysis/STABILITY_SPEC.md`, `analysis/WCG_SPEC.md`, `corruption/CORRUPTION_SPEC.md`, and the
G1, G4 and G5 rules in `analysis/GATE_CRITERIA.md`. This file says only how they are applied to MOSEI, and where MOSEI
forces a documented substitution.

## 0. What was already known

- **CH-SIMS (P01–P27):** every CH-SIMS result. G1 PASS (P16), G2 and G3 recorded (P17, P18), G4 PASS (P20), G5 FAIL
  (P25; RQ4 claim narrowed, supervisor decision 7 on #26). Table 10's CH-SIMS cells are copied from P23 and P25.
- **MOSEI:** only the release audit (`experiments/p28_mosei_audit.py`, `results/p28_external_mosei/audit.json`), which
  computes no model, intervention or result:
  - provenance: `unaligned_50.pkl` matches the SHA-256 published in the MMSA README
  - identity: label.csv and the pkl agree on all 22,856 ids, splits, labels and transcripts. Splits: train 16,326,
    valid 1,871, test 4,659. The splits are **video-disjoint**: 2,249 / 300 / 676 source videos, none shared.
  - format: text = bert-base-uncased token features (768-d, ≤ 50 tokens), audio = COVAREP (74-d, ≤ 500 frames),
    visual = Facet (35-d, ≤ 500 frames), with `*_lengths`. No non-finite value and no |value| > 1e6 in any valid step
    of any split.
  - training rows only: the pinned `google-bert/bert-base-uncased` (revision `86b5e09`) reproduces the stored text
    features of 20 random training rows (cosine 1.000000, pooled max |difference| 2.6e-6)
  - **visual lengths:** in 98.7–99.8% of rows the released `vision_lengths` equals the position of the first all-zero
    (failed face tracking) Facet frame. In 18.5% / 18.7% / 19.3% of train / valid / test rows, non-zero frames follow
    that point, and the released length keeps a median of 29% / 34% / 26% of those rows' non-zero frames. Audio
    lengths have no such issue.
  - raw clips: Raw.zip holds one mp4 per sample, and every id has its clip. Durations are read by ffprobe
    (`experiments/p28_clip_durations.py`, P01's call) into `clip_manifest.csv`; they are a nuisance measure, not a result
- **Decisions taken by Saanvi on 2026-11-04, before any of the above was computed** (recorded in the P28 log):
  1. MOSEI has no unimodal labels: the multimodal label M is used as every modality's attribute (section 5).
  2. MOSEI labels are divided by 3 so that they lie in [−1, 1] like CH-SIMS (section 1).
  3. The baseline, gating and attention models are trained on MOSEI with the frozen grid protocol, selected on MOSEI
     validation (section 3).
  4. Gate G6 is judged by the G1 rule and the G4 rule on MOSEI (GATE_CRITERIA, G6).
  5. Visual is pooled over the first `vision_lengths` frames, exactly as FEATURE_SPEC §2 says and as the release
     defines its valid steps, despite the length quirk above (section 2). This decision was taken after the audit
     and before any MOSEI model or result.

## 1. Data, splits and labels

- **Release:** CMU-MOSEI as released by MMSA (`config.yaml → datasets.cmu_mosei`): `Processed/unaligned_50.pkl`,
  `label.csv`, `Raw.zip`. Read-only; never modified, filtered or re-split. Raw data and features are never committed.
- **Splits:** the official MMSA train / valid / test splits. **No exclusions** (no MOSEI alignment audit was asked for;
  the identity audit found no error). If the identity audit had found an error, SR1 would stop the prompt.
- **Label:** y = M / 3, where M ∈ [−3, 3] is `regression_labels`. Every loss, clip, threshold and metric of the frozen
  specifications then applies unchanged: L(y, ŷ) = |clip(ŷ, −1, 1) − clip(y, −1, 1)|, δ = ε = 0.4, Acc-2 classes
  [−1, 0] vs (0, 1] (the study's CH-SIMS convention, not the MOSEI-literature convention). MAE is also reported × 3, on
  the native scale.
- **Labels are never stored** in the repository. Predictions files hold ids and predictions only.

## 2. Features (FEATURE_SPEC applied unchanged)

- r_m = the mean over the valid steps, pooled in float64 and stored as float32: text over the attention-mask tokens
  ([CLS] and [SEP] included), audio over the first `audio_lengths` frames, visual over the first `vision_lengths`
  frames. Nothing is re-extracted.
- **Visual lengths as released (decision 5).** The released `vision_lengths` stops at the first failed-tracking frame
  (section 0). The frozen rule is kept: for about 19% of MOSEI samples the visual representation, and the visual
  occlusion (section 10), use a truncated prefix of the clip's Facet frames. This is a property of the release that
  every MMSA model shares. It is reported as a caveat on MOSEI's visual results and is not "repaired".
- **Drop rule (§3):** dimensions with a non-finite value or |value| > 1e6 in any valid training frame are dropped. The
  rule is evaluated for every modality (on CH-SIMS it fired only for visual). The audit found no such value, so it is
  expected to drop nothing.
- **Missing modality (§4):** 0 valid steps → r_m = the training mean, `missing_m` = 1. `visual_degenerate` (≤ 2 distinct
  frames with length > 2) is flagged as on CH-SIMS.
- **Normalization (§5):** per-dimension z-score with the MOSEI training mean and std (std < 1e-8 → 1).
- **Bandwidth (SHIFT_METRICS):** σ_m = the median Euclidean distance over all pairs of training rows' z_m.
- **Stored:** `features/mosei/` (arrays git-ignored; manifest, normalization, bandwidth and SHA-256 committed).

## 3. Models (trained on MOSEI with the frozen protocol)

The frozen CH-SIMS models cannot read MOSEI features (different dimensions and language), so the three model families
are trained on MOSEI, with no change to their architecture or training protocol:

| Family | Architecture | Protocol |
|---|---|---|
| Concatenation baseline | `models/mlp.py`: [z_T; z_A; z_V] → Linear(H) → ReLU → Dropout(p) → Linear(1) (P08) | `config.yaml → baseline`, `baseline_training.train_one` |
| Gating | `models/gating.py` (P21, `GATING_SPEC.md`) | same |
| Attention | `models/attention.py` (P22, `ATTENTION_SPEC.md`) | same |

- L1 loss on y, Adam, batch 32, ≤ 200 epochs, early stopping on validation MAE with patience 20, best epoch restored.
- Grid H ∈ {64, 128, 256} × p ∈ {0.0, 0.3} × lr ∈ {1e-3, 1e-4}, seeds 0–4. The configuration with the lowest mean
  **MOSEI validation** MAE is selected (grid order breaks ties). Test inputs are built only after selection, and test
  is evaluated once.
- **Primary model = seed 0.** The selected seed models are saved with their SHA-256 and are never retrained in P28.
  The concatenation baseline is P28's frozen model for every intervention, CMC, stability and corruption analysis. The
  gating and attention models are used only for WCG (section 9).

## 4. Conventional interventions (CONVENTIONAL_SPEC unchanged)

Zero (r_m → 0), mean (r_m → the MOSEI training mean, which equals the normalization mean), Gaussian noise
r_m + ε, ε_d ~ N(0, (s · σ_{m,d})²) with the MOSEI training std and s = 0.5 / 1.0 / 2.0. Noise RNG
`default_rng(derive_seed(0, "P12", modality, severity))`, drawn for the MOSEI test rows in manifest order. One
modality at a time; the other two unchanged. **Noise = medium** in every table and gate rule.

## 5. Proposed intervention (CANDIDATE_SPEC unchanged, one substitution)

- **The substitution (decision 1).** CANDIDATE_SPEC uses CH-SIMS unimodal labels l_T, l_A, l_V of the training
  candidates and probe estimates ŝ_T, ŝ_A, ŝ_V of the original. MOSEI has no unimodal labels. On MOSEI,
  **l_T = l_A = l_V = y (the multimodal label)** for the candidates, and each probe p_m is a ridge regression from z_m
  to y, fitted on the training rows with alpha by validation MSE over {0.1, 1, 10, 100, 1000, 10000}
  (`interventions.counterfactual.fit_probe`, unchanged). ŝ_m(x) = p_m(z_m(x)). The original's own label is never read.
- **Everything else is unchanged:** `interventions.counterfactual.CandidateSelector` with δ = 0.4, ε = 0.4; H1 pool =
  MOSEI training rows, not x, not an identical duplicate of z_m(x); H2 y(c) · d ≥ δ with d = −sign(ŝ_m(x)) (+1 if 0);
  H3 token-count ratio (text) or clip-duration ratio (audio, visual; duration from ffprobe) in [0.5, 2], and a visual
  candidate is not `visual_degenerate`; H4 |y(c) − ŝ_k(x)| ≤ ε for both k ≠ m; stages S1–S5; nearest eligible
  candidate in z_m-space, ties to the lowest row; weak match when d > σ_m; matching score exp(−d² / 2σ_m²).
- **Consequences known before any result, stated now:**
  - **H4 under the substitution.** H2 puts y(c) on the side opposite to ŝ_m(x), and H4 asks y(c) to be within ε of
    ŝ_k(x). Both now concern the same label, so H4 can hold only where the non-target probes and the target probe
    disagree. Many originals are therefore expected to fall back to S4 (H4 dropped). The stage mix is reported.
  - **Same-video context never applies.** The MOSEI splits are video-disjoint, so S1 and S3 are always empty for
    validation and test originals, and selection runs S2 → S4 → S5.
  - The intervention on MOSEI changes the candidate's **multimodal** sentiment on the opposite side of the target
    modality's estimate. It is the frozen rule with M in place of the missing unimodal annotations, not a MOSEI-specific
    redesign. Semantic minimality and leakage (P17/P18, RQ2) are not part of P28 and are not computed.
- **Originals:** the validation and test rows. Training originals are not needed: P28 runs no reuse cut-off and no
  G2/G3. If a test original has no candidate, it is logged and excluded from every comparison for that modality.
- **Random training replacement (§7):** uniform from the same pool, excluding x and its duplicates, RNG
  `default_rng(derive_seed(0, "P14-random", modality))`, drawn over all MOSEI rows in manifest order (as specified).
  Reported as a reference, not the method.

## 6. Distribution shift (SHIFT_METRICS unchanged) — rule R1 of G6

- Per modality, X = original test z_m, Y = intervened z_m (MOSEI training normalization). MMD²_u with the RBF kernel
  and σ_m; secondary: mean d_5(y) − d_5(x) to the training rows, with the P14 own-row amendment (P16 implementation).
- **Conditions:** zero, mean, noise mild / medium / severe, proposed, random.
- **Comparisons and G1 rule:** `experiments/p16_compare_distribution_shift.comparisons` and `g1_outcome`, unchanged.
- **Reference row:** validation vs test, no intervention (MMD²_u for sets of different sizes; k-NN unpaired).
- Implementation note: the bootstrap draws of MMD²_u are computed from the resample counts
  (`analysis.external.mmd2_draws`). It gives the same U-statistic as the frozen indexed version
  (`tests/test_external.py`), and the indexed version is infeasible at n = 4,659.

## 7. CMC (CMC_SPEC unchanged)

CMC_m(x) = L(y, ŷ_CF,m) − L(y, ŷ) on every MOSEI test row, for every condition, for the 5 concatenation seed models;
C_m = |CMC_m| / Σ_k |CMC_k| (undefined when the sum is 0). Primary model with CIs, plus 5-seed mean ± std. Paired
differences proposed − zero / mean / noise-medium / random are descriptive.

## 8. Attribution stability (STABILITY_SPEC unchanged) — rule R2 of G6

Per row, the ranking of (|CMC_T|, |CMC_A|, |CMC_V|); per row, the mean pairwise ranking agreement (PA) over the 10
pairs of the 5 MOSEI concatenation seed models; S_I = the mean over rows. **G4 rule** (`analysis.stability.g4`,
unchanged): Δ_I = PA_proposed − PA_I for I ∈ {zero, mean, noise-medium}; PASS if all three are significantly > 0 and
the CI of PA_proposed lies entirely above 0.5. Spearman and Kendall versions, proposed − random and the population
reference are reported alongside.

## 9. Weight–Contribution Gap (WCG_SPEC, primary comparison only)

For the MOSEI gating and attention models: w = the weights on the original test sample; C = the model's **own**
normalized CMC (WCG_SPEC's primary comparison); WCG = (1/3) Σ_m |w_m − C_m|; Spearman, Kendall and PA of w against
|CMC|; the uniform-weight reference. Primary model (seed 0) with CIs, plus 5-seed mean ± std. **Not computed on
MOSEI:** the unpaired reference (it needs n × n = 21.7 million row pairs per statistic) and the secondary
frozen-baseline block. WCG is an agreement diagnostic, not evidence of causal faithfulness.

## 10. Controlled corruption (CORRUPTION_SPEC unchanged)

Temporal occlusion of a contiguous block of p = 0.25 / 0.50 / 0.75 of the valid steps;
k = min(T − 1, ⌊pT + 0.5⌋); s = ⌊u(T − k + 1)⌋; one u per row and modality from
`derive_seed(0, "P24", "occlusion", modality)` over all MOSEI manifest rows; nested blocks.
- **Text** is re-encoded by the pinned `google-bert/bert-base-uncased` (revision
  `86b5e0934494bd15c9632b12f734a8a67f723594`), the release's English text encoder (verified on training rows, section
  0). CPU, float32, one sequence at a time; [CLS] and [SEP] kept; mean over all positions. This replaces
  bert-base-chinese, the CH-SIMS release encoder.
- **Audio / visual:** the mean over the remaining frames.
- Rows: validation and test. Models: the 5 concatenation seeds. CS_m(x) = L(y, ŷ_corr,m) − L(y, ŷ).
- Checks C1–C5 as in CORRUPTION_SPEC §5 (C1 tolerance 1e-4; C3 = the originals reproduce the stored test predictions).

## 11. CMC against corruption sensitivity (the G5 rule, reported; not part of G6)

ρ(I, s) = Spearman between CMC_m(x; I) and CS_m(x; s) over the 3 × 4,659 pooled (row, modality) pairs, with the
cluster bootstrap by row (`analysis.behavioral`, unchanged); ρ_m within modality; Kendall alongside. The G5 rule
(`analysis.behavioral.g5`) is recomputed on MOSEI and reported. It does not enter G6 (decision 4).

## 12. Uncertainty

- **One bootstrap matrix** of 1,000 × 4,659 test-row indices, `numpy_rng(derive_seed(0, "bootstrap", "P28"))`, shared
  by every test-row quantity (shift, CMC, stability, WCG, CMC–CS correlations), so every difference is paired. The
  cluster bootstrap of section 11 uses the same matrix (each resampled row brings its three pairs). Validation
  references use `derive_seed(0, "bootstrap", "P28", "valid")`.
- 95% percentile intervals. "Significantly higher / lower" = the CI lies entirely above / below 0.

## 13. Table 10 cells (fixed now)

- **WCG:** WCG_SPEC's primary statistic, the mean WCG over test rows of the primary model's weights against its own C
  [95% CI], given as gating · attention. CH-SIMS from P23, MOSEI from P28.
- **CMC–Corruption ρ:** the pooled Spearman ρ(I, medium) [95% CI], the reference severity. CH-SIMS from P25. Mild and
  severe are in `report.md`.
- Rows: Zero, Mean, Noise (medium), Proposed; the random replacement goes below as a reference row.

## 14. Not done in P28

- No retraining, tuning or redefinition after any MOSEI test result; no threshold chosen on MOSEI test.
- No semantic minimality or leakage (RQ2; no MOSEI unimodal labels); no candidate-reuse sensitivity analysis; no
  MOSEI manual inspection (optional per #29; supplementary only, and not done).
- No causal language (SR4): counterfactual contribution estimates and agreement diagnostics only.
