# Weight–Contribution Gap (P23): definitions

Written on 2026-11-04 at the start of P23, before any P23 prediction or statistic was computed. It is committed and
pushed in its own commit before the results it governs. Under SR3 neither the interventions nor these definitions are
changed after results are observed. P23 has no decision gate, so everything below is reporting: an **agreement
diagnostic** between learned modality weights and counterfactual contribution estimates. A low WCG is not evidence of
causal faithfulness (Prompt 23, SR4).

## 0. What was already known

- **From P19/P20** (frozen baseline): mean raw CMC and mean normalized contribution C_m per intervention and modality
  (Table 7), and their seed stability (Table 8, G4 PASS). The set-level order of the frozen baseline's mean C_m is
  T > V > A for every intervention except zero masking (V > T > A).
- **From P21** (gating model): the per-sample weights w_m on the validation and test rows. Mean test w_m is about 1/3
  for every modality, normalised entropy 0.921. A post-hoc diagnostic found that much of the per-row pattern is
  already present at the gate's initialisation.
- **From P22** (attention model): mean test α_m is 0.363 / 0.283 / 0.354 (T / A / V), normalised entropy 0.970, and
  every weight lies in [0.12, 0.69]. The pattern was learned in training (pre-registered check). Attention and gating
  pick the same top-weight modality on about half of the test rows.
