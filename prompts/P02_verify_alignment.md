**Phase 0 — Standalone Project Setup** · Prompt 2 of 30 · 🚦 decision gate

Run on Saanvi's laptop with **`/run-prompt 2`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Verify that text, audio, and visual segments correspond to the same utterance/sample.\
> Randomly inspect at least 20 samples across the dataset splits and report IDs, modality availability, and alignment status.\
> Create an alignment report. Stop the experiment if alignment errors are found and do not silently repair them.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 1 — Dataset Audit |
| Paper tables | — |
| Paper figures | — |
| RQ / hypothesis | — |
| Decision gate | **Stopping rule 1:** alignment must be correct before anything else proceeds |
| Depends on | P01 |

### Related experiment spec (problem statement, Experiment 1)

> Create a new standalone project. Do not use any previous RAMWN/TG-RAMWN code or results. Download and inspect CH-SIMS. Verify official train/validation/test splits, aligned T/A/V data, multimodal and modality-specific labels, missing values, duplicates, label ranges, and available metadata. Do not modify the official test set.

### Notes for this step

- **Hard stop:** if any alignment error is found, follow the BLOCKED path in `/run-prompt`. Do not repair, drop or re-align samples.
- Use a fixed, recorded random seed for the ≥20-sample inspection so it can be reproduced.

### Applicable stopping rules

- **SR1.** Do not proceed to the next phase if data alignment is incorrect.

> [!WARNING]
> **Hard stop.** If this gate/stopping rule is not satisfied, or no pre-registered criterion exists to judge it, take the BLOCKED path: draft PR, `status:blocked`, evidence comment with @lucenity0, and do not start the next prompt. Negative results are kept and reported, never hidden or tuned away.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p02_verify_alignment/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p02_verify_alignment/`
- Experiment log: `paper/experiment_log/P02.md` (format in `CLAUDE.md`)

<details><summary>Result table skeleton — Experiment 1</summary>

| **Property**                   | **Result** |
|--------------------------------|------------|
| Total samples                  |            |
| Train                          |            |
| Validation                     |            |
| Test                           |            |
| Text missing                   |            |
| Audio missing                  |            |
| Visual missing                 |            |
| Duplicates                     |            |
| Multimodal label range         |            |
| Text/Audio/Visual label ranges |            |

</details>

## Definition of done

- [ ] Verbatim prompt fully executed (or BLOCKED path taken with evidence)
- [ ] Outputs committed; no raw data, large feature arrays or secrets committed
- [ ] No validation/test information used for selection, thresholds or tuning
- [ ] `paper/experiment_log/P02.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
