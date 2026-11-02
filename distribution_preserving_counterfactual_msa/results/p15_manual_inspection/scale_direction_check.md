# P15 — Scale-direction check (POST-HOC, NOT pre-registered)

P15 was closed, not passed, by supervisor decision (Phase 2 Review 2, 2026-10-27, #16). The supervisor allowed swapping yes↔no only if it were confirmed that the evaluator used the scale backwards. This check reproduces the evidence posted on #16. It **cannot change the P15 outcome**: nothing is reversed, re-scored or dropped, and the reversed readings below are hypothetical.

Inputs: `evaluator_results.csv` (evaluator, 300 pairs), `inspection_results.csv` (Saanvi, Amendment 1), `results/p14_candidate_replacements/candidates.csv` (`same_video`, `distance`). Run `scale_check_20261102T070239Z_seed0`.

## S1 — "no" share by candidate source (P14 `same_video`)

A same-video candidate should look and sound more similar, so C3 (nuisance minimal) should be "no" less often for same-video than for cross-video candidates. Reversed, the order would flip.

| Modality | Source | n | C3 "no" as rated | C3 "no" if reversed | C2 "no" as rated | C2 "no" if reversed |
|---|---|---:|---:|---:|---:|---:|
| text | same-video | 49 | 43% | 8% | 67% | 4% |
| text | cross-video | 51 | 94% | 0% | 94% | 0% |
| audio | same-video | 28 | 50% | 11% | 79% | 4% |
| audio | cross-video | 72 | 99% | 0% | 97% | 1% |
| visual | same-video | 48 | 71% | 6% | 77% | 15% |
| visual | cross-video | 52 | 92% | 2% | 92% | 4% |

## S2 — Median P14 feature distance by C3 rating

Distance is P14's original → candidate distance in the target modality's feature space (not comparable across modalities). As rated, the closest candidates should be the C3 "yes"s; reversed, they would be the "no"s.

| Modality | C3 yes | C3 partly | C3 no |
|---|---|---|---|
| text | 31.4 (n=4) | 35.5 (n=27) | 34.1 (n=69) |
| audio | 5.9 (n=3) | 6.2 (n=12) | 5.7 (n=85) |
| visual | 11.1 (n=4) | 16.7 (n=14) | 18.6 (n=82) |

## S3 — Visual agreement with Saanvi (n = 100)

| | C1 | C2 | C3 | C4 |
|---|---:|---:|---:|---:|
| as rated | 74% | 26% | 48% | 64% |
| evaluator reversed (yes↔no) | 10% | 38% | 13% | 9% |

## S4 — Class shares under hypothetical reversals (not applied)

| Reading | Modality | successful | partially successful | unsuccessful | rule would give |
|---|---|---:|---:|---:|---|
| as rated (the recorded result) | text | 1% | 6% | 93% | unsound |
| as rated (the recorded result) | audio | 0% | 4% | 96% | unsound |
| as rated (the recorded result) | visual | 0% | 10% | 90% | unsound |
| as rated (the recorded result) | **evaluator outcome** | | | | **unsound** |
| full reversal C1–C4 | text | 0% | 2% | 98% | unsound |
| full reversal C1–C4 | audio | 0% | 0% | 100% | unsound |
| full reversal C1–C4 | visual | 0% | 2% | 98% | unsound |
| full reversal C1–C4 | **evaluator outcome** | | | | **unsound** |
| C2–C4-only reversal | text | 51% | 38% | 11% | sound |
| C2–C4-only reversal | audio | 67% | 24% | 9% | sound |
| C2–C4-only reversal | visual | 60% | 25% | 15% | sound |
| C2–C4-only reversal | **evaluator outcome** | | | | **sound** |

## Comparison with the numbers posted on #16

| Item | Posted | Reproduced | Match |
|---|---|---|---|
| C3 'no' same-video text (%) | 43 | 43 | ✅ |
| C3 'no' same-video audio (%) | 50 | 50 | ✅ |
| C3 'no' same-video visual (%) | 71 | 71 | ✅ |
| C3 'no' cross-video text (%) | 94 | 94 | ✅ |
| C3 'no' cross-video audio (%) | 99 | 99 | ✅ |
| C3 'no' cross-video visual (%) | 92 | 92 | ✅ |
| visual median distance, C3 yes | 11.1 | 11.1 | ✅ |
| visual median distance, C3 partly | 16.7 | 16.7 | ✅ |
| visual median distance, C3 no | 18.6 | 18.6 | ✅ |
| visual agreement C1, as rated (%) | 74 | 74 | ✅ |
| visual agreement C3, as rated (%) | 48 | 48 | ✅ |
| visual agreement C4, as rated (%) | 64 | 64 | ✅ |
| visual agreement C1, reversed (%) | 10 | 10 | ✅ |
| visual agreement C3, reversed (%) | 13 | 13 | ✅ |
| visual agreement C4, reversed (%) | 9 | 9 | ✅ |
| full reversal: unsuccessful range (%) | [98, 100] | [98, 100] | ✅ |
| C2-C4-only reversal: outcome the rule would give | sound | sound | ✅ |

**All match: yes.**

## Reading

As rated, same-video candidates are judged more similar (fewer C3 "no"s) in all three modalities, and in visual the closer candidates get more C3 "yes"s, as expected for a correctly oriented scale (text and audio have too few C3 "yes"s for the distance ordering to say anything). The visual ratings also agree with Saanvi's far more often than a reversed reading would. A full reversal would make almost every pair unsuccessful (C1 becomes "no"). Only a C2–C4-only reversal would give "sound", and that is the reading the source and agreement checks rule out. The recorded outcome stays **unsound**.
