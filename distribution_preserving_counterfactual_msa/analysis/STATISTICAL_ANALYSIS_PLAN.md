# Statistical analysis plan (P27): definitions

Written on 2026-11-04 at the start of P27, before any P27 statistic was computed. It is committed and pushed in its own
commit before the analysis code is run. Under SR3 nothing here changes an intervention, a definition, a test statistic
or a gate outcome.

## 0. What was already known

- Every gate outcome: G1 PASS, G2 PASS, G3 FAIL, G4 PASS, G5 FAIL (G2/G3 recorded under supervisor decision 3, G5
  under decision 7). The H3 and H4 conclusions in `paper/rq_summaries/` and the integrated table (P26).
- Every point estimate and 95% percentile CI of every pre-registered comparison (P16–P25 `report.md` and JSON), and
  the H1 ratios of point estimates (conventional MMD² ÷ proposed MMD², `paper/rq_summaries/RQ1.md`).
- **Not computed before this file:** any p-value, any multiplicity adjustment, any standardized or relative effect
  size with a CI, and any recomputation of the gate rules with adjusted p-values. The bootstrap draws behind the CIs
  were never saved, so none of these could have been looked at.
- Because the CIs are known, whether an unadjusted p-value falls below 0.05 is largely predetermined (§3). What P27
  adds is the size of each p-value, the effect sizes, the multiplicity check and one consolidated H1–H4 summary.

## 1. Scope: only the pre-registered confirmatory comparisons

The confirmatory comparisons are exactly the tests inside each gate's pre-registered rule
(`analysis/GATE_CRITERIA.md`). One **family** = one gate. Nothing else gets a p-value.

