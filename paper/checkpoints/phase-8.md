# Supervisor checkpoint — after Phase 8

**Evidence required (protocol):** "Statistical analysis, external validation, qualitative audit, and reproducibility
checklist."

**Status: all four present. This is the final checkpoint: prompts P00–P30 are complete.**
- **Statistical analysis (P27):** the pre-registered p-values, multiplicity correction and effect sizes, and the
  hypothesis verdicts. All 401 earlier numbers were reproduced exactly.
- **External validation (P28):** CMU-MOSEI with the CH-SIMS method and thresholds frozen. Gate G6 is
  **NEEDS-JUDGEMENT**, recorded as is, and the generalization claim is narrowed (decision 8).
- **Qualitative audit (P29):** examples drawn by a rule fixed in advance. 48 examples for the main paper, 84 for the
  all-RQ version.
- **Reproducibility checklist (P30):** 49 pre-registered items. **44 PASS, 3 FAIL, 2 NOT APPLICABLE.** No failure
  touches a result, a gate or a stopping rule. One rounding slip in Table 2 was corrected.
- **Main version:** RQ1, RQ3 and RQ4 (`paper/rq_summaries/RQ1.md`, `RQ3.md`, `RQ4.md`). **All-RQ version:** adds RQ2
  (`RQ2.md`).

## Statistical analysis (P27)

Sources: `paper/experiment_log/P27.md`; `distribution_preserving_counterfactual_msa/results/p27_statistical_analysis/report.md`
(main) and `all_rq/report.md`; plan `analysis/STATISTICAL_ANALYSIS_PLAN.md` (commit `7845147`, pushed before any
statistic).

- **What was tested.** Only the comparisons each gate had fixed in advance: 61 confirmatory tests.
  - Bootstrap p-values come from the same 1,000 paired resamples behind every CI.
  - Holm correction is applied within each hypothesis family.
  - Effect sizes are paired d_z, with CIs.
  - Rankings use both Spearman and Kendall.
- **Verdicts:**

| Hypothesis | Gate | Verdict | Key evidence |
|---|---|---|---|
| H1 distribution shift (RQ1) | G1 PASS | **supported** | all 9 ΔMMD² < 0, p ≤ 0.002 each, Holm p = 0.030. The proposed replacement removes 66–99.9% of the conventional MMD². |
| H3 seed stability (RQ3) | G4 PASS | **supported** (for random seeds) | PA 0.813 [0.798, 0.828]. Proposed − mean +0.037 [+0.020, +0.055], d_z +0.19 (small). |
| H4 behavioral validity (RQ4) | G5 FAIL | **not supported** | Proposed − mean at severe −0.064, p = 0.012, Holm p = 0.17. No Δρ survives Holm in either direction. |
| H2 semantic minimality / leakage (all-RQ only) | G2 PASS, G3 FAIL | **not supported** | Visual → text +0.020 [+0.006, +0.034] and visual → audio +0.040 [+0.015, +0.064] are higher than random, and stay so after Holm. |

- **Final performance** (test, mean ± std over seeds 0–4): frozen T+A+V MAE 0.399 ± 0.004, r 0.668 ± 0.008. This
  is reported for context. SR7: accuracy was never optimized.

## External validation (P28)

Sources: `paper/experiment_log/P28.md`; `results/p28_external_mosei/report.md`;
`paper/tables/table_10_external_validation.md`; spec `analysis/EXTERNAL_MOSEI_SPEC.md` and G6 criterion (commit
`96679ee`, pushed before any MOSEI feature, model or statistic).

