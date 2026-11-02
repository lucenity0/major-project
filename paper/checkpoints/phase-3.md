# Supervisor checkpoint — after Phase 3

**Evidence required (protocol):** "Precisely defined proposed intervention and documented candidate-selection
constraints."

**Status: present.**
- **Defined in advance:** the intervention and every selection constraint were written down and pushed before any
  candidate was generated (P14, `adb8490`).
- **Gate G1 passes:** the proposed intervention reduces distribution shift relative to zero, mean and noise in
  every modality (P16).
- **P15 failed:** the human inspection found the replacements unsound. The supervisor closed it as a recorded
  negative result (decision of 2026-10-27).

## Precisely defined proposed intervention

- **Specification:** `distribution_preserving_counterfactual_msa/interventions/CANDIDATE_SPEC.md`, pre-registered
  before generation. Implemented in `interventions/counterfactual.py`.
- **What it does:** for original x and target modality m, the pooled representation r_m(x) is replaced by r_m(c) of a
  naturally occurring **training** sample c. The other two modalities are unchanged, and the frozen baseline gives
  ŷ_CF,m. No generative model is involved, and nothing is added from RAMWN/TG-RAMWN (SR6).
- **Output:** every usable original has a candidate in every modality (train, valid, test), and no original is left
  without one. `results/p14_candidate_replacements/candidates.csv` (sha256 `0233cc85…`) logs, per original and
  modality: candidate, stage, distance, matching score, weak-match flag, direction and eligible-pool size, plus a
  seeded random-replacement reference.
- **Reproducible:** a re-run reproduces `candidates.csv` byte for byte, including under the pandas 3.0.5 environment
  change (P15).

## Documented candidate-selection constraints

All are from `CANDIDATE_SPEC.md` §2–§5. Thresholds were chosen on training and validation evidence only
(`results/p14_candidate_replacements/spec_evidence.json`).

| ID | Constraint | Value |
|---|---|---|
| H1 | Pool | the 1,367 usable training rows, excluding x and exact duplicates of x. No validation or test sample is ever a candidate |
| H2 | Target attribute changes | the candidate's training label lies on the opposite side of x's **probe-estimated** attribute, by at least δ = 0.4 |
| H3 | Nuisance match | text: token-count ratio in [0.5, 2]; audio and visual: duration ratio in [0.5, 2]; visual: not degenerate |
| H4 | Non-target attributes kept | \|l_k(c) − ŝ_k(x)\| ≤ ε = 0.4 for both k ≠ m (ε by a rule fixed before the evidence ran) |
| C | Context | same source video preferred (stage S1) |
| — | Ranking | nearest in the z-space of modality m. Fallbacks S2–S5 relax context, then H4, then H3 |

- **Original's labels never used.** Selection reads only frozen train-only ridge probes (validation r: text 0.70,
  audio 0.09, visual 0.55), so validation and test annotations cannot leak into selection (SR2). The CH-SIMS unimodal
  labels are used as semantic supervision (SR5).
- **Reuse allowed and reported.** Candidate reuse is allowed. The "highly reused" cut-off was pre-registered in P16
  from training and validation reuse only (`analysis/GATE_CRITERIA.md`, `e8d3d44`), before any P16 test result.

## Evidence on the intervention so far

**P15 (human inspection): unsound, closed by supervisor decision.** Percentage unsuccessful:

| Rater | Text | Audio | Visual |
|---|---:|---:|---:|
| Mandarin-fluent evaluator | 93% | 96% | 90% |
| Saanvi | not inspected | 45% (non-semantic aspects) | 96% |

The candidate almost always changes the target attribute (C1), but rarely keeps unrelated content, nuisance factors or
cross-modal consistency. Details: `paper/experiment_log/P15.md`.

**P16 (distribution shift): G1 PASS.** MMD² [95% CI] on the 457 test rows
(`results/p16_compare_distribution_shift/report.md`, `paper/tables/table_04_distribution_preservation.md`):

| Intervention | Text | Audio | Visual |
|---|---|---|---|
| Zero | 0.4836 [0.4793, 0.4896] | 1.4531 [1.4366, 1.4709] | 1.5703 [1.5490, 1.5916] |
| Mean | 0.0530 [0.0516, 0.0565] | 0.0615 [0.0578, 0.0671] | 0.0935 [0.0848, 0.1046] |
| Noise (medium) | 0.0294 [0.0297, 0.0309] | 0.0339 [0.0324, 0.0372] | 0.0852 [0.0831, 0.0901] |
| **Proposed** | **0.0089** [0.0085, 0.0125] | **0.0115** [0.0099, 0.0158] | **0.0021** [0.0014, 0.0065] |
| Random training (reference) | 0.0005 [0.0015, 0.0031] | −0.0006 [0.0000, 0.0031] | −0.0004 [−0.0001, 0.0048] |

- **Primary differences:** all 9 paired differences, proposed − zero/mean/noise, are significantly < 0.
- **Secondary (k-NN shift):** proposed is significantly lower than zero and noise in every modality.
- **Reuse sensitivity:** excluding highly reused candidates (36–48 test rows per modality) gives the same pattern.

## Gate outcomes so far

| Gate | Prompt | Outcome |
|---|---|---|
| SR1 alignment | P02 | FAIL under pre-registered criteria → resolved by supervisor decision (#3) |
| P15 inspection soundness | P15 | unsound → closed, not passed, by supervisor decision (2026-10-27, #16) |
| **G1** distribution shift | P16 | **PASS** |

## Open concerns

1. **The proposed shift is lower, not zero.** It exceeds a random training replacement and natural validation–test
   variation. In text and audio it is also above mild noise. Two plausible contributors (not tested):
   - the deliberate sentiment flip
   - candidate reuse, which accounts for 16–32% of the proposed MMD² according to the sensitivity analysis
2. **Hubness, worst in audio.** One audio candidate serves 10.3% of test originals, and the top 10 serve 44%.
3. **Semantic minimality (P15 negative).** The replacements change more than the target attribute. P17 and P18 test
   this quantitatively, recorded but non-blocking (G2/G3, supervisor decision 3). RQ2 stays out of the main paper.
4. **Weak audio probe** (validation r = 0.09). The direction of audio counterfactuals is often near-arbitrary. This is
   a declared limitation.
5. **Implementation bug found and fixed in P16.** The k-NN leave-one-out (P14) recognised the row itself by an exact
   zero distance, which rounding usually prevents. It was fixed before use and documented in
   `analysis/SHIFT_METRICS.md`. P13 is unaffected (bit-identical).
6. **Table 4's "Overall MMD" column is "—".** No aggregate was pre-registered, and the protocol forbids composite
   scores. If the supervisor wants one, it needs its own definition first.

## Decisions needed from the supervisor

None blocking. P17 (G2, recorded) is next.
