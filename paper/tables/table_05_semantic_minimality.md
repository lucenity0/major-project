# Table 5 — Semantic minimality

**Purpose:** Target change and non-target drift

**Filled by:** P17 · **Source:** problem statement §6 Experiment 8

Values are copied from the owning prompt's `results/` output. Format: mean ± std (seeds) or estimate [95% CI]. Leave a cell as `—` if not applicable and explain below.

| **Intervention** | **Target change ↑** | **Text drift ↓** | **Audio drift ↓** | **Visual drift ↓** |
|----|----|----|----|----|
| Text CF | **1.100** [1.053, 1.147] | — | 0.558 [0.524, 0.594] | 0.490 [0.455, 0.526] |
| Audio CF | **0.820** [0.770, 0.866] | 0.402 [0.369, 0.434] | — | 0.553 [0.515, 0.594] |
| Visual CF | **1.149** [1.097, 1.202] | 0.378 [0.347, 0.409] | 0.571 [0.536, 0.606] | — |
| *Text: random training replacement (reference)* | 0.698 [0.653, 0.744] | — | 0.709 [0.664, 0.758] | 0.783 [0.727, 0.842] |
| *Audio: random training replacement (reference)* | 0.747 [0.699, 0.795] | 0.738 [0.689, 0.786] | — | 0.811 [0.754, 0.870] |
| *Visual: random training replacement (reference)* | 0.832 [0.776, 0.890] | 0.702 [0.656, 0.749] | 0.732 [0.683, 0.780] | — |

**Paired differences behind Gate G2** (15 conditions; all hold, none is significant in the opposite direction, so
**G2: PASS**):

| **Target** | **(a) Target change − random's** | **(b) Drift − random's** | **(c) Target change − drift** |
|----|----|----|----|
| Text | +0.402 [+0.338, +0.465] | audio −0.151 [−0.201, −0.100]; visual −0.293 [−0.355, −0.228] | audio +0.542 [+0.489, +0.589]; visual +0.610 [+0.552, +0.668] |
| Audio | +0.073 [+0.002, +0.143] | text −0.336 [−0.389, −0.282]; visual −0.259 [−0.326, −0.194] | text +0.418 [+0.366, +0.469]; visual +0.267 [+0.216, +0.319] |
| Visual | +0.318 [+0.243, +0.390] | text −0.325 [−0.374, −0.270]; audio −0.161 [−0.213, −0.107] | text +0.772 [+0.714, +0.831]; audio +0.578 [+0.525, +0.632] |

**Sign-flip rate of the target label** (descriptive): text 0.915 (random 0.632), audio 0.678 (random 0.624),
visual 0.814 (random 0.608).

## Notes

- **Definitions** (pre-registered in `analysis/GATE_CRITERIA.md`, G2 in P14 and "P17 reporting"). For target
  modality m, each test original x and its P14 candidate c: target change = mean |l_m(c) − l_m(x)|; drift to k ≠ m =
  mean |l_k(c) − l_k(x)|. l_T, l_A, l_V are the CH-SIMS unimodal labels in [−1, 1], so each cell lies in [0, 2]. They
  are used as **semantic supervision, not causal ground truth** (SR5). Target change and drift are separate
  quantities; no composite is formed.
- **Rows.** All 457 test rows per target modality. 95% percentile CIs from 1,000 paired bootstrap resamples of test
  rows, the same rows for every quantity (`derive_seed(0, "bootstrap", "P17")`).
- **"—" cells.** A modality's own drift cell is its target change, shown in the first column.
- **Conventional interventions (zero, mean, noise) are not in the table.** They substitute no natural sample, so the
  intervened representation has no CH-SIMS annotation, and label-based target change and drift are undefined.
- **Random training replacement** (CANDIDATE_SPEC §7): one uniform draw from the same training pool, with no
  constraints. It is the reference against which G2's conditions (a) and (b) are judged.
- **Audio caveat.** Audio condition (a) clears zero only narrowly. In the pre-registered reuse sensitivity analysis
  (the 47 test originals served by the single most-reused audio candidate excluded) it is +0.020 [−0.050, +0.091],
  not significant. All other 14 conditions hold there too. The sensitivity analysis is descriptive and does not
  change G2. The audio selection probe is weak (validation r = 0.09), as stated in CANDIDATE_SPEC §6 before results.
- **All-RQ version only.** RQ2 is excluded from the main paper (supervisor decision 2, #16), so Table 5 belongs to the
  all-RQ version.
- Source: `distribution_preserving_counterfactual_msa/results/p17_semantic_minimality/` (`semantic.json`,
  `report.md`).