- **Not computed before:** no gating- or attention-model prediction on any intervened input, so no CMC of either
  model. No comparison of any learned weight with any C_m (frozen baseline's or own), at any level.
- **The choice of CMC was made before any computation.** P21 and P22 left open which CMC the weights are compared
  with. On 2026-11-04, before anything in this file was computed, Saanvi (after consulting a teammate) chose option
  (A): **each model's own CMC as the primary comparison**, with the frozen baseline's P19 CMC as a secondary block.

## 1. Models, rows and weights

- **Models:** the gating model (P21, `models.gating.GatingModel`) and the attention model (P22,
  `models.attention.AttentionModel`). All 5 seed models of each, loaded with their checksums asserted. They are never
  retrained. **Primary model = seed 0**, the study default. Inference runs on CPU in float32 (raw pooled r_m → frozen
  training-split z-score → model).
- **Rows:** the 457 usable CH-SIMS test rows, the rows of P19. There is no validation analysis. P19 has no validation
  CMC, and P23 chooses nothing, so no selection split is needed.
- **Learned importance w_m(x):** the weight the model assigns to modality m on the **original** test sample x. These
  are the gate weights w_m (P21) and the attention weights α_m (P22, written w_m here). Per sample, w_m ∈ (0, 1) and
  w_T + w_A + w_V = 1. The weights recomputed by the loader must equal P21's and P22's saved `weights.csv` (check 2,
  §9). Weights the model assigns to an intervened input are not used.

## 2. Counterfactual contribution estimates (primary: each model's own CMC)

- **Interventions, unchanged (SR3):** zero, mean (P11 training means), noise mild / medium / severe (P12 RNG seeds),
  the proposed P14 candidate and the random training replacement (reference). They are built with the same functions,
  files and checksums as P19 (`interventions/conventional.py`, `results/p11_mean_replacement/train_means.json`,
  `results/p14_candidate_replacements/candidates.csv`). One modality's raw pooled r_m is replaced at a time and the
  other two are unchanged. The inputs do not depend on the model.
- **Own-model CMC:** for model family M ∈ {gating, attention}, seed s, intervention I and target modality m:
  **CMC_m(x) = L(y, ŷ_CF,m) − L(y, ŷ)**, where ŷ is model (M, s)'s prediction on the original x and ŷ_CF,m its
  prediction on the intervened input. L is P19's clipped absolute error and y the multimodal label M
  (`analysis/CMC_SPEC.md` §1). Positive = the replacement increased the error. The estimate is a counterfactual
  contribution estimate, not a causal effect.
- **Normalized contribution: C_m(x) = |CMC_m(x)| / Σ_k |CMC_k(x)|**, per row within one intervention, exactly P19's
  normalization (`analysis.cmc.normalized`). C_m is undefined (NaN) when all three CMC are 0.
- **Pairing:** seed s's weights are compared with seed s's own CMC, the same trained model. No cross-seed pairing.
- **Single source of numbers:** the predictions are written to `predictions.csv` (ids and predictions only, no
  labels), and every number is recomputed from that stored file through `analysis.cmc.per_sample`, as in P19/P20.

## 3. How w_m and C_m are made comparable (the normalization the prompt asks to document)

- Both are already **per-sample compositions on the same simplex**: three non-negative values that sum to 1.
  - w_m is a softmax output and sums to 1 by construction.
  - C_m is P19's |CMC_m| / Σ_k |CMC_k|: scale-free, non-negative, sums to 1.
- **No further rescaling, sharpening, temperature or rank transform is applied** to either. Any such choice would be a
  free parameter chosen after the weights are known.
- **Known scale difference (from P21/P22).** The learned weights stay close to 1/3. C_m can range from 0 to 1, and
  P19 found mean C_A ≈ 0.10–0.25. WCG, which compares values, therefore also measures this difference in spread. The
  ranking statistics (§4) are invariant to any order-preserving transform within a row, so they are not affected by
  it. Both are reported, and §5 adds references that separate the scale effect from the per-sample agreement.
- **The ranking of C_m** is the ranking of |CMC_m|, the P20 attribution ranking (`analysis/STABILITY_SPEC.md` §2).

## 4. Per-row comparison statistics

For a test row x, a model (M, s) and an intervention I, let w = (w_T, w_A, w_V) and C = (C_T, C_A, C_V):

| Statistic | Definition | Range | Reference |
|---|---|---|---|
| **WCG** | (1/3) Σ_m \|w_m − C_m\| (Prompt 23) | [0, 2/3] | lower = closer; §5 |
| **Spearman ρ** | Pearson correlation of the average ranks of w and of (\|CMC_T\|, \|CMC_A\|, \|CMC_V\|) | [−1, 1] | chance 0 |
| **Kendall τ_b** | as in STABILITY_SPEC §3 | [−1, 1] | chance 0 |
| **Pairwise ranking agreement PA** | share of the modality pairs (T, A), (T, V), (A, V) ordered the same way; a tie agrees only with a tie | {0, 1/3, 2/3, 1} | chance 0.5 |

- The three ranking statistics are `analysis.stability.agreement`, P20's implementation, tested against scipy.
- **Exclusions:** WCG is undefined where C is undefined. The ranking statistics are undefined where either ranking is
  undefined (all three entries equal; STABILITY_SPEC §2). Excluded rows are counted and reported.
- **Per intervention:** the mean over the included rows. Headline: the primary model with its 95% bootstrap CI (§8).
  Alongside: the 5-seed mean ± std (ddof = 1) of the per-model means.
- **Conditions:**
  - Supplementary S3: zero, mean, noise (medium) and proposed
  - reference row: the random training replacement
  - report only: noise mild and severe

## 5. References for reading WCG and PA (descriptive)

- **Uniform-weight reference** (WCG only): WCG_u(x) = (1/3) Σ_m |1/3 − C_m(x)|. This is the WCG a model would get by
  weighting the three modalities equally on every sample. It is reported with the paired difference WCG − WCG_u.
  - CI entirely below 0: the learned weights are closer to C than equal weights are.
  - Otherwise: the per-sample variation of the weights adds nothing to closeness over equal weights.
- **Unpaired reference** (all four statistics): the mean of the statistic between the weights of row i and the C of
  row j over all n × n row pairs (i, j), including i = j, where it is defined. It is the expected value when weights
  and contributions are paired at random, keeping both marginal distributions. It plays the role of P20's
  population-ranking reference. It is reported with the paired difference statistic − reference.
  - For WCG, a difference below 0 means the per-sample pairing brings w and C closer than the marginals alone do.
  - For ρ, τ_b and PA, a difference above 0 means the same.
  - It is recomputed on every bootstrap resample as Σ_ij b_i b_j q_ij / Σ_ij b_i b_j over the defined pairs, where b
    are the resample's row counts.
- **Chance levels** for the ranking statistics: ρ = 0, τ_b = 0, PA = 0.5 (STABILITY_SPEC §3).

## 6. Comparisons across interventions (descriptive, paired)

- For each model family and each of WCG, ρ, τ_b and PA: **proposed − zero, proposed − mean, proposed − noise
  (medium) and proposed − random**, primary model, paired bootstrap CI. "Significantly higher / lower" means the CI
  lies entirely above / below 0.
- **Interpretation rule, fixed now:** closer agreement with a model's learned weights is **not** evidence that an
  intervention gives a more valid attribution. Learned weights are not ground truth: P21 found the gate's pattern
  largely inherited from its initialisation, and P22 found that the two architectures disagree about the top-weight
  modality on half of the rows. These differences describe which intervention's contribution profile resembles the
  model's allocation of its fused representation. They are not H3 evidence and not a gate.

## 7. Further descriptive analyses

1. **Own-model CMC summary.** Mean raw CMC_m and mean C_m per model family, intervention and modality: primary model
   [95% CI], plus the 5-seed mean ± std. It is reported as context for §4, in the shape of Table 7. It is not a new
   paper table.
2. **Sample-level correlation per modality.** Spearman ρ and Kendall τ_b across the test rows between w_m(x) and
   C_m(x), per modality and intervention (rows with C undefined excluded). The question is whether samples on which
   the model weights m more also have a larger normalized contribution of m. This is the across-sample reading of
   "Spearman and Kendall correlation" in Experiment 12, while §4 is the per-sample modality-ranking reading. Primary
   model with a bootstrap CI (correlations recomputed on every resample); 5-seed mean ± std.
3. **Set-level ranking.** The ranking of the three modalities by mean w_m, and by mean C_m (own CMC) per
   intervention, primary model and each seed model, listed side by side.
4. **Secondary comparison: the frozen baseline's CMC (answer A).** The §4 statistics and the §5 references, with C_m
   taken from P19's frozen baseline (`analysis.cmc.load`, SHA-256 of P19's `predictions.csv` asserted) instead of the
   model's own CMC.
   - Pairing: weights of model seed s against frozen seed s. The pairing is by seed number only, because the models
     are different, as in P22's gating–attention comparison.
   - Reported: the primary pair (seed 0 against seed 0) with CIs, and the 5 same-seed pairs as mean ± std.
