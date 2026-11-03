# Supervisor checkpoint — after Phase 5

**Evidence required (protocol):** "CMC estimates and attribution stability results."

**Status: present.**
- **CMC estimates (P19).** All interventions and modalities have estimates, with raw and normalized contributions,
  CIs and 5-seed summaries.
- **Attribution stability (P20).** Measured across the 5 frozen seed models and across intervention choices.
- **Gate G4 (P20) passed.** The proposed intervention gives the most stable per-sample modality ranking across the
  seed models. Its lead over mean replacement is small.
- **Main version.** Both prompts belong to RQ3, which P23 completes.

## CMC estimates

Source: P19. `paper/experiment_log/P19.md`, `results/p19_compute_cmc/report.md`,
`paper/tables/table_07_counterfactual_contribution.md`. Definitions pre-registered in `analysis/CMC_SPEC.md`
(`2bfd823`).

- **Measure.** CMC_m = L(y, ŷ_CF,m) − L(y, ŷ), with L the clipped absolute error and the frozen multimodal baseline;
  positive = error increased. It is a counterfactual contribution estimate, not a causal effect. Normalized:
  C_m = |CMC_m| / Σ_k |CMC_k| per sample.

**Raw CMC, primary model, 457 test rows [95% CI].**

| Intervention | Text | Audio | Visual |
|---|---|---|---|
| Zero | +0.158 [+0.119, +0.199] | +0.090 [+0.059, +0.121] | +0.405 [+0.342, +0.475] |
| Mean | +0.139 [+0.102, +0.175] | +0.007 [+0.000, +0.013] | +0.048 [+0.027, +0.072] |
| Noise (medium) | +0.029 [+0.011, +0.047] | +0.009 [+0.004, +0.014] | +0.017 [+0.004, +0.030] |
| **Proposed** | **+0.247 [+0.199, +0.295]** | **+0.011 [+0.004, +0.017]** | **+0.107 [+0.079, +0.136]** |
| *Random training (reference)* | +0.212 [+0.168, +0.254] | +0.008 [−0.002, +0.017] | +0.089 [+0.062, +0.118] |

- **Ordering.** Every intervention except zero ranks text > visual > audio (normalized shares of the proposed method:
  0.56 / 0.34 / 0.10). Zero masking ranks visual first, and its visual CMC varies strongly across the seed models
  (0.236 ± 0.129).
- **Not distinguishable from random.** The proposed CMC does not differ significantly from a random training
  replacement in any modality.
- **Signs differ across samples.** 29–47% of per-sample CMCs are negative in every cell.

## Attribution stability results

Source: P20. `paper/experiment_log/P20.md`, `results/p20_attribution_stability/report.md`,
`paper/tables/table_08_attribution_stability.md`. Definitions and G4 pre-registered in `analysis/STABILITY_SPEC.md`
and `analysis/GATE_CRITERIA.md` (`8cdc59b`, pushed before any stability statistic).

- **Measure.**
  - Per test sample, the three modalities are ranked by |CMC_m|.
  - Seed stability = agreement of these rankings between two of the 5 frozen seed models, averaged over the 10 model
    pairs and the 457 test rows.
  - Statistics: pairwise ranking agreement (PA, chance 0.5; the G4 statistic), Kendall τ_b and Spearman ρ (chance 0).

| Intervention | Spearman | Kendall | Ranking agreement | Proposed − this (PA) |
|---|---|---|---|---|
| Zero | 0.352 [0.320, 0.382] | 0.334 [0.304, 0.361] | 0.630 [0.616, 0.642] | +0.184 [+0.165, +0.203] |
| Mean | 0.606 [0.572, 0.639] | 0.565 [0.532, 0.596] | 0.776 [0.760, 0.791] | +0.037 [+0.020, +0.055] |
| Noise (medium) | 0.473 [0.440, 0.509] | 0.431 [0.400, 0.466] | 0.704 [0.687, 0.721] | +0.109 [+0.088, +0.131] |
| **Proposed** | **0.683 [0.653, 0.713]** | **0.641 [0.612, 0.670]** | **0.813 [0.798, 0.828]** | — |
| *Random training (reference)* | 0.608 [0.579, 0.639] | 0.563 [0.535, 0.594] | 0.771 [0.757, 0.787] | +0.042 [+0.022, +0.059] |

- **G4 PASS.**
  - All three PA differences against zero, mean and noise are significantly > 0.
  - The proposed PA lies above chance.
  - Spearman and Kendall give the same result (descriptive).
- **Across intervention choices** (same sample and model, primary model, PA):
  - zero agrees with the others at about chance (0.47–0.55)
  - mean–proposed agrees on 0.748, proposed–random on 0.700
  - the three noise severities agree on 0.59–0.62 among themselves
  - at the set level, every intervention except zero gives text > visual > audio under all 5 models
- **Zero masking.** Its set-level ranking changes across the seed models: V > T > A twice, T > V > A twice,
  A > T > V once. Its per-sample visual CMC does not reproduce across models (ρ 0.010 [−0.014, 0.036]).

## Gate outcomes so far

| Gate | Prompt | Outcome |
|---|---|---|
| SR1 alignment | P02 | FAIL under pre-registered criteria → resolved by supervisor decision (#3) |
| P15 inspection soundness | P15 | unsound → closed, not passed (supervisor decision, 2026-10-27, #16) |
| G1 distribution shift | P16 | **PASS** |
| G2 semantic minimality | P17 | **PASS** (recorded; audio margin narrow) |
| G3 cross-modal leakage | P18 | **FAIL** (recorded, not blocking, decision 3) |
| G4 attribution stability | P20 | **PASS** |

## Open concerns

1. **The lead over mean replacement is small and mostly population-level.**
   - Proposed − mean is +0.037 in PA.
   - The expected agreement between two *different* samples is also higher for the proposed method (0.697 vs
     0.658).
   - Every intervention's stability exceeds that reference by a similar margin (+0.105 to +0.118; zero +0.158).
   - So the proposed method is more stable because its rankings are more alike across samples, not because the models
     agree more on each sample's own ranking. This is a descriptive point-estimate comparison.
2. **Much of the stability comes from using any real sample.**
   - A random training replacement (0.771) is about as stable as mean replacement.
   - The selection constraints add +0.042 on top of it.
   - In P19 the proposed CMC did not differ from random at all.
3. **"Across intervention variants" was read as "across intervention choices".**
   - The proposed method has no defined variants. Its selection is deterministic and has no sampling seed, so its
     stability over alternative valid candidates (for example the second-nearest) was not tested.
   - Building such variants after the P19 test CMC were known would add intervention definitions after test results
     (SR3).
   - If the supervisor wants it, it needs a new pre-registration.
4. **CIs hold the 5 models fixed.** They do not cover the uncertainty of having only 5 seeds. The spread over the 10
   model pairs is reported. Zero is the most heterogeneous (0.52–0.79), proposed the least (0.80–0.83).
5. **Per-sample rankings carry little information** with only three modalities, and audio is last in most samples.
   The per-modality-pair breakdown is in the P20 report.
6. **Carried over from Phase 4:** the G3 visual leakage result, and RQ2 excluded from the main paper.

## Decisions needed from the supervisor

None blocking. G4 passed, and P21 (gating model) is next. For awareness:
- whether stability over alternative proposed candidates (open concern 3) should be added as a pre-registered
  sensitivity analysis later
- whether the population-ranking caveat (open concern 1) should be stated in the main paper's RQ3 results, as the log
  proposes
