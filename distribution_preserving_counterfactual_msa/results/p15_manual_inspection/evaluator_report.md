# P15 — Mandarin-fluent evaluator (Amendment 2): results

Evaluator: Mandarin-fluent evaluator (a human; fluent in Mandarin). Claude did not rate any pair. Original protocol, all 300 pairs; classes computed from C1–C4 by the pre-registered rule.

Checks before scoring: complete, IDs, independence (rating span 1169 min): passed.

## Evaluator outcome (original protocol): **unsound**

Amendment 1 outcome (Saanvi; visual, and audio on non-semantic aspects only): **unsound**, unchanged. P15 stays BLOCKED; the supervisor decides.

| Modality | n | Successful | Partially successful | Unsuccessful | Outcome |
|---|---:|---:|---:|---:|---|
| text | 100 | 1% | 6% | 93% | unsound |
| audio | 100 | 0% | 4% | 96% | unsound |
| visual | 100 | 0% | 10% | 90% | unsound |

| Criterion | text yes / partly / no | audio yes / partly / no | visual yes / partly / no |
|---|---|---|---|
| c1_target_changes | 97 / 2 / 1 | 98 / 2 / 0 | 96 / 4 / 0 |
| c2_unrelated_minimal | 2 / 17 / 81 | 2 / 6 / 92 | 9 / 6 / 85 |
| c3_nuisance_minimal | 4 / 27 / 69 | 3 / 12 / 85 | 4 / 14 / 82 |
| c4_no_crossmodal_inconsistency | 8 / 21 / 71 | 6 / 17 / 77 | 10 / 25 / 65 |

## Agreement with Saanvi on visual (descriptive)

| | Cohen's κ [95% CI] | Observed agreement |
|---|---|---:|
| c1_target_changes | 0.11 [-0.02, 0.27] | 74% |
| c2_unrelated_minimal | 0.08 [0.02, 0.14] | 26% |
| c3_nuisance_minimal | 0.17 [0.06, 0.29] | 48% |
| c4_no_crossmodal_inconsistency | 0.07 [-0.03, 0.17] | 64% |
| overall | 0.09 [-0.07, 0.39] | 88% |

Soundness rule (pre-registered): unsuccessful ≤ 30% sound; > 50% unsound; otherwise NEEDS-JUDGEMENT.
