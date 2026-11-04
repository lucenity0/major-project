# Supervisor checkpoint — after Phase 7

**Evidence required (protocol):** "Behavioral relationship between CMC and controlled corruption sensitivity."

**Status: present. Gate G5 is FAIL, recorded as a negative result: H4 is not supported, and the RQ4 claim is narrowed
with no redesign** (decision by @lucenity0 on #26, 2026-11-04; decision 7 in `CLAUDE.md`).
- **Controlled corruption (P24).** Temporal occlusion at three severities per modality, defined and pushed before any
  corrupted prediction existed. The mechanism is separate from all four interventions.
- **The relationship (P25).** The Spearman correlation between CMC and corruption sensitivity, per intervention and
  severity, judged by the G5 rule pre-registered in P24.
- **Integrated table (P26).** Every intervention-quality dimension side by side, with no composite score
  (Supplementary S4), in a main and an all-RQ version.
- **Main version.** Phase 7 completes RQ4 (`paper/rq_summaries/RQ4.md`), which is in the main paper.

## Controlled modality corruption (P24)

Sources: `paper/experiment_log/P24.md`; `results/p24_controlled_corruption/report.md`; spec
`corruption/CORRUPTION_SPEC.md` (commit `a545c4d`, pushed 2026-11-04 06:43:40 UTC, before any corrupted prediction).

- **Corruption.** One contiguous block of a modality's valid time steps is removed: 25% (mild), 50% (medium) or 75%
  (severe). The representation is then re-pooled from what remains, and text is re-encoded with the pinned encoder.
  No other sample and no split statistic is used, so the corruption cannot favour any of the four interventions by
  construction.
- **Corruption sensitivity:** CS_m = L(y, ŷ_corr,m) − L(y, ŷ), with the same frozen model and the same loss as CMC.

**Prediction degradation on test** (457 rows, primary model; mean CS = MAE change [95% CI]):

| Modality | Mild (25%) | Medium (50%) | Severe (75%) |
|---|---|---|---|
| Text | +0.035 [+0.016, +0.055] | +0.065 [+0.034, +0.094] | +0.138 [+0.102, +0.176] |
| Audio | −0.000 [−0.002, +0.001] | +0.001 [−0.002, +0.003] | +0.005 [+0.002, +0.009] |
| Visual | +0.003 [−0.001, +0.007] | +0.006 [−0.001, +0.013] | +0.006 [−0.005, +0.016] |

- **Graded as intended.** Representation displacement and prediction shift grow with severity in every modality
  and split.
- **The error moves only for text.** Audio and visual occlusion move the predictions, but barely change the error.

## Behavioral relationship between CMC and corruption sensitivity (P25)

Sources: `paper/experiment_log/P25.md`; `results/p25_cmc_vs_corruption/report.md`;
`paper/tables/table_09_behavioral_validation.md`; figure F8 `figures/p25_cmc_vs_corruption/cmc_vs_corruption.png`.

**Spearman ρ(CMC, CS)**, pooled over 1,371 (test row, modality) pairs, primary model [95% CI]:

| Intervention | Mild | Medium | Severe |
|---|---|---|---|
| Zero | +0.065 [+0.015, +0.112] | +0.136 [+0.085, +0.188] | +0.151 [+0.099, +0.198] |
| Mean | +0.157 [+0.095, +0.217] | +0.227 [+0.166, +0.284] | **+0.299 [+0.243, +0.360]** |
| Noise (medium) | +0.087 [+0.026, +0.150] | +0.092 [+0.037, +0.150] | +0.098 [+0.039, +0.159] |
| **Proposed** | +0.112 [+0.050, +0.175] | +0.201 [+0.144, +0.261] | +0.235 [+0.178, +0.294] |
| *Random training (reference)* | +0.111 [+0.051, +0.166] | +0.182 [+0.128, +0.239] | +0.245 [+0.196, +0.302] |

- **The proposed intervention:**
  - relates positively to corruption sensitivity at every severity (G5 (a) holds)
  - relates more strongly than zero and noise at medium and severe
  - relates **less strongly than mean** at severe (−0.064 [−0.116, −0.015]), which is G5 FAIL
  - is ≈ random at every severity
- **Within one modality,** the proposed ρ_m is +0.18 to +0.38 for text, +0.08 to +0.14 for audio and ≈ 0 for visual.
  At severe, mean is significantly above the proposed intervention within every modality.
- **All correlations are weak** (ρ ≤ 0.30) and rest mostly on text.

## Integrated intervention quality (P26)

Sources: `paper/experiment_log/P26.md`; `results/p26_integrated_quality_table/report.md` (main) and `all_rq/report.md`;
`paper/tables/supp_s4_integrated_intervention_quality.md`; figures in `figures/p26_integrated_quality_table/`.

- **Construction.** The layout and the "one statistic per dimension" rule were pre-registered in
  `analysis/INTEGRATED_TABLE_SPEC.md` (commit `b34e4b3`). Values are copied from P16–P25 with recorded SHA-256s. No
  new statistic is computed, and no composite score is formed.
- **Main-version summary** (proposed vs the others; copied paired comparisons):

| Dimension | Proposed | Against zero / mean / noise | Against random (reference) |
|---|---|---|---|
| Distribution shift, MMD² ↓ (G1 PASS) | 0.0089 / 0.0115 / 0.0021 (T / A / V) | lower in all 9 | random lower still (no paired test) |
| Ranking stability, PA ↑ (G4 PASS) | 0.813 [0.798, 0.828] | higher than all three | higher (+0.042 [+0.022, +0.059]) |
| Per-modality reproducibility, ρ ↑ (descriptive) | 0.886 / 0.717 / 0.805 (T / A / V) | text ≈ zero and mean; audio below zero and mean; visual highest (no paired test) | visual higher, audio lower (no paired test) |
| Behavioral ρ, pooled ↑ (G5 FAIL) | +0.112 / +0.201 / +0.235 (mild / medium / severe) | above zero and noise at medium and severe; below mean at severe | ≈ at every severity |

- **The all-RQ version adds RQ2.**
  - Target change and drift: better than random, with label-based values undefined for the conventional
    interventions (G2 PASS).
  - Leakage: not lower than random for the visual target (G3 FAIL).
- **No intervention is best on every dimension.**

## Gate outcomes so far

| Gate | Prompt | Outcome |
|---|---|---|
| SR1 alignment | P02 | FAIL under pre-registered criteria → resolved by supervisor decision (#3) |
| P15 inspection soundness | P15 | unsound → closed, not passed (supervisor decision, 2026-10-27, #16) |
| G1 distribution shift | P16 | **PASS** |
| G2 semantic minimality | P17 | **PASS** (recorded; audio margin narrow) |
| G3 cross-modal leakage | P18 | **FAIL** (recorded, not blocking, decision 3) |
| G4 attribution stability | P20 | **PASS** |
| — (Phase 6 has no gate) | P21–P23 | descriptive, pre-registered |
| G5 behavioral validity | P25 | **FAIL** (blocked, then recorded by decision 7; H4 not supported) |
| — (P24, P26 have no gate) | P24, P26 | pre-registered, descriptive |

## Open concerns

1. **The behavioral evidence rests on text.** Audio and visual occlusion barely change the frozen model's error
   (P24), so ρ within visual is ≈ 0 for every method, and the pooled ρ is driven mostly by text. This caveat goes with
   every RQ4 statement (decision 7).
2. **One corruption family.** Temporal occlusion removes information, as mean replacement does, whereas the proposed
   and random replacements insert another sample's information. That may favour mean replacement in kind. It was not
   tested, and it does not change G5.
3. **Not distinguishable from random training replacement** on behavioral correlation (P25), CMC (P19), agreement
   with learned weights (P23) and, in the integrated table, on most rows. The selection constraints have not visibly
   added validity beyond "use a real training sample".
4. **G6 (P28) still blocks.** The CMU-MOSEI validation repeats the evaluation with the CH-SIMS method and thresholds
   frozen. A FAIL or NEEDS-JUDGEMENT there takes the BLOCKED path.
5. **Carried over:** the G3 visual leakage result (all-RQ), RQ2 excluded from the main paper, the weak learned-weight
   reference (Phase 6), and P20's open concerns.

## Decisions needed from the supervisor

None blocking. G5 has been decided (decision 7). P27 (statistical analysis) is next, then P28 (CMU-MOSEI, Gate G6).
For awareness:
- whether the integrated table (S4) should appear in the main paper as well as the supplement. It is currently
  supplementary only, as planned.
