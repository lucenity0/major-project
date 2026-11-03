# Table 8 — Attribution stability

**Purpose:** Spearman, Kendall, ranking agreement

**Filled by:** P20 · **Source:** problem statement §6 Experiment 11

Values are copied from the owning prompt's `results/` output. Format: mean ± std (seeds) or estimate [95% CI]. Leave a cell as `—` if not applicable and explain below.

**Seed stability of the per-sample modality ranking.** Agreement between two frozen seed models on the same test row
and intervention, averaged over the 10 pairs of the 5 frozen models and the 457 test rows [95% CI]. Chance level for
two independent random rankings: Spearman 0, Kendall 0, ranking agreement 0.5.

| **Intervention** | **Spearman ↑** | **Kendall ↑** | **Ranking agreement ↑** |
|------------------|----------------|---------------|-------------------------|
| Zero             | 0.352 [0.320, 0.382] | 0.334 [0.304, 0.361] | 0.630 [0.616, 0.642] |
| Mean             | 0.606 [0.572, 0.639] | 0.565 [0.532, 0.596] | 0.776 [0.760, 0.791] |
| Noise            | 0.473 [0.440, 0.509] | 0.431 [0.400, 0.466] | 0.704 [0.687, 0.721] |
| Proposed         | **0.683 [0.653, 0.713]** | **0.641 [0.612, 0.670]** | **0.813 [0.798, 0.828]** |
| *Random training replacement (reference)* | 0.608 [0.579, 0.639] | 0.563 [0.535, 0.594] | 0.771 [0.757, 0.787] |

**Proposed − other interventions** (paired bootstrap; "higher" = 95% CI entirely above 0). The ranking-agreement
column is Gate G4. The other two columns are descriptive.

| **Proposed −** | **Spearman** | **Kendall** | **Ranking agreement (G4)** |
|----------------|--------------|-------------|----------------------------|
| Zero           | +0.331 [+0.288, +0.371] higher | +0.307 [+0.268, +0.347] higher | +0.184 [+0.165, +0.203] higher |
| Mean           | +0.077 [+0.042, +0.111] higher | +0.076 [+0.041, +0.109] higher | +0.037 [+0.020, +0.055] higher |
| Noise          | +0.210 [+0.166, +0.255] higher | +0.210 [+0.168, +0.252] higher | +0.109 [+0.088, +0.131] higher |
| *Random (reference)* | +0.075 [+0.035, +0.111] higher | +0.078 [+0.037, +0.113] higher | +0.042 [+0.022, +0.059] higher |

**G4: PASS.**

**Agreement between interventions.** Same test row and model, primary frozen model, mean over rows [95% CI]. This
block answers whether modality rankings are stable across intervention choices.

| **Interventions** | **Spearman** | **Kendall** | **Ranking agreement** |
|-------------------|--------------|-------------|-----------------------|
| Zero – Mean       | 0.247 [0.185, 0.310] | 0.230 [0.174, 0.290] | 0.554 [0.530, 0.581] |
| Zero – Noise      | 0.052 [−0.015, 0.115] | 0.056 [−0.006, 0.113] | 0.474 [0.444, 0.504] |
| Zero – Proposed   | 0.129 [0.066, 0.193] | 0.122 [0.066, 0.181] | 0.507 [0.480, 0.535] |
| Mean – Noise      | 0.276 [0.216, 0.339] | 0.241 [0.184, 0.299] | 0.612 [0.584, 0.641] |
| Mean – Proposed   | 0.556 [0.505, 0.606] | 0.505 [0.456, 0.556] | 0.748 [0.724, 0.775] |
| Noise – Proposed  | 0.342 [0.282, 0.405] | 0.304 [0.249, 0.360] | 0.644 [0.617, 0.673] |
| *Proposed – Random (reference)* | 0.458 [0.401, 0.516] | 0.420 [0.368, 0.475] | 0.700 [0.675, 0.728] |

**Set-level ranking** (modalities ordered by mean normalized contribution C_m, Table 7), under each of the 5 frozen
models:

| **Intervention** | **Primary model** | **Models giving the same ranking** |
|------------------|-------------------|------------------------------------|
| Zero             | V > T > A | 2 / 5 (others: T > V > A twice, A > T > V once) |
| Mean             | T > V > A | 5 / 5 |
| Noise            | T > V > A | 5 / 5 |
| Proposed         | T > V > A | 5 / 5 |
| *Random (reference)* | T > V > A | 5 / 5 |

## Notes

- **Definitions** were pre-registered in `distribution_preserving_counterfactual_msa/analysis/STABILITY_SPEC.md`, and
  Gate G4 in `analysis/GATE_CRITERIA.md`. Both are in commit `8cdc59b`, pushed before any stability statistic was
  computed.
  - **Per-sample attribution:** a = (|CMC_T|, |CMC_A|, |CMC_V|) from Table 7. Its ordering is the modality ranking,
    the same ordering as C_m.
  - **Ranking agreement** = the share of the three modality pairs (T–A, T–V, A–V) that two rankings order the same
    way; a tie agrees only with a tie. Kendall is τ_b; Spearman is computed on average ranks.
  - The ranking is undefined when all three entries are equal. Every comparison involving it is left out. Of the
    2,285 row × model cases of each intervention, that is 157 / 130 / 101 for noise mild / medium / severe, 4 for
    zero, 0 for mean, 3 for proposed and 9 for random. A row leaves the first block only when no model pair is
    evaluable: 12 rows for noise (medium) and none for the others.
- **"Random seeds" = the 5 frozen baseline seed models** (seeds 0–4, P08/P09).
  - The intervened inputs do not depend on the model, so only the model changes.
  - The proposed selection, zero and mean are deterministic, so there is no candidate-sampling seed to vary.
  - No new intervention variant was constructed (SR3).
- **"Noise" = the medium severity**, the reference severity of Tables 3 and 7 and of G1. Mild and severe are in the
  P20 report. Their seed stability is 0.716 and 0.689 (ranking agreement). Noise severities agree with each other on
  only 0.59–0.62 of modality pairs.
- **Uncertainty.** 1,000 paired bootstrap resamples of the 457 test rows (`derive_seed(0, "bootstrap", "P20")`),
  shared by every cell. The CIs hold the 5 models fixed; they do not cover the uncertainty of having only 5 seeds.
  The ranking agreement across the 10 model pairs ranges over:
  - proposed 0.800–0.831
  - mean 0.759–0.801
  - noise 0.687–0.726
  - zero 0.523–0.786
- **Population-ranking reference** (descriptive). Most rows share the same ranking, so even two different rows agree
  to some extent. The expected agreement between two independently drawn rows is 0.697 for the proposed
  intervention, 0.658 mean, 0.599 noise, 0.471 zero and 0.654 random. Every intervention's seed stability lies above
  its reference by a similar margin (+0.105 to +0.158). The proposed intervention's advantage therefore comes mostly
  from a more consistent overall ranking, rather than from closer agreement on each sample's own ranking.
- **Counterfactual contribution estimates, not causal effects.** Agreement between two interventions is not evidence
  that either is valid; that is RQ4 (P25).
