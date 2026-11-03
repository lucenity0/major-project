# Attribution stability (P20): definitions

Written on 2026-11-03 at the start of P20, before any stability statistic was computed. It is committed and pushed
in its own commit, together with the Gate G4 criterion (`analysis/GATE_CRITERIA.md`), before the results it governs.
Under SR3 neither the interventions nor these definitions are changed after results are observed.

## 0. What was already known

- **From P19** (`results/p19_compute_cmc/`, Table 7):
  - the primary model's mean raw CMC and mean normalized contribution C_m per intervention and modality, with CIs
  - the 5-seed mean ± std of those per-model means. P19's log and Table 7 report only the mean ± std. The per-model
    values stored in `cmc.json` (`seeds_summary.*.per_seed`) were not opened for P20 before this was written.
  - the set-level ordering of the primary model's mean C_m: zero ranks visual > text > audio; mean, noise (all
    severities), proposed and random rank text > visual > audio
  - visual zero masking varies strongly across the frozen models (CMC 0.236 ± 0.129)
- **Not computed before:** no per-row modality ranking, no Spearman, Kendall or pairwise ranking-agreement statistic,
  and no comparison between two seed models or two interventions beyond those means.

## 1. What varies: random seeds and intervention variants (fixed here)

- **Random seeds = the 5 frozen baseline seed models** (seeds 0–4, trained in P08 and frozen in P09). The
  intervened inputs do not depend on the model (the P14 candidates, the P11 training means and the P12 noise draws are
  model-independent), so changing the seed changes only the frozen model, never the input. No other seed is varied.
  The noise draw is the single draw per row of `CONVENTIONAL_SPEC.md`, and the candidates are P14's, as in P19.
- **Why not candidate-sampling seeds.** The proposed selection is deterministic: it takes the nearest eligible
  candidate, with ties going to the lowest row index (CANDIDATE_SPEC §4). It has no sampling seed. Zero and mean are
  deterministic too. A stability measure over sampling seeds would be 1 by construction for three of the four
  interventions, and only noise would vary.
- **Intervention variants = the intervention choices themselves:**
  - zero, mean, noise and the proposed intervention, plus the random training replacement as reference
  - within one family, the only variants a specification defines are the three noise severities (mild, medium,
    severe; CONVENTIONAL_SPEC), and they are compared with each other

  Agreement between interventions (§5, §6) answers the prompt's "whether modality rankings are stable across
  intervention choices".
- **No new variant of any intervention is constructed.** That rules out second-nearest candidates, other δ or ε,
  fallback-only candidates and new noise draws. P19's test CMC are already known, and new intervention definitions
  added now would go against SR3.

## 2. Attribution vector and modality ranking

- For test row x, intervention I and frozen model s: **a_{I,s}(x) = (|CMC_T(x)|, |CMC_A(x)|, |CMC_V(x)|)**, with CMC
  recomputed by `analysis.cmc.per_sample` from P19's `predictions.csv`. The SHA-256 of that file is checked against
  `cmc.json`.
- The **modality ranking** of the row is the ordering of a_{I,s}(x), largest first. It is the same ordering as the
  normalized contribution C_m (CMC_SPEC §4), the study's per-sample attribution.
  - The magnitude is ranked because C_m ranks it. A modality whose replacement *reduces* the error is a modality the
    prediction depends on (CMC_SPEC §4, reason 3).
  - No signed-CMC ranking is computed.
- The ranking is **undefined** when all three entries are equal. That is the case where C_m is undefined: all three
  CMC are 0, for example when every prediction stays clipped. An undefined ranking is excluded from every comparison
  it enters, and the number of excluded cases is reported.

## 3. Agreement between two rankings a and b of the three modalities

The modality pairs are (T, A), (T, V) and (A, V). For a pair (j, k), let σ_jk(a) = sign(a_j − a_k) ∈ {−1, 0, +1}.
Both rankings must be defined. Then all three statistics below are defined: with three items, a vector that is not
constant has non-zero rank variance and at least two untied pairs.

| Statistic | Definition | Range | Chance level* |
|---|---|---|---|
| **Pairwise ranking agreement** PA | (1/3) Σ_{j<k} 1[σ_jk(a) = σ_jk(b)]. A tie agrees only with a tie. | {0, 1/3, 2/3, 1} | 0.5 |
| **Kendall τ_b** | Σ_{j<k} σ_jk(a) σ_jk(b) / sqrt(P(a) · P(b)), where P(·) = number of untied pairs | [−1, 1] | 0 |
| **Spearman ρ** | Pearson correlation of the average ranks of a and b | [−1, 1] | 0 |

\* Chance level is the expected value for two independent, uniformly random strict rankings. For strict rankings of
three items, τ_b = 2 · PA − 1.

The implementation (`analysis/stability.py`) is tested against `scipy.stats.spearmanr` and `scipy.stats.kendalltau`
(tau-b), ties included.

## 4. Seed stability (Table 8, H3, Gate G4)

