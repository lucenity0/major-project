# Integrated intervention-quality table (P26): definitions

Written on 2026-11-04 at the start of P26, before the integrated table, its machine-readable file, its figure or its
report were built. It is committed and pushed in its own commit before them. Under SR3 nothing here changes an
intervention, a statistic or a gate.

## 0. What was already known

- Every value the table holds was already computed and reported by P16–P25 (Tables 4–9 and the owning prompts'
  `report.md`), and those values have been seen. The gate outcomes are known: G1 PASS, G2 PASS, G3 FAIL, G4 PASS,
  G5 FAIL (G2/G3 recorded under supervisor decision 3, G5 under decision 7).
- P26 computes **no new statistic**. It runs no model, draws no bootstrap resample and reads no data split. It copies
  values from the owning prompts' machine-readable outputs.
- What this file fixes in advance is: which reported statistic stands for each dimension, the layout, and the
  comparison markers. These choices are fixed by the rule in §1, which picks gate statistics, not by which values look
  better.

## 1. One statistic per dimension, by a fixed rule

**Rule.** Each dimension is shown with the **primary statistic of the gate that tested it**. Where that statistic is
not defined per modality, the owning prompt's **pre-registered per-modality statistic** is added, so the table has an
entry for each intervention and modality, as the prompt asks. Nothing else is selected.

| Dimension | Statistic shown | Scope rows | Source (owning prompt) | Gate |
|---|---|---|---|---|
| Distribution shift ↓ | MMD²_u, RBF kernel, z-space (`SHIFT_METRICS.md`) | text, audio, visual | P16 `shift_table.csv` | G1 primary |
| Target semantic change ↑ | mean \|l_m(c) − l_m(x)\| on CH-SIMS unimodal labels | text, audio, visual | P17 `semantic_table.csv` | G2 (a) |
| Target change, probe-based ↑ (descriptive) | mean \|p_{m→m}(z_m(y)) − p_{m→m}(z_m(x))\| | text, audio, visual | P18 `leakage_table.csv` | none |
| Non-target semantic drift ↓ | mean \|l_k(c) − l_k(x)\|, k ≠ m | the 6 pairs m → k | P17 `semantic_table.csv` | G2 (b) |
| Cross-modal leakage ↓ | mean \|p_{m→k}(z_m(y)) − p_{m→k}(z_m(x))\|, k ≠ m | the 6 pairs m → k | P18 `leakage_table.csv` | G3 |
| Attribution stability, per modality ↑ | sample-level reproducibility: Spearman ρ of CMC_m between two frozen seed models, mean over the 10 seed pairs (STABILITY_SPEC §7) | text, audio, visual | P20 `sample_reproducibility.csv` | none (descriptive) |
| Attribution stability, modality ranking ↑ | seed stability of the per-row modality ranking, pairwise ranking agreement PA (STABILITY_SPEC §4) | all three modalities | P20 `stability_table.csv` | G4 primary |
| Behavioral correlation ↑ | Spearman ρ(CMC, CS) over the 1,371 pooled (row, modality) pairs | mild, medium, severe occlusion | P25 `behavioral_table.csv` | G5 primary |
| Behavioral correlation, per modality ↑ | Spearman ρ_m(CMC, CS) within one modality | text, audio, visual × mild, medium, severe | P25 `behavioral_table.csv` | G5 secondary (guard (c) at medium) |

- The **probe-based target change** is the only target-change measure that is defined for zero, mean and noise. It is
  shown as descriptive, because the own-modality probe is P14's selection probe, so the proposed column is partly
  circular (as in Table 6). No gate uses it.
- **Secondary statistics** that are not per-modality complements are not rows of the table. They go in the
  machine-readable file only: the k-NN distance shift (G1 secondary), Kendall τ_b for stability and behavioral
  correlation, and the label sign-flip rate (P17).
- **All severities** of the behavioral correlation are shown, as G5 requires all three. No severity is picked.

## 2. Columns: the interventions

