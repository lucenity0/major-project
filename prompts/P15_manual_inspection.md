**Phase 3 — Design the Distribution-Preserving Counterfactual Intervention** · Prompt 15 of 30 · 🧑 needs Saanvi

Run on Saanvi's laptop with **`/run-prompt 15`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Before the full experiment, inspect 100 candidate original-counterfactual pairs per modality.\
> Classify each pair as successful, partially successful, or unsuccessful using predefined criteria:\
> (1) target modality semantic attribute changes,\
> (2) unrelated semantic content is minimally changed,\
> (3) nuisance/context differences are minimized,\
> (4) no obvious cross-modal inconsistency is introduced.\
> \
> Save the inspection protocol and results. Do not cherry-pick examples for the final quantitative analysis.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 6 — Distribution-Preserving Candidate Generation |
| Paper tables | Supplementary S2 — Candidate counterfactual examples (`paper/tables/supp_s2_candidate_examples.md`) |
| Paper figures | F9 Representative valid versus invalid counterfactual examples |
| RQ / hypothesis | RQ2 |
| Depends on | P14 |

### Related experiment spec (problem statement, Experiment 6)

> Develop a candidate-selection algorithm using naturally occurring training-set replacements. For each target modality, identify candidates with a changed target sentiment attribute while minimizing representation distance and preserving non-target/contextual characteristics as far as measurable. Never use validation/test candidates for training-time construction.

### Notes for this step

- **Needs Saanvi:** Claude prepares the inspection protocol (the 4 criteria, written *before* inspection), a fixed-seed random sample of 100 pairs per modality, and an inspection sheet (CSV) with IDs, transcripts, labels and paths to the raw clips. **Saanvi does the classification** by reading, listening and watching. Claude must not fill in judgements for audio/visual it cannot perceive.
- Draw inspected pairs from **train/validation** originals so that any revision of P14 that results from this inspection is not test-driven.
- If the inspection shows the mechanism is unsound, that is a BLOCKED outcome. Report it rather than quietly tuning P14.

### Applicable stopping rules

- **SR2.** Do not proceed if validation/test information leaks into candidate selection or parameter tuning.
- **SR3.** Do not change the intervention definition after observing test results.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p15_manual_inspection/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p15_manual_inspection/`
- Experiment log: `paper/experiment_log/P15.md` (format in `CLAUDE.md`)
- Fill the rows this prompt owns in `paper/tables/supp_s2_candidate_examples.md`

<details><summary>Result table skeleton — Experiment 6</summary>

| **Target** | **Original ID** | **Candidate ID** | **Original label** | **CF label** | **Distance** | **Matching score** |
|----|----|----|----|----|----|----|
| Text |  |  |  |  |  |  |
| Audio |  |  |  |  |  |  |
| Visual |  |  |  |  |  |  |

</details>

## Definition of done

- [ ] Verbatim prompt fully executed (or BLOCKED path taken with evidence)
- [ ] Outputs committed; no raw data, large feature arrays or secrets committed
- [ ] No validation/test information used for selection, thresholds or tuning
- [ ] `paper/experiment_log/P15.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Paper table rows filled
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