| Rule | MOSEI evidence | Outcome |
|---|---|---|
| R1 = G1 rule | 9 of 9 ΔMMD² significantly lower. The secondary k-NN check fails: visual proposed − zero is +2.100 [+2.080, +2.122]. | NEEDS-JUDGEMENT |
| R2 = G4 rule | PA 0.833 [0.829, 0.837]. Above zero +0.104, mean +0.068 and noise +0.142. | PASS |
| **G6** | | **NEEDS-JUDGEMENT**, recorded as is (decision 8, #29) |
| G5 rule (reported) | Proposed ρ below zero and mean at every severity | FAIL |

- **Narrowed claim (decision 8):**
  - The primary distribution-shift result (9/9) and seed stability reproduce.
  - The k-NN failure is explained post hoc by 119 all-zero visual training rows in the release. It is a limitation of
    that measure, not evidence that zero masking is natural.
  - Behavioral validity does not reproduce.
- **Always stated with it:** MOSEI has no unimodal labels, so the candidate rule uses the multimodal label, and MOSEI
  tests a weaker variant of the method.
- **Proposed vs random is mixed.** It is indistinguishable on CH-SIMS, but has a small significant advantage on MOSEI
  (stability +0.062, CMC–corruption ρ +0.053).

## Qualitative audit (P29)

Sources: `paper/experiment_log/P29.md`; `results/p29_qualitative_analysis/report.md` (main) and `all_rq/report.md`;
rule `analysis/QUALITATIVE_SELECTION_SPEC.md` (commit `7f24c6f`, pushed before any example was selected); figure F9.

- **Selection.** For each criterion and stratum, 3 seeded random draws were taken from the top decile and 3 from the
  bottom decile of the test pool. The criteria are CMC, distribution shift and weight–contribution gap (main), plus
  intervention success and leakage (all-RQ). That gives 48 examples (main) and 84 (all-RQ). Every pool, threshold,
  seed and draw is published, so there was no cherry-picking.
- **What the examples show (descriptive only):**
  - The replacement's effect on the error is two-sided: in 29–47% of rows the CMC is negative.
  - The most unusual-looking replacements do not go with large CMC.
  - Only half of the audio replacements succeed by the label rule (72% for text and visual).
- **Open question (carried from P29):** should a Mandarin-speaking reader review the 84 examples? Their content has
  not been read or listened to by anyone yet.

## Reproducibility checklist (P30)

Sources: `paper/experiment_log/P30.md`; `results/p30_reproducibility_audit/report.md` and `checklist.json`; figures
`figures/p30_reproducibility_audit/checklist_overview.png` and `preregistration_timeline.png`; checklist
`analysis/AUDIT_CHECKLIST.md` (commit `9bb6dbc`, pushed before the audit code existed).

| Category (prompt wording) | Items | Final |
|---|---|---|
| A. Data leakage | A1–A6 | 6 PASS |
| B. Test-set tuning | B1–B5 | 5 PASS |
| C. Candidate leakage | C1–C4 | 4 PASS |
| D. Inconsistent preprocessing | D1–D4 | 4 PASS |
| E. Random seeds | E1–E4 | 3 PASS, 1 N/A (no retraining of frozen models) |
| F. Missing experiment logs | F1–F5 | 4 PASS, **1 FAIL (F4)** |
| G. Undocumented thresholds | G1–G3 | 3 PASS |
| H. Inconsistent feature extraction | H1–H6 | 5 PASS, 1 N/A (imputation never fires) |
| I. Accidental reuse of RAMWN/TG-RAMWN artifacts | I1–I5 | 4 PASS, **1 FAIL (I2)** |
| J. Repository ground rules | J1–J3 | 3 PASS |
| K. Transcription and integrity | K1–K4 | 3 PASS (K1 after correction), **1 FAIL (K4)** |

- **Verified by recomputation, not by reading:**
  - **Rebuilt exactly.** The CH-SIMS features were rebuilt bit for bit from the release.
  - **Test labels never used to choose a replacement.** The proposed and random replacements were re-chosen with
    every test label scrambled. They came out byte-identical, for all 6,837 CH-SIMS and 19,590 MOSEI rows.
  - **Same predictions.** The frozen and intervened predictions match within 5e-8, on CPU and for 5 seeds.
  - **Same statistics.** P19's 21 CIs, the reuse cut-off, every probe and every training statistic match exactly.
  - **Pre-registered first.** Every governed result run started after its pre-registration.
  - **Files untouched.** All 248 recorded checksums match.
- **The three FAILs**, all reported as found:
  - **F4:** P28's MOSEI data audit ran on uncommitted code. The committed code reproduces its output exactly.
  - **I2:** the P15 Word-report builder inserts the project's own folder into `sys.path`. It imports nothing from
    outside the repository.
  - **K4:** P15's evaluator files were edited after the closure, to replace the evaluator's name (privacy). The 300
    ratings are identical.
- **Table 2 correction (P27's flag).** Text Acc-2 was shown as 0.754 ± **0.007**, while the stored std is 0.00649.
  It was corrected to **0.006** in Table 2, and in the two copies of that row, in the P08 log and the Phase 0–1
  checkpoint. Each change has a dated note. No other cell differed, out of 70 + 5 × 32 checked.

## Gate outcomes (final)

| Gate | Prompt | Outcome |
|---|---|---|
| SR1 alignment | P02 | FAIL under pre-registered criteria → resolved by supervisor decision (#3) |
| P15 inspection soundness | P15 | unsound → closed, not passed (decision 1, #16) |
| G1 distribution shift | P16 | **PASS** |
| G2 semantic minimality | P17 | **PASS** (all-RQ; recorded, not blocking) |
| G3 cross-modal leakage | P18 | **FAIL** (all-RQ; recorded, not blocking) |
| G4 attribution stability | P20 | **PASS** |
| G5 behavioral validity | P25 | **FAIL** (recorded by decision 7; H4 not supported) |
| G6 external validation | P28 | **NEEDS-JUDGEMENT** (recorded by decision 8; claim narrowed) |
| — reproducibility audit | P30 | no gate. 44 PASS, 3 FAIL, 2 N/A. No stopping-rule violation. |

**Main-paper claim** (decisions 7 and 8):
- Replacing a modality with a real training sample, instead of zeros, the mean or noise, keeps the representation
  close to the natural distribution (G1) and gives more seed-stable modality rankings (G4).
- The targeted counterfactual selection is not distinguishable from a random training replacement on CH-SIMS.
- Its contribution estimates do not track controlled-corruption sensitivity better than mean replacement (G5).
- Audio and visual occlusion barely change the error (P24), so the CMC–sensitivity relationship rests mostly on text.

## Open concerns

1. **The behavioral evidence rests on text** (P24/P25), and **G5 fails** on both datasets. The narrowed RQ4 claim
   has to say so.
2. **Not distinguishable from random on CH-SIMS.** The selection constraints add no visible validity beyond "use a
   real training sample". MOSEI shows a small advantage, but tests a weaker variant.
3. **The CH-SIMS split is at clip level.** 58 of 60 videos are in train and test, so the same-video candidate stage
   can draw a training clip from a test clip's film. Test labels are never used, but test speakers and scenes are not
   unseen. This belongs in the limitations.
4. **P15 stays unsound.** No human has yet reviewed the content of the qualitative examples (P29).
5. **Record-keeping FAILs in P30** (F4, I2, K4). They change no result. A team decision could tidy them for the
   archive (see below), but P30 changed nothing beyond the rounding correction.

## Decisions needed from the supervisor

None blocking. The protocol is complete. For awareness:
- **P29's question.** Should a Mandarin-speaking reader review the 84 qualitative examples, as a descriptive addition
  that changes no selection?
- **P30's three FAIL items.** Whether to accept them as reported, or have the team tidy two of them for the archive:
  - commit a note on P28's data-audit provenance
  - replace the `sys.path` insert in the P15 report builder with a module run
  K4 needs no action: the redaction protected the evaluator's privacy.
- **The reproducibility checklist in the paper.** Whether the 49-item checklist should appear as a supplementary
  table (proposed: Supplementary S5).