- Zero, Mean, Noise and Proposed, plus the **random training replacement** (CANDIDATE_SPEC §7) as an italic reference
  column.
- **Noise = medium severity** (1 × training std), the reference severity of G1, G4, G5 and Tables 3–9. Noise mild and
  severe go in the machine-readable file and the report where the owning prompt computed them.

## 3. Cells

- Each cell is **estimate [95% CI]**, exactly as the owning prompt reported it: primary frozen model (seed 0), the 457
  CH-SIMS test rows, the owning prompt's 1,000 bootstrap resamples. Values are copied, not recomputed. The SHA-256 of
  every source file is recorded.
- Rounding follows the owning paper table: MMD² 4 decimals, everything else 3.
- **"—"** marks an undefined cell. Label-based target change and drift are undefined for zero, mean and noise,
  because they substitute no natural sample, so the intervened representation has no CH-SIMS annotation (P17).
- CIs in different rows come from different prompts' bootstrap seeds. Comparisons are paired only within a row, and
  only through the markers in §4.

## 4. Comparison markers (copied, not computed)

On a comparator cell (zero, mean, noise-medium, random), a marker gives the owning prompt's paired difference
"proposed − that intervention" for that row, **only if the owning prompt computed it**:

- **✓**: the proposed intervention is significantly better in the row's direction (the 95% CI of the paired difference
  lies entirely on the better side of 0; ↓ rows: below 0, ↑ rows: above 0)
- **✗**: significantly worse (the CI lies entirely on the worse side of 0)
- **≈**: the CI contains 0

No marker means that the owning prompt computed no such paired difference: P16 against random, P17 against the
conventional interventions (undefined), and P20's per-modality reproducibility (descriptive, no paired differences).
The markers are never counted, summed or turned into a score.

## 5. No composite

- No weighted or unweighted score, sum, mean, average rank, count of ✓, or cross-dimension normalization is formed.
- No "overall" row is built across modalities. The pooled behavioral ρ and the ranking agreement PA are their gates'
  own statistics, defined over all three modalities by their owning prompts. They are not aggregates built here.
- In the figure, each dimension has its own panel, axis and units. No shared colour scale spans dimensions.

## 6. Two versions (supervisor decision 4)

- **Main version** (`results/p26_integrated_quality_table/`): distribution shift, attribution stability (both rows)
  and behavioral correlation (pooled and per modality). It leaves out target change (both rows), non-target drift and
  leakage (RQ2, excluded from the main paper).
- **All-RQ version** (`results/p26_integrated_quality_table/all_rq/`): every row of §1.
- `paper/tables/supp_s4_integrated_intervention_quality.md` holds the main table first, then the all-RQ table.

## 7. Layout

The skeleton has one row per intervention and no modality. The prompt asks for the dimensions "for each intervention
and modality", and it also asks for behavioral correlation, which the skeleton lacks. The table is therefore laid out
with the **interventions as columns** and **(dimension, scope) as rows**:

| Dimension (statistic, better direction, gate) | Scope | Zero | Mean | Noise (medium) | Proposed | *Random (reference)* |
|---|---|---|---|---|---|---|

Each cell then holds one estimate with its CI. Reading across a row compares the interventions on one dimension.
Reading down a column gives one intervention's profile.

## 8. Outputs

- `results/p26_integrated_quality_table/` (main) and `.../all_rq/` (all-RQ). Each holds:
  - `integrated.json`: every row, with source file, SHA-256 and run id
  - `integrated_table.csv`: long format, one line per (dimension, scope, intervention), with the marker and the
    copied paired difference
  - `report.md`
- `figures/p26_integrated_quality_table/`: one figure per version, with one panel per dimension, showing each
  intervention's estimate and 95% CI.

## 9. Not done in P26

- No new statistic, bootstrap, model run, selection, threshold or test-set access.
- No candidate-reuse sensitivity rows, no 5-seed rows and no validation reference. They stay in the owning reports.
- No gate is re-judged. The gate outcomes are copied from the owning prompts' JSON.
