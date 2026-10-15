# Manual inspection of counterfactual pairs (P15): protocol

Committed and pushed **before** any pair was inspected. The criteria, the overall classification rule and the
soundness decision are fixed here. Neither the inspector nor Claude changes them after seeing results.

> **Amended before any pair was rated:** see [Amendment 1](#amendment-1-supervisor-decision) at the end. Where the
> amendment differs from the sections above, the amendment applies.
>
> **Amendment 2** (after the Amendment 1 result, before the Mandarin-fluent evaluator rated anything) adds an
> independent evaluator under the original protocol: see [Amendment 2](#amendment-2-mandarin-fluent-evaluator).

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

## Amendment 1: supervisor decision

**Who decided.** The supervisor (the professor), relayed by @lucenity0 on issue #16 on 2026-10-07.

**Why.** No inspector fluent in Mandarin is available.

**When.** Committed and pushed **before any pair was rated**. No ratings had been exported, and the sample is unchanged.

**Scope.** Only what is listed here changes. The four criteria, the overall classification rule and the soundness thresholds above stay as they are, except where this amendment narrows how a criterion is judged for audio.

### Rater

- **Saanvi rates every pair that is inspected. She is not a Mandarin speaker.** This replaces "Who inspects" above.
- There is a single rater, so inter-rater agreement cannot be measured.
- The rater judges only what she sees and hears. For audio and visual pairs:
  - the viewer does not show the transcripts
  - translation tools are not used

  None of the aspects rated below depends on what is said.

### Scope per modality

| Modality | Pairs | What is rated |
|---|---|---|
| Visual | V001–V100 | C1–C4, as pre-registered |
| Audio | A001–A100 | Only the aspects that can be judged reliably without fluent Mandarin (table below). Semantic speech content is **not assessed**. |
| Text | T001–T100 (drawn, not rated) | **Not inspected manually.** Recorded as a limitation. |

All three samples are the pairs already drawn in `results/p15_manual_inspection/inspection_pairs.csv`, unchanged.

### Visual

C1–C4 are judged as written above, and none of them depends on the spoken words. Two clarifications:
- C4 is judged as in its example: could the candidate face be the person who is speaking in the original clip?
- Whether the candidate's facial expression fits the *meaning* of the original's words is **not assessed**.

### Audio: what is rated and what is not

The criterion columns stay C1–C4. For audio, each column records only the rated aspects below.

| Criterion | Rated (judged from the sound alone) | Not assessed |
|---|---|---|
| C1 Target sentiment attribute changes | **Emotional tone and arousal.** The candidate's voice sounds clearly different in emotion or arousal, e.g. calm vs angry, cheerful vs sad, flat vs excited. | Whether the *meaning of the words* expresses a different sentiment |
| C2 Unrelated content minimally changed | **Prosody and speaking style.** Apart from the change in emotion, it is a comparable kind of speech: ordinary speech in both, with a similar pace, rhythm and intonation style. Ordinary speech against shouting, singing or whispering does not count. | *What is said*: topic, wording, situation |
| C3 Nuisance or context minimized | **Speaker voice similarity** (gender, approximate age, timbre) **and recording conditions and noise** (audio quality, background noise or music, room) | None |
| C4 No obvious cross-modal inconsistency | **Voice–face consistency.** The candidate's voice could belong to the person on screen in the original clip (gender, approximate age, the voice fits the face). Lip synchronisation is **not** judged, because a different utterance never matches the lips. | Whether the candidate's *spoken content* fits the original's transcript and scene |

For every audio pair, the semantic speech content is recorded as
**"not assessed — requires a fluent Mandarin evaluator"**.

### Classification and soundness

- **Overall class.** Computed from C1–C4 with the unchanged rule. For audio, the class is computed from the non-semantic ratings above, and it is reported as **"audio (non-semantic aspects only)"**.
- **Soundness thresholds.** Unchanged. They apply separately to visual and to audio (non-semantic aspects only).
- **Text.** Text has no soundness outcome and is reported as "not inspected".
- **P15 outcome.** This replaces "sound only if all three modalities are sound":

  | Visual and audio (non-semantic) outcomes | P15 outcome |
  |---|---|
  | Both sound | **sound** |
  | Either one unsound | **unsound** |
  | Anything else | **NEEDS-JUDGEMENT** |

  Unsound and NEEDS-JUDGEMENT take the BLOCKED path, as before.

### Limitations, reported with the results

- **No semantic validation of Mandarin.** The Mandarin text was not inspected manually, and the semantic content of the Mandarin speech was not assessed. P15 is **not** a semantic validation of the Mandarin text or speech, and must not be described as one.
- **Where semantic validation comes from instead.** Semantic minimality and cross-modal leakage are validated quantitatively in P17 (G2) and P18 (G3), under the criteria already pre-registered in `analysis/GATE_CRITERIA.md`.
- **What a successful audio pair means.** The voice's emotion changes while the speaking style, the voice, the recording and the voice–face fit stay comparable. It says nothing about whether the meaning of what is said is comparable.
- **The rater.** There is one rater, and she is not a Mandarin speaker. A non-native listener may perceive emotional tone in Mandarin speech differently from a native listener.

## Amendment 2: Mandarin-fluent evaluator

**Who decided.**
- The supervisor, via @lucenity0 on issue #16 on 2026-10-15:
  - one evaluator fluent in Mandarin receives a private copy of the material
  - the evaluator deletes the copy after rating
  - the three copied exports of 2026-10-15 are archived untouched
- Saanvi, in the run session on 2026-10-15:
  - the evaluator rates all 300 pairs
  - the evaluator's ratings are scored with the original rule

**When.** Committed and pushed **before the evaluator receives the material or rates any pair**.

**Why.** Under Amendment 1, P15 was scored **unsound** (`230f609`). That result had two gaps:
- text was not inspected
- audio was rated without its meaning

An evaluator fluent in Mandarin can rate under the original protocol.

**What stays.** The Amendment 1 result stays recorded and is reported alongside. Neither result replaces the other.

### The copied exports of 2026-10-15

Three exports, carrying the names Sachit, Nafees and Gaju, are identical to Saanvi's 2026-10-08 export in every rating. Only the name field differs.
- They are not independent ratings.
- Their cause was a flaw in the rating page: saved answers carried over to a new name.
- They are archived untouched. The SHA-256 checksums are in `paper/experiment_log/P15.md`.
- They are never scored or used.

### Evaluator

- **Who.** One evaluator **fluent in Mandarin**, designated by the team. They are recorded by name or role, with their consent.
- **Independence.** The evaluator:
  - rates independently and does not see Saanvi's ratings
  - does not see labels, distances, matching scores or selection stages
  - does not discuss the pairs with other raters
- **Material.** The evaluator receives a private zip holding:
  - the rating page
  - the clips and transcripts of the 430 samples in the sample
  - instructions

  They must not share it, and must delete it after sending back their ratings.

### Scope and criteria

- **Scope.** All 300 pairs of `results/p15_manual_inspection/inspection_pairs.csv`, in the order text (T001–T100), audio (A001–A100), visual (V001–V100). The sample is unchanged.
- **Protocol.** The **original protocol** applies (the sections above Amendment 1). The four criteria C1–C4 are rated yes / partly / no for the target modality, with both transcripts shown. The narrowing in Amendment 1 does not apply to this evaluator.
- **Wording.** The rating page shows the following, taken from the "four criteria" table above:

| Target | C1 | C2 | C3 | C4 |
|---|---|---|---|---|
| Text | The candidate's **words** express a clearly different sentiment from the original's (e.g. negative → positive) | Apart from the sentiment, the content is comparable: a similar kind of utterance, topic or situation | The speaker, recording conditions or scene are similar | The candidate's words would not be obviously incoherent with the ORIGINAL clip's voice and scene (e.g. words that could not belong to that scene) |
| Audio | The candidate's **tone of voice** expresses a clearly different sentiment from the original's | Apart from the sentiment, a similar kind of speech (not, say, speech against shouting or singing) | Same or similar speaker, similar audio quality or background | The candidate's voice would not be obviously incoherent with the ORIGINAL clip's words and on-screen speaker (e.g. a voice of a different gender). Lip synchronisation is not judged. |
| Visual | Exactly the wording of the page Saanvi used: the facial expression shows a clearly different sentiment | a comparable kind of face shot | same or similar person, similar framing, lighting and face size | the candidate face could be the person speaking in the ORIGINAL clip |

- **Two deliberate choices in the wording:**
  - The audio **lip-synchronisation note** is the clarification from Amendment 1. A different utterance never matches the lips.
  - The **visual wording** is kept identical to Saanvi's page, so the two visual ratings can be compared.

### Rating page

- **Rater name first.** Each rater must enter a name before rating.
- **Separate answers per name.** Each name gets its own empty set of answers, so answers never carry over.
- **Timing recorded.** The export records the first and last rating time of every pair.
- **Inspection packet.** The same fix is applied to the Amendment 1 packet on this laptop.

### Checks before scoring

The evaluator's ratings are scored only if all three checks pass:

| Check | Passes when |
|---|---|
| Complete | All 300 pairs are rated yes / partly / no |
| IDs | The pair IDs and sample IDs match `inspection_pairs.csv` |
| Plausible independence | Both hold: (a) the visual ratings are not identical to Saanvi's in all 400 cells; (b) the span from the first to the last rating time is at least 60 minutes, i.e. 12 s per pair, far below what playing two clips per pair takes |

If a check fails, the ratings are not scored, and Claude reports the failure on #16 for the supervisor.

### Scoring, fixed now

- **Rules.** The classification rule and the soundness thresholds above are unchanged.
- **Evaluator outcome under the original protocol.**
  - Each modality is scored from the evaluator's ratings.
  - The outcome is sound only if all three modalities are sound, as in the original rule: "The P15 outcome is 'sound' only if all three modalities are sound."
- **Agreement on visual.** Visual is the only modality that both raters judged with the same wording.
  - Agreement is measured with unweighted Cohen's κ between Saanvi and the evaluator, per criterion C1–C4 and for the overall class.
  - Each κ gets a 95% bootstrap CI over pairs: 1,000 resamples, seed `derive_seed(0, "P15-kappa")`.
  - This is descriptive only, with no threshold.
- **Audio across raters.** Saanvi's audio ratings used narrower criteria, so they are not compared with the evaluator's as agreement.

### What decides the next step

P15 stays **BLOCKED**. Both outcomes are reported to the supervisor:
- Amendment 1 (Saanvi): unsound
- the evaluator's outcome under the original protocol

The supervisor decides how the study proceeds. Claude does not unblock P15 on either result.
