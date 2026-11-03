# Supervisor checkpoint — after Phase 4

**Evidence required (protocol):** "Evidence on target semantic change, non-target drift, and cross-modal leakage."

**Status: present, with mixed results.**
- **Gate G2 (P17) passed:** the proposed replacement changes the target annotation more than a random replacement
  and keeps the non-target annotations closer. The audio margin is narrow.
- **Gate G3 (P18) failed:** the visual replacement carries more change in text- and audio-associated information than
  a random replacement does.
- **Both recorded, neither blocking.** Under supervisor decision 3 (#16), G2 and G3 do not block. RQ2 is excluded
  from the main paper and kept for the all-RQ version (decision 2).
- **P15** (human inspection, unsound) is reported with RQ2.

## Target semantic change

Source: P17. `paper/experiment_log/P17.md`, `results/p17_semantic_minimality/report.md`,
`paper/tables/table_05_semantic_minimality.md`.

- **Measure.** Mean |l_m(c) − l_m(x)| of the CH-SIMS unimodal annotations (semantic supervision, not ground truth),
  over 457 test rows, with 95% paired-bootstrap CIs.

| Target | Proposed | Random training (reference) | Proposed − random |
|---|---|---|---|
| Text | 1.100 [1.053, 1.147] | 0.698 [0.653, 0.744] | +0.402 [+0.338, +0.465] |
| Audio | 0.820 [0.770, 0.866] | 0.747 [0.699, 0.795] | **+0.073 [+0.002, +0.143]** |
| Visual | 1.149 [1.097, 1.202] | 0.832 [0.776, 0.890] | +0.318 [+0.243, +0.390] |

- **Sign-flip rate** of the target annotation (descriptive): 0.915 / 0.678 / 0.814, against 0.632 / 0.624 / 0.608 for
  random.
- **Audio is weak.** The audio difference loses significance in the pre-registered reuse sensitivity analysis:
  +0.020 [−0.050, +0.091].

## Non-target drift

Source: P17. Mean |l_k(c) − l_k(x)| for k ≠ m:

| Target | Drift (proposed) | Drift (random) | Proposed − random |
|---|---|---|---|
| Text | audio 0.558, visual 0.490 | 0.709, 0.783 | −0.151 [−0.201, −0.100]; −0.293 [−0.355, −0.228] |
| Audio | text 0.402, visual 0.553 | 0.738, 0.811 | −0.336 [−0.389, −0.282]; −0.259 [−0.326, −0.194] |
| Visual | text 0.378, audio 0.571 | 0.702, 0.732 | −0.325 [−0.374, −0.270]; −0.161 [−0.213, −0.107] |

- **Drift is reduced, not removed:** 0.38–0.57 on a [−1, 1] scale.
- **G2 PASS:** 15 of 15 conditions hold (target change above random, drift below random, target change above drift).

## Cross-modal leakage

Source: P18. `paper/experiment_log/P18.md`, `results/p18_cross_modal_leakage/report.md`,
`paper/tables/table_06_cross_modal_leakage.md`.

- **Measure.** Frozen ridge probes p_{m→k}, from modality m's representation to modality k's annotation, fitted on
  training rows only, with alpha chosen on validation. Leakage = mean |p_{m→k}(z_m(c)) − p_{m→k}(z_m(x))| over 457
  test rows.

| Target m | Into k | Proposed | Random | Proposed − random | Probe validation r |
|---|---|---|---|---|---:|
| Text | audio | 0.434 | 0.441 | −0.006 [−0.039, +0.025] n.s. | 0.54 |
| Text | visual | 0.265 | 0.294 | −0.029 [−0.051, −0.007] | 0.48 |
| Audio | text | 0.016 | 0.023 | −0.007 [−0.009, −0.005] | 0.07 |
| Audio | visual | 0.144 | 0.192 | −0.048 [−0.063, −0.034] | 0.17 |
| Visual | text | 0.193 | 0.174 | **+0.020 [+0.006, +0.034]** | 0.23 |
| Visual | audio | 0.305 | 0.266 | **+0.040 [+0.015, +0.064]** | 0.44 |

- **G3 FAIL.** 3 of 6 conditions hold, and 2 are significantly in the opposite direction. Validation and the reuse
  sensitivity analysis show the same visual pattern.
- **Conventional interventions** (descriptive): the proposed leakage is higher than zero, mean or noise-medium in 12 of
  18 comparisons. This measure counts the removal of information too, so a lower value does not mean that
  information is preserved (for example, mean replacement just sets every probe to its average).

## Human inspection (P15, closed as unsound)

| Rater | Text unsuccessful | Audio unsuccessful | Visual unsuccessful |
|---|---:|---:|---:|
| Mandarin-fluent evaluator | 93% | 96% | 90% |
| Saanvi (Amendment 1 scope) | not inspected | 45% (non-semantic aspects) | 96% |

The target attribute almost always changes (C1). Unrelated content, nuisance factors and cross-modal consistency are
rarely kept (C2–C4).

## Gate outcomes so far

| Gate | Prompt | Outcome |
|---|---|---|
| SR1 alignment | P02 | FAIL under pre-registered criteria → resolved by supervisor decision (#3) |
| P15 inspection soundness | P15 | unsound → closed, not passed (supervisor decision, 2026-10-27, #16) |
| G1 distribution shift | P16 | **PASS** |
| G2 semantic minimality | P17 | **PASS** (recorded; audio margin narrow) |
| G3 cross-modal leakage | P18 | **FAIL** (recorded, not blocking, decision 3) |

## Open concerns

1. **Three measures of RQ2 disagree.**
   - Annotations (G2) say the replacement is semantically targeted.
   - Human raters (P15) say it changes much more than the target.
   - The probes (G3) say the visual replacement shifts other-modality information more than chance.
   - These measure different things: the substituted sample's labels, the actual clips, and the transplanted
     representation. Together they do not support H2 as a whole.
2. **Visual leakage.** G3's "if not satisfied" action is "Improve candidate matching". Under decision 3 nothing was
   changed (SR3, and Claude never redesigns the method). Whether this matters for RQ3/RQ4 is for the supervisor.
3. **The leakage measure is confounded with the intended change.** Sentiment is correlated across modalities, so a
   probe of another modality partly moves with the deliberately changed target attribute. This is a limitation of the
   pre-registered measure. It was not tested further, to avoid unplanned analyses.
4. **Audio is weak everywhere.** The audio probes are near-uninformative (validation r 0.07–0.17 cross-modal, 0.09 own).
   The audio target change barely beats random (G2), and the audio leakage values are small for every intervention.
5. **Hubness.** One audio candidate serves 10.3% of test originals. In the sensitivity analyses, G2's audio target
   change and G3's text → visual condition lose significance. The G2 reading would become NEEDS-JUDGEMENT, and the G3
   reading stays FAIL.

## Decisions needed from the supervisor

None blocking. G2 and G3 are recorded under decision 3, and P19 (CMC) is next. For awareness:
- whether the G3 visual result should be mentioned in the main paper's limitations, since RQ2 is excluded there
- whether "improve candidate matching" is wanted at all; that would be a redesign, which only the supervisor can decide