5. **Own CMC against the frozen baseline's CMC.** Per-row PA between the ranking of the model's own |CMC| and the
   frozen baseline's |CMC|, per intervention, primary seeds (seed 0 against seed 0) with CI. It tells how far the
   primary and secondary comparisons can differ.

## 8. Uncertainty

- **Bootstrap:** one matrix of 1,000 × 457 test-row indices from `derive_seed(0, "bootstrap", "P23")`, shared by every
  quantity, model and condition, so every difference is paired. 95% percentile intervals. Within a resample, each mean
  is taken over that quantity's included rows.
- **What the CI covers:** resampling the test rows with the models held fixed. The 5-seed mean ± std is reported for
  the variation over trained models.
- Effect sizes are reported as the differences themselves, in the statistic's units. No p-values.

## 9. Checks (asserted; the run stops if one fails)

1. **The intervened inputs are P19's:** the 5 frozen baseline models run on P23's intervened inputs reproduce P19's
   stored predictions (max |Δ| ≤ 1e-6, the 7-decimal rounding of the file).
2. **The weights are P21's and P22's:** the SHA-256 of each `weights.csv` equals its `results.json` record. The loaders'
   test predictions and weights on the original inputs equal the file (max |Δ| ≤ 1e-6). Every weight lies in [0, 1],
   with |Σ_m w_m − 1| ≤ 1e-6.
3. **Frozen inputs:** P11's `train_means.json` and P14's `candidates.csv` match their recorded checksums, and every
   candidate is a usable training row. The gating, attention and frozen-baseline checkpoints match their records (the
   loaders assert this).
4. Every intervened input leaves the two non-target modalities unchanged.
5. The numbers come from the stored `predictions.csv` (recomputed through `analysis.cmc.per_sample`). The rounding
   difference between the in-memory and the stored predictions is ≤ 1e-6.

## 10. Outputs

- `results/p23_weight_contribution_gap/`:
  - `predictions.csv`: per test row, model family, seed, condition and modality, the prediction (ids and predictions
    only; no labels, no per-row CMC, C or WCG, so labels cannot be reconstructed, as in P19)
  - `wcg.json`: every estimate with its CI, the references, differences, descriptive analyses and checks
  - `wcg_table.csv`: long format, one row per model × condition × statistic (primary estimate, CI, rows, 5-seed mean
    and std)
  - `report.md`
- `figures/p23_weight_contribution_gap/`:
  - **F6, learned modality weight versus counterfactual contribution** (`weight_vs_contribution.png`). One panel per
    model family and modality. Per test row (primary model), w_m against own C_m under the proposed intervention, with
    the line w = C. Each intervention's mean point (mean w_m, mean C_m) with the 95% CI of mean C_m.
  - **F7, Weight–Contribution Gap distribution** (`wcg_distribution.png`). One panel per model family. Per
    intervention (Table S3 rows plus random), the per-row WCG (dots, median and IQR), the mean with its 95% CI, and
    the means of the uniform-weight and unpaired references.
- `paper/tables/supp_s3_weight_contribution_gap.md`: the S3 cells (primary [95% CI]), a 5-seed block, a PA column, the
  reference block, and the secondary frozen-baseline block.
