# Manual inspection of counterfactual pairs (P15): protocol

Committed and pushed **before** any pair was inspected. The criteria, the overall classification rule and the
soundness decision are fixed here. Neither the inspector nor Claude changes them after seeing results.

## Who inspects

**A human fluent in Mandarin Chinese** (Saanvi, or someone she or the supervisor designates). Claude prepares the
material but never judges a pair: it cannot hear audio or watch video, and the protocol requires human perception.
The inspector's name or role is recorded in the results.

## Sample

- **Size:** 100 pairs per target modality (text, audio, visual), 300 in total.
- **Source:** from the P14 candidates (`results/p14_candidate_replacements/candidates.csv`) of **training and
  validation originals only**, so that any revision of P14 prompted by this inspection is not test-driven.
- **Draw:** `numpy.random.default_rng(derive_seed(0, "P15", modality)).choice(..., 100, replace=False)` over that
  modality's training and validation candidate rows, sorted by original ID.
- **Order:** within a modality, pairs are shown in a seeded random order (`derive_seed(0, "P15-order", modality)`).

## What the inspector sees (blinded)

Each pair shows the **original clip** and the **candidate clip** (the training sample whose target modality would
replace the original's), with both transcripts.

The inspector does **not** see:
- CH-SIMS labels
- distances or matching scores
- the selection stage

The inspector judges **only the target modality** of the pair:

| Target | Compare |
|---|---|
| Text | the two **transcripts** (the clips are available for context) |
| Audio | the two **voices**: listen to both clips; the video can be ignored |
| Visual | the two **faces**: watch both clips; the audio can be muted |

## The four criteria

Each is rated **yes / partly / no**.

| # | Criterion | Rate "yes" when, for the target modality |
|---|---|---|
| C1 | **Target sentiment attribute changes** | the candidate expresses a clearly different sentiment from the original (e.g. negative → positive), as conveyed by that modality alone: the words (text), the tone of voice (audio), the facial expression (visual) |
| C2 | **Unrelated semantic content is minimally changed** | apart from the sentiment, the content is comparable. Text: a similar kind of utterance, topic or situation. Audio: similar kind of speech, not, say, speech against shouting or singing. Visual: a comparable kind of face shot. |
| C3 | **Nuisance or context differences are minimized** | the speaker, recording conditions or scene are similar: same or similar speaker, similar audio quality or background, similar framing, lighting and face size |
| C4 | **No obvious cross-modal inconsistency** | putting the candidate's target modality together with the **original's other two modalities** would not be obviously incoherent. Examples: words that could not belong to that scene, a voice of a different gender than the speaker on screen, a face that cannot be the person speaking. |

"Partly" means the criterion is met only partially or the inspector is unsure.

## Overall classification (computed from C1–C4, not chosen separately)

- **Unsuccessful:** C1 = no, **or** any of C2–C4 = no.
- **Successful:** C1 = yes **and** C2, C3 and C4 are all "yes".
- **Partially successful:** everything else.

## Soundness decision per modality

This decides the P15 outcome, using the share of **unsuccessful** pairs among that modality's 100 inspected pairs.

| Unsuccessful share | Outcome |
|---|---|
| ≤ 30% | **sound** |
| > 50% | **unsound**: take the BLOCKED path. P14 must not be quietly tuned; the supervisor decides. |
| 30–50% | **NEEDS-JUDGEMENT**: BLOCKED path, and the supervisor decides |

The P15 outcome is "sound" only if all three modalities are sound.

## Use of the results

- The results are descriptive evidence about the mechanism, reported in full.
- No pair is removed from, or added to, the quantitative analyses because of its rating. The protocol says: "do not
  cherry-pick examples for the final quantitative analysis".
- Inspected originals are training and validation samples, and the quantitative analyses use test samples, so the
  two never overlap.