| Family | Hypothesis | Owning prompt | Tests (all in the gate's rule) | Null value | n |
|---|---|---|---|---|---:|
| G1 | H1 | P16 | ΔMMD²_m(I) = MMD²(proposed) − MMD²(I), m ∈ {T, A, V}, I ∈ {zero, mean, noise-medium} (primary); Δk-NN_m(I), I ∈ {zero, noise-medium} (secondary) | 0 | 15 |
| G2 | H2 | P17 | conditions (a), (b), (c) for each target m | 0 | 15 |
| G3 | H2 | P18 | Leakage_{m→k}(proposed) − Leakage_{m→k}(random), the 6 pairs k ≠ m | 0 | 6 |
| G4 | H3 | P20 | ΔPA(I) = PA(proposed) − PA(I), I ∈ {zero, mean, noise-medium}; PA(proposed) against the chance floor | 0; 0.5 | 4 |
| G5 | H4 | P25 | (a) pooled ρ(proposed, s) against 0, s ∈ {mild, medium, severe}; (b) Δρ(I, s) = ρ(proposed, s) − ρ(I, s), I ∈ {zero, mean, noise-medium}; (c) within-modality Δρ_m(I, medium) | 0 | 21 |

- **Main version** (supervisor decision 4): G1, G4, G5 (H1, H3, H4). **All-RQ version**: adds G2 and G3 (H2).
- **Not tested here:** every comparison the owning prompts pre-registered as descriptive (proposed − random in P16,
  P19, P20 and P25; proposed − conventional leakage in P18; noise mild/severe; reuse sensitivity; validation
  references; P23's weight–contribution comparisons). They are copied with their CIs where cited, and labelled
  descriptive. No new comparison, subgroup, metric, hypothesis or equivalence test is added.

## 2. Bootstrap draws: recomputed with the owning prompt's code and seed, then verified

- For every family, P27 rebuilds the per-row inputs exactly as the owning prompt did (same checksum-verified inputs,
  same functions in `analysis/` and the owning experiment modules) and redraws its bootstrap matrix from the same RNG:
  `derive_seed(0, "bootstrap", "P16" | "P17" | "P18" | "P20" | "P25")`, 1,000 resamples of the 457 test rows (P25: the
  cluster bootstrap by row).
- **Verification (hard check).** Every point estimate and both CI bounds of every test in §1 must reproduce the owning
  prompt's JSON within 1e-12 (absolute). If any does not, the run stops and no p-value is reported for that family:
  a p-value is only defined on the very draws behind the published CI.
- No new randomness. The same draws give the p-values (§3) and the effect-size CIs (§5), so everything stays paired.

## 3. p-values

- **Definition.** The two-sided percentile-bootstrap p-value obtained by inverting the percentile interval, with the
  add-one correction for B finite draws (B = 1,000, or fewer defined draws where a statistic is undefined in some
  resamples; that count is reported):

  p = min(1, 2 · min(1 + #{θ*_b ≤ θ0}, 1 + #{θ*_b ≥ θ0}) / (B + 1)),

  where θ*_b are the bootstrap draws of the test statistic (a paired difference, or PA, or ρ) and θ0 is its null
  value. It is the smallest two-sided level at which the percentile interval excludes θ0.
- **Resolution.** The smallest attainable p is 2 / 1,001 ≈ 0.0020. It is reported as "≤ 0.002", never as a smaller
  number.
- **Direction.** A test is significant in the direction of sgn(θ̂ − θ0), θ̂ the point estimate.
- **Concordance with the gate rule.** The gate rules use "the 95% CI lies entirely below/above θ0". That is the same
  decision as p < 0.05 except when about 25 draws lie beyond θ0 (percentile interpolation and the add-one). Every
  discordant test is listed. **The gate outcome stays as recorded** (the CI rule); p-values never re-judge a gate.

## 4. Multiplicity

- **Why the gate rules need no adjustment for PASS.** A PASS requires every test of the family to reject in the
  required direction (an intersection–union test), so the probability of a false PASS is at most 0.05 without
  adjustment (Berger, 1982). A FAIL (any test significant in the wrong direction) is a union of tests and is not
  protected in the same way.
- **Holm–Bonferroni** step-down adjusted p-values are computed within each family of §1 (monotone, capped at 1) and
  reported next to the unadjusted ones.
- **Multiplicity sensitivity.** Each gate rule is re-applied with "significant" meaning Holm-adjusted p < 0.05 in the
  direction of §3, everything else unchanged. The result is reported as "robust to multiplicity adjustment: yes / no".
  It is descriptive: it changes **no gate outcome and no verdict** (§7).

## 5. Effect sizes

- **Every test:** the estimate in its natural units with its 95% CI (the owning prompt's, reproduced): the paired
  difference, or PA, or ρ.
- **Plus one standardized or relative effect size per kind of statistic,** with a 95% percentile CI from the same
  draws:

  | Statistic | Extra effect size | Definition |
  |---|---|---|
  | ΔMMD² (G1 primary) | relative reduction RR | RR = 1 − MMD²(proposed) / MMD²(I). MMD² is a set-level U-statistic, so no per-row standardization exists. A resample with MMD²*(I) ≤ 0 is left out of the RR interval and counted. |
  | Δk-NN (G1 secondary), G2, G3 differences | standardized paired difference d_z | d_z = mean(d_i) / SD(d_i) (ddof = 1) over the 457 per-row paired differences d_i; per resample, the same over the resampled rows. |
  | ΔPA (G4) | d_z | as above, over the rows where both per-row PAs are defined (a ranking can be undefined, STABILITY_SPEC §2); the number of rows is reported. |
  | PA − 0.5 (G4 floor) | none | PA is a probability; PA − 0.5 is the excess over chance. |
  | ρ and Δρ (G5) | none | a correlation is itself a standardized effect size. |

- No verbal labels ("small", "large") are attached: generic benchmarks do not fit these units.

## 6. Ranking relationships, seeds and model performance (copied and checked, not new)

- **Spearman and Kendall** (problem statement §7). Copied for every ranking relationship already computed: P20 seed
  stability (Spearman ρ, Kendall τ_b, PA, and the G4 rule recomputed with each), P25 behavioral correlation (Spearman
  ρ and Kendall τ_b, pooled, and the G5 rule recomputed with Kendall), P23 weight–contribution agreement (Spearman and
  Kendall). No p-value is added to them.
- **Seeds.** The 5-seed mean ± std that the owning prompts reported for the H3/H4 statistics (P20 seed-pair spread,
  P25 `seeds_summary`) and for the CMC (P19) are copied.
- **Final model performance** (problem statement §7): test MAE, Pearson r, Acc-2 and F1 as mean ± std (ddof = 1) over
  the 5 seeds for P05–P08 (unimodal and concatenation baselines; P08 is the frozen baseline of P09), P21 (gating) and
  P22 (attention). Recomputed from the stored per-seed values and asserted equal (≤ 1e-12) to the owners' records.
- **Compliance audit** of the statistical plan: for every prompt that reports a CI, the number of resamples, the
  bootstrap RNG, whether comparisons are paired, the CI type and the number of seeds, read from its JSON or its run
  configuration and code.

## 7. H1–H4 verdicts (fixed rule)

| Gate outcome(s) as recorded | Verdict |
|---|---|
| every gate of the hypothesis PASS | supported |
| any gate of the hypothesis FAIL | not supported |
| otherwise (NEEDS-JUDGEMENT) | inconclusive |

- H1 ← G1. H2 ← G2 and G3 (all-RQ version only; P15's unsound inspection is reported with it, decision 1). H3 ← G4.
  H4 ← G5 (decision 7: not supported).
- **A part of a hypothesis that no gate tested is "not tested"**, and the verdict is restricted to the tested part.
  H3's "across intervention variants" was not tested (P20 open concern 3; RQ3 caveat 5), so H3's verdict covers
  random seeds only.
- Each verdict row also gives the family's counts (significant in the required direction / opposite / neither), the
  smallest effect in the required direction, the multiplicity-sensitivity result, and the main caveat.
- Negative results are kept (§13 Interpretation Rule). Wording: "counterfactual contribution estimate" and "agreement
  diagnostic", never "causal effect" (SR4); CH-SIMS unimodal labels are semantic supervision (SR5).

## 8. Outputs

- `results/p27_statistical_analysis/`: `statistics.json` (everything above, with input SHA-256s and the verification
  maxima), `tests.csv` (one line per test: family, estimate, CI, p, Holm p, effect size and CI, gate significance,
  concordance), `verdicts.csv`, `performance.csv`, `report.md`. Main version.
- `results/p27_statistical_analysis/all_rq/`: the same for the all-RQ version.
- `figures/p27_statistical_analysis/`: one forest plot per version, one panel per family, each in its own units.
