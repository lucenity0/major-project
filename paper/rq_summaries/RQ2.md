# RQ2 — Semantic minimality and cross-modal leakage

Prompts: P14 (candidate replacements), P15 (human inspection), P17 (semantic minimality, Gate G2), P18 (cross-modal
leakage, Gate G3). **All-RQ version only.** The supervisor excluded RQ2 from the main paper on 2026-10-27 (#16,
decision 2). If RQ2 is ever reported, P15 is reported with it.

## Question and hypothesis

- **RQ2.** Can a distribution-preserving counterfactual intervention change the intended modality-level sentiment
  attribute while preserving unrelated information?
- **H2.** The proposed intervention changes the target modality sentiment attribute while producing smaller
  unintended changes in non-target modality semantics.

## The answer in plain words

Partly, and only on some measures. The method replaces one part of a recording (the words, the voice or the face) with
the same part from a training recording that carries a different sentiment.
- **Ratings:** CH-SIMS gives separate sentiment ratings for words, voice and face. By these ratings the replacement
  does change the intended sentiment, much more than a random replacement for words and face and only a little more
  for voice. The ratings of the other two parts stay closer to the original than with a random pick (Gate 2 passed).
- **People:** human raters who watched and listened to the pairs found that the replacement almost always changes the
  intended sentiment, but usually also changes what is said, the person or setting, or how face, voice and words fit
  together (P15, about 9 in 10 unsuccessful).
- **Simple predictors:** these guess, from one part, the sentiment of the other parts. Replacing the face moved those
  guesses more than a random replacement did (Gate 3 failed).

So H2 is supported only for the CH-SIMS ratings, not by the human raters, and not for face leakage. Taken together
the evidence does not support H2. This is reported as a negative result.

## Key evidence

All on the 457 CH-SIMS test rows, 95% CIs from 1,000 paired bootstrap resamples, proposed vs random training
replacement (CANDIDATE_SPEC §7). CH-SIMS annotations are semantic supervision, not causal ground truth.

**Target change and non-target drift** (P17, Table 5; mean |Δ annotation|, labels in [−1, 1]):

| Target | Target change: proposed | random | Drift (proposed) | Drift (random) |
|---|---|---|---|---|
| Text | 1.100 [1.053, 1.147] | 0.698 [0.653, 0.744] | audio 0.558 [0.524, 0.594]; visual 0.490 [0.455, 0.526] | 0.709; 0.783 |
| Audio | 0.820 [0.770, 0.866] | 0.747 [0.699, 0.795] | text 0.402 [0.369, 0.434]; visual 0.553 [0.515, 0.594] | 0.738; 0.811 |
| Visual | 1.149 [1.097, 1.202] | 0.832 [0.776, 0.890] | text 0.378 [0.347, 0.409]; audio 0.571 [0.536, 0.606] | 0.702; 0.732 |

**Cross-modal leakage** (P18, Table 6; mean |Δ frozen train-only probe prediction|):

| Target m | Into k | Proposed | Random | Proposed − random |
|---|---|---|---|---|
| Text | audio | 0.434 [0.409, 0.461] | 0.441 [0.410, 0.471] | −0.006 [−0.039, +0.025] |
| Text | visual | 0.265 [0.248, 0.283] | 0.294 [0.275, 0.313] | −0.029 [−0.051, −0.007] |
| Audio | text | 0.016 [0.015, 0.017] | 0.023 [0.021, 0.024] | −0.007 [−0.009, −0.005] |
| Audio | visual | 0.144 [0.132, 0.155] | 0.192 [0.178, 0.206] | −0.048 [−0.063, −0.034] |
| Visual | text | 0.193 [0.180, 0.207] | 0.174 [0.162, 0.185] | **+0.020 [+0.006, +0.034]** |
| Visual | audio | 0.305 [0.283, 0.328] | 0.266 [0.246, 0.286] | **+0.040 [+0.015, +0.064]** |

**Human inspection** (P15; 100 train/valid pairs per modality; share unsuccessful under the pre-registered rule):

| Rater | Text | Audio | Visual |
|---|---:|---:|---:|
| Mandarin-fluent evaluator | 93% | 96% | 90% |
| Saanvi (Amendment 1 scope) | not inspected | 45% (non-semantic aspects) | 96% |

## Gate outcomes

| Check | Prompt | Outcome |
|---|---|---|
| Inspection soundness | P15 | **unsound**, closed and not passed by the supervisor (2026-10-27) |
| G2: target change with limited non-target drift | P17 | **PASS**, 15 of 15 conditions. The narrowest is audio target change, +0.073 [+0.002, +0.143] |
| G3: cross-modal leakage acceptably small | P18 | **FAIL**, 3 of 6 conditions hold. Visual → text and visual → audio are significantly higher than random |

G2 and G3 are recorded and do not block (supervisor decision 3). The method was not changed after any of these
results (SR3).

## Caveats

1. **Three measures, three objects.**
   - P17 compares the **annotations** of the substituted training sample with the original's.
   - P18 measures what the **transplanted representation** carries about the other modalities.
   - P15 judges the **actual clips**.

   They can disagree without contradiction, and they do.
2. **Annotations are semantic supervision, not ground truth** (SR5). A lower drift than random is not "no drift":
   0.38–0.57 on a [−1, 1] scale.
3. **Audio is weak throughout.**
   - The audio selection probe has validation r = 0.09.
   - The audio target change beats random only narrowly, and not once highly reused candidates are excluded.
   - The audio cross-modal probes are nearly uninformative (r 0.07, 0.17), so the two passing audio leakage conditions
     say little.
4. **The leakage measure is confounded with the intended change.** CH-SIMS sentiment is correlated across modalities,
   so a probe of another modality partly moves with the deliberately changed target attribute. The measure cannot
   separate the two. This was not tested further (no unplanned analysis). It is a limitation of the measure, not a
   reason to discount the result.
5. **Conventional interventions are not "better" on leakage.** Their leakage is often lower, but they remove
   information rather than replace it, and the measure counts removal too. RQ2 cannot be judged against them on
   annotations at all, because they substitute no natural sample.
6. **Candidate reuse (hubness)** is substantial, especially in audio. In the pre-registered sensitivity analyses, two
   conditions lose significance: the audio target change of G2 (that reading would become NEEDS-JUDGEMENT) and the
   text → visual leakage of G3 (that reading stays FAIL). The visual leakage result is unchanged.
7. **No causal claim** (SR4). Every quantity here is an agreement diagnostic between the original and its replacement.