- **Per row:** stab_I(x) = the mean, over the 10 unordered pairs (s, s') of the 5 frozen models, of
  agree(a_{I,s}(x), a_{I,s'}(x)), computed separately for PA, τ_b and ρ.
  - Seed pairs in which either ranking is undefined are left out.
  - A row with no evaluable pair is excluded from that intervention. The count is reported.
- **Per intervention:** S_I = the mean of stab_I(x) over the included rows, with a 95% bootstrap CI (§8).
- **Conditions:**
  - Table 8: zero, mean, noise (medium) and proposed
  - reference row: the random training replacement
  - mild and severe noise: in `report.md`
- **Descriptive additions:**
  - **Per seed pair.** The 10 per-pair means: their min, max and std (ddof = 1). The seed pairs share models and
    are not independent.
  - **Per modality pair.** The share of evaluated (row, seed pair) cases in which the two models order modality pair
    (j, k) the same way, for (T, A), (T, V) and (A, V). This is the mean over rows of the per-row mean over seed pairs.
  - **Population-ranking reference (PA only).** Some interventions give most rows the same ranking, and then even two
    different rows agree. To separate that from per-row stability, the reference is computed as follows.
    - p_s,jk(o) = the share of rows with order o ∈ {>, <, =} of modality pair (j, k) under model s, over the rows
      where model s's ranking is defined.
    - The reference is (1/3) Σ_{j<k} Σ_o p_s,jk(o) · p_s',jk(o), averaged over the 10 seed pairs. It is the expected PA
      between the rankings of two independently drawn rows.

    It is recomputed on every bootstrap resample. A seed stability above the reference means the models agree on the
    row's own ranking, beyond the ranking common to all rows. It is not part of G4.

## 5. Cross-intervention agreement (descriptive)

- For interventions I and J, row x and model s: agree(a_{I,s}(x), a_{J,s}(x)), with PA, τ_b and ρ, over the rows
  where both rankings are defined.
- **Headline:** the primary model (seed 0), mean over rows [95% CI]. Alongside: the 5-seed mean ± std (ddof = 1) of
  the per-model means.
- **Pairs:**
  - the 10 unordered pairs of {zero, mean, noise (medium), proposed, random}
  - the 3 pairs of noise severities (mild–medium, medium–severe, mild–severe), the within-family variants
- It is reported in Table 8's second block and in `report.md`. Agreement between two interventions is not by itself
  evidence for either one's validity, which is RQ4 (P25).

## 6. Set-level modality ranking (descriptive)

- For intervention I and model s: the ranking of the three modalities by the mean C_m over the rows where it is
  defined, the Table 7 normalized contribution.
- **Reported per intervention:**
  - the ranking under each of the 5 models
  - the number of models whose ranking equals the primary model's
  - the share of the 1,000 bootstrap resamples in which the primary model's set-level ranking equals its
    full-sample ranking
- **Across interventions:** each intervention's primary-model set-level ranking, listed side by side.

## 7. Sample-level reproducibility (descriptive)

- For intervention I and modality m: Spearman ρ and Kendall τ_b, across the 457 test rows, between the raw per-row
  CMC_m of model s and of model s'. The value is the mean over the 10 seed pairs. Its 95% CI recomputes the
  correlations on every bootstrap resample.
- It measures whether the frozen models agree on *which samples* have a large contribution of modality m. That is a
  different question from the per-row modality ranking (§4), and it is not part of G4.
- All seven CMC conditions (zero, mean, noise mild/medium/severe, proposed, random), all three modalities.

## 8. Uncertainty and comparisons

- **Bootstrap:** one matrix of 1,000 × 457 test-row indices from `derive_seed(0, "bootstrap", "P20")`, shared by
  every quantity, condition, model and seed pair, so every difference is paired. 95% percentile intervals. Within a
  resample, each mean is taken over that quantity's included rows.
- **Paired differences** of S_I, for each of PA, τ_b and ρ:
  - proposed − zero, proposed − mean and proposed − noise (medium): these enter G4, PA only
  - proposed − random: descriptive

  A difference is the difference of the two means within each resample. "Significantly higher / lower" means the 95%
  CI lies entirely above / below 0, as in `GATE_CRITERIA.md`.
- **What the CI covers.** It reflects resampling the test rows with the 5 frozen models held fixed. It does not cover
  the uncertainty of having only 5 seed models. The 10 per-seed-pair values (§4) are reported for that reason.

## 9. Outputs

- `results/p20_attribution_stability/`:
  - `stability.json`: every estimate with its CI, the checks and the G4 evaluation
  - `stability_table.csv`: seed stability, long format
  - `cross_intervention.csv`: cross-intervention agreement
  - `sample_reproducibility.csv`: sample-level reproducibility (§7)
  - `report.md`
- **Table 8:**
  - **Block 1, seed stability.** Rows Zero, Mean, Noise (medium) and Proposed, then Random (reference). Columns
    Spearman, Kendall and Ranking agreement (PA), each as estimate [95% CI].
  - **Block 2:** the paired differences proposed − X.
  - **Block 3:** cross-intervention agreement on the primary model.
- **One supporting figure** (Table 8 has no paper figure):
  - seed stability per intervention for the three statistics, with 95% CIs and the chance level
  - the cross-intervention PA matrix on the primary model

## 10. Not done in P20

- No new intervention variant: no second-nearest candidate, no other δ or ε, no noise redraw.
- No signed-CMC ranking and no other normalization.
- No candidate-reuse sensitivity analysis (pre-registered for P16–P18 only) and no per-stage or weak-match breakdown.
- No validation reference: P19 has no validation predictions, and nothing in P20 is chosen.
- Nothing is selected, thresholded or tuned. Test labels enter only through CMC, to evaluate.
