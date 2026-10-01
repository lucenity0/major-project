# Prompt map

How each protocol prompt (P00–P30) feeds the problem statement's experiments, paper tables/figures, research questions and decision gates.
Generated from `prompts/manifest.json`. Issue numbers are in `prompts/issues.json`.

| Prompt | Title | Phase | Experiment | Paper tables | Figures | RQ / H | Gate | Checkpoint | Flags |
|---|---|---|---|---|---|---|---|---|---|
| P00 | Create the standalone project | 0 | — | — | — | — | — |  |  |
| P01 | Audit CH-SIMS | 0 | Exp 1 | Table 1 | — | — | — |  | 🧑 human |
| P02 | Verify modality alignment | 0 | Exp 1 | — | — | — | SR1 |  |  |
| P03 | Build a fixed feature pipeline | 0 | Exp 2 | Supplementary S1 | — | — | — |  |  |
| P04 | Check feature quality | 0 | Exp 2 | Supplementary S1 | — | — | — |  |  |
| P05 | Train text-only baseline | 1 | Exp 3 | Table 2 | — | RQ-baseline | — |  |  |
| P06 | Train audio-only baseline | 1 | Exp 3 | Table 2 | — | RQ-baseline | — |  |  |
| P07 | Train visual-only baseline | 1 | Exp 3 | Table 2 | — | RQ-baseline | — |  |  |
| P08 | Train simple multimodal baseline | 1 | Exp 4 | Table 2 | — | RQ-baseline | — |  |  |
| P09 | Freeze the baseline | 1 | Exp 3, Exp 4 | — | — | — | — | Phase 0–1 |  |
| P10 | Zero masking | 2 | Exp 5 | Table 3 | — | RQ1 / H1 | — |  |  |
| P11 | Mean replacement | 2 | Exp 5 | Table 3 | — | RQ1 / H1 | — |  |  |
| P12 | Noise intervention | 2 | Exp 5 | Table 3 | — | RQ1 / H1 | — |  |  |
| P13 | Measure distribution shift | 2 | Exp 5, Exp 7 | Table 3 | F2 | RQ1 / H1 | — | Phase 2 |  |
| P14 | Build candidate counterfactual replacements | 3 | Exp 6 | Supplementary S2 | — | RQ2 | — |  | ⚠️ critical |
| P15 | Manually inspect candidate pairs | 3 | Exp 6 | Supplementary S2 | F9 | RQ2 | — |  | 🧑 human |
| P16 | Compare intervention distribution shift | 3 | Exp 7 | Table 4 | F2, F3 | RQ1 / H1 | G1 | Phase 3 |  |
| P17 | Test semantic minimality | 4 | Exp 8 | Table 5 | F4 | RQ2 / H2 | G2 |  |  |
| P18 | Test cross-modal leakage | 4 | Exp 9 | Table 6 | — | RQ2 / H2 | G3 | Phase 4 |  |
| P19 | Compute CMC | 5 | Exp 10 | Table 7 | F5 | RQ3 | — |  |  |
| P20 | Measure attribution stability | 5 | Exp 11 | Table 8 | — | RQ3 / H3 | G4 | Phase 5 |  |
| P21 | Train a simple gating model | 6 | Exp 12 | Supplementary S3 | — | RQ3 | — |  |  |
| P22 | Train a simple attention model | 6 | Exp 12 | Supplementary S3 | — | RQ3 | — |  |  |
| P23 | Compute Weight–Contribution Gap | 6 | Exp 12 | Supplementary S3 | F6, F7 | RQ3 | — | Phase 6 |  |
| P24 | Create controlled modality corruption | 7 | Exp 13 | — | — | RQ4 / H4 | — |  |  |
| P25 | Compare CMC with corruption sensitivity | 7 | Exp 13 | Table 9 | F8 | RQ4 / H4 | G5 |  |  |
| P26 | Build the integrated intervention-quality table | 7 | Exp 14 | Supplementary S4 | — | RQ1–RQ4 | — | Phase 7 |  |
| P27 | Statistical analysis | 8 | §7 | — | — | H1–H4 | — |  |  |
| P28 | External validation on CMU-MOSEI | 8 | Exp 15 | Table 10 | — | Generalization | G6 |  | 🧑 human |
| P29 | Qualitative analysis | 8 | — | — | F9 | — | — |  |  |
| P30 | Reproducibility audit | 8 | — | — | — | — | — | Phase 8 |  |

## Decision gates (problem statement §10)

| Gate | Question | If not satisfied | Evaluated in |
|---|---|---|---|
| G1 | Does the proposed intervention reduce distribution shift? | Redesign intervention. | P16 |
| G2 | Does it change the target attribute with limited non-target drift? | Redesign semantic constraints. | P17 |
| G3 | Is cross-modal leakage acceptably small? | Improve candidate matching. | P18 |
| G4 | Is attribution stable? | Investigate intervention variance. | P20 |
| G5 | Does CMC relate to corruption sensitivity? | Reconsider contribution validity. | P25 |
| G6 | Does the phenomenon reproduce on MOSEI? | Narrow generalization claims. | P28 |
| SR1 | Is modality alignment correct? (stopping rule) | Stop the experiment; do not repair silently. | P02 |

## Supervisor checkpoints (protocol)

| Checkpoint | Closing prompt | Evidence required |
|---|---|---|
| After Phase 0–1 | P09 | Dataset audit, alignment report, fixed features, unimodal and multimodal baseline. |
| After Phase 2 | P13 | Evidence that conventional interventions can create measurable distribution shift. |
| After Phase 3 | P16 | Precisely defined proposed intervention and documented candidate-selection constraints. |
| After Phase 4 | P18 | Evidence on target semantic change, non-target drift, and cross-modal leakage. |
| After Phase 5 | P20 | CMC estimates and attribution stability results. |
| After Phase 6 | P23 | Weight–contribution agreement/disagreement analysis. |
| After Phase 7 | P26 | Behavioral relationship between CMC and controlled corruption sensitivity. |
| After Phase 8 | P30 | Statistical analysis, external validation, qualitative audit, and reproducibility checklist. |

## Figures (problem statement §9)

| ID | Figure | Produced by |
|---|---|---|
| F1 | Overall framework diagram | Paper writing (after the final prompt) |
| F2 | Original versus intervened modality distribution | P13, P16 |
| F3 | Distribution-shift comparison | P16 |
| F4 | Target semantic change versus non-target drift | P17 |
| F5 | Counterfactual contribution distributions | P19 |
| F6 | Learned modality weight versus counterfactual contribution | P23 |
| F7 | Weight–Contribution Gap distribution | P23 |
| F8 | Counterfactual contribution versus corruption sensitivity | P25 |
| F9 | Representative valid versus invalid counterfactual examples | P15, P29 |
