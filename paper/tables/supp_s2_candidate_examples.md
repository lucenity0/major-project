# Supplementary S2 — Candidate counterfactual examples

**Purpose:** Original vs selected candidate

**Filled by:** P14, P15 · **Source:** problem statement §6 Experiment 6

Values are copied from the owning prompt's `results/` output. Format: mean ± std (seeds) or estimate [95% CI]. Leave a cell as `—` if not applicable and explain below.

| **Target** | **Original ID** | **Candidate ID** | **Original label** | **CF label** | **Distance** | **Matching score** |
|----|----|----|----|----|----|----|
| Text | `video_0046$_$0053` | `video_0045$_$0099` | -0.2 | +0.8 | 26.92 | 0.785 |
| Text | `video_0055$_$0030` | `video_0055$_$0029` | -0.8 | +1.0 | 40.54 | 0.577 |
| Audio | `video_0029$_$0001` | `video_0029$_$0014` | -0.2 | +0.6 | 5.69 | 0.761 |
| Audio | `video_0045$_$0051` | `video_0045$_$0027` | +0.0 | +0.4 | 4.87 | 0.818 |
| Visual | `video_0031$_$0020` | `video_0031$_$0031` | -0.4 | +1.0 | 43.44 | 0.267 |
| Visual | `video_0048$_$0003` | `video_0023$_$0001` | -1.0 | +0.6 | 18.15 | 0.794 |

## Notes

- **Examples:** 2 test originals per target modality, drawn with a fixed seed (`derive_seed(0, "S2", modality)`), not
  chosen by quality.
- **Labels:** CH-SIMS unimodal annotations of the target modality, used as semantic supervision (not causal ground
  truth).
- **Distance:** Euclidean in the target modality's z-space.
- **Matching score:** exp(−d² / 2σ²), with σ the P13 median training distance.
- **Method** (`distribution_preserving_counterfactual_msa/interventions/CANDIDATE_SPEC.md`, pre-registered): the candidate
  is a training sample
  - whose target label lies on the opposite side of the original's probe-estimated attribute by at least 0.4
  - whose non-target labels lie within 0.4 of the original's probe estimates
  - with matching length/duration and, for visual, valid face tracking
  - from the same source video when possible
  - and nearest in z-space
- **Test-set selection statistics:**
  - text: same video 51%, weak match 19%, median distance 34.3 vs 38.9 for a random training sample.
  - audio: same video 39%, weak match 13%, median distance 5.7 vs 7.7 for a random training sample.
  - visual: same video 47%, weak match 23%, median distance 17.9 vs 27.8 for a random training sample.
- **P15 manual inspection:** 100 pairs per modality from training and validation originals, with two pre-registered
  results. Both are **unsound**. The supervisor closed P15 as not passed (2026-10-27), and the outcome stays unsound
  as a reported negative result. RQ2 is excluded from the main paper. A post-hoc scale-direction check
  (`results/p15_manual_inspection/scale_direction_check.md`) found no sign that the evaluator used the scale backwards,
  so no rating was reversed.
  - **Mandarin-fluent evaluator** (`results/p15_manual_inspection/evaluator_report.md`, Amendment 2): all 300 pairs
    under the original protocol.
    - Unsuccessful: text 93%, audio 96%, visual 90%, so all three are **unsound**.
    - The target attribute changed in almost every pair (C1 yes 96–98%). Unrelated content (C2) and nuisance factors
      (C3) were mostly not preserved.
  - **Second rater, not a Mandarin speaker** (`results/p15_manual_inspection/report.md`, Amendment 1):
    - **Visual:** 96% unsuccessful, so **unsound**. C4, cross-modal inconsistency, was "no" in 93 pairs.
    - **Audio** (non-semantic aspects only): 45% unsuccessful, so NEEDS-JUDGEMENT.
    - **Text:** not inspected.
  - **Visual agreement between the raters:** both call the same 87 pairs unsuccessful, but κ on the overall class is
    0.09 [−0.07, 0.39], and per criterion it is 0.07–0.17.
  - The example rows above are seeded draws from the test set and were not part of the inspected sample.
