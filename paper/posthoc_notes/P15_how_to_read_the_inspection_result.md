# Post-hoc note: how to read the P15 inspection result (90–96% unsuccessful)

**Status: post-hoc, not pre-registered.** This was written after P15 was closed by supervisor decision (#16). It
changes no rating and no outcome. P15 stays **unsound**, and RQ2 stays out of the main paper (decisions 1 and 2 in
`CLAUDE.md`). It is context for the discussion and limitations sections.

Numbers: `distribution_preserving_counterfactual_msa/results/posthoc_notes/p15_rater.json`, produced by
`experiments/posthoc_p15_rater.py` from the committed P15 and P14 files. The "ignoring one criterion" numbers equal
those in the P15 supervisor report (`paper/supervisor/P15_inspection_report.docx`, Table 10).

## In plain words

A very high failure rate is what this method should be expected to get under these questions. The proposed method
does not edit the original clip. It swaps in a **whole different real clip**, about half the time from a different
video, which means a different person and room. The inspection asked whether the change was *minimal*, and a single
"no" on any of four questions failed the pair. A different sentence or a different person fails almost automatically.
The verdict "not minimal" is credible. The exact percentages are less precise than they look: there was one fast rater
for text and audio content, and the two raters agreed on the verdict but not on the reasons.

## Evidence that the evaluator discriminated (did not answer "no" to everything)

- **C1 "the sentiment changed" was answered yes** in 97% (text), 98% (audio) and 96% (visual) of pairs.
- **Same-video candidates were judged much more similar.** Share of pairs with both content (C2) and speaker/scene (C3)
  at least partly similar:

| | Same video | Different video |
|---|---|---|
| Text | 31% (n = 49) | 2% (n = 51) |
| Audio | 21% (n = 28) | 1% (n = 72) |
| Visual | 21% (n = 48) | 6% (n = 52) |

- **P14 agrees on the feature side.** Text candidates were only modestly closer than a random clip (median distance
  34.3 vs 38.9).
- **Saanvi independently** rated visual 96% unsuccessful, and the two raters agree on the verdict for 87 of 100 pairs.

## Reasons to treat the exact numbers with care

1. **Pace.** The median time between the evaluator's consecutive pairs was 16 s (interquartile range 12–29 s), and 183
   of 296 gaps were under 20 s. That time covers two clips and four questions. At this pace, ratings tend to be
   holistic ("a different clip, so no, no, no"): most unsuccessful pairs have three "no" answers (text 51 of 93, audio 67
   of 96, visual 61 of 90).
2. **The reasons don't agree.** Per-criterion κ between the two raters (visual) is 0.07–0.17. Saanvi failed pairs on
   C4, the evaluator on C2, C3 and C4.
3. **One rater for content.** Text and the content of speech were judged by one person, so no agreement can be measured.
4. **C4 is close to an identity question.** C4 asks whether the candidate face or voice "could be the person speaking
   in the original". A replacement from another video cannot satisfy that by construction, even when the two people
   look or sound alike. C3 already asks about *similarity* ("same or similar speaker").

## Sensitivity: unsuccessful pairs per 100 when one criterion is ignored

| Rater, modality | As scored | Ignoring C1 | Ignoring C2 | Ignoring C3 | Ignoring C4 |
|---|---|---|---|---|---|
| Evaluator, text | 93 | 92 | 90 | 90 | 85 |
| Evaluator, audio | 96 | 96 | 94 | 96 | 93 |
| Evaluator, visual | 90 | 90 | 86 | 88 | 87 |
| Saanvi, visual | 96 | 94 | 95 | 96 | **42** |
| Saanvi, audio (non-semantic only) | 45 | 44 | 41 | 45 | 36 |

Without C4, Saanvi's visual result would fall in the needs-judgement band (30–50%). The evaluator's result stays high,
because she also judged content and speaker/scene *similarity* as low.

## Suggested wording for the paper

> "Human raters judged the large majority of replacements as not minimal (90–96% unsuccessful under a strict
> any-'no' rule), although the intended sentiment change was confirmed in 96–98% of pairs. This is expected for an
> intervention that substitutes a whole natural sample rather than editing the original. Criterion-level results are
> less reliable: the evaluator rated quickly (median 16 s per pair), the two raters agreed on the verdict but not on
> its reasons (κ 0.07–0.17), text and speech content had a single rater, and criterion C4 asks whether the replacement
> could be the same person, which a cross-video replacement cannot satisfy by construction."

Use "the large majority", not the exact percentage as if it were precise.
