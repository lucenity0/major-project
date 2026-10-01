**Phase 0 — Standalone Project Setup** · Prompt 1 of 30 · 🧑 needs Saanvi

Run on Saanvi's laptop with **`/run-prompt 1`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Load the official CH-SIMS dataset and perform a complete dataset audit.\
> Verify train/validation/test splits; text, audio, and visual modalities; multimodal labels; modality-specific annotations;\
> missing values; duplicates; label ranges; segment duration; and speaker metadata where available.\
> \
> Do not modify the data. Save a machine-readable audit file and a human-readable audit report in results/.\
> Clearly identify any ambiguity instead of guessing.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 1 — Dataset Audit |
| Paper tables | Table 1 — Dataset statistics (`paper/tables/table_01_dataset_statistics.md`) |
| Paper figures | — |
| RQ / hypothesis | — |
| Depends on | P00 |

### Related experiment spec (problem statement, Experiment 1)

> Create a new standalone project. Do not use any previous RAMWN/TG-RAMWN code or results. Download and inspect CH-SIMS. Verify official train/validation/test splits, aligned T/A/V data, multimodal and modality-specific labels, missing values, duplicates, label ranges, and available metadata. Do not modify the official test set.

### Notes for this step

- **Needs Saanvi:** obtain CH-SIMS from its official source (the CH-SIMS / MMSA release by thuiar) and place it under `data/raw/`. Claude should tell her exactly which files are expected and then wait.
- Record source URL, release/version, download date and SHA-256 of every raw file in the audit. Raw data is never committed.
- Experiment 1 asks for the *official* splits: do not create or re-shuffle splits.

### Applicable stopping rules

- **SR2.** Do not proceed if validation/test information leaks into candidate selection or parameter tuning.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p01_audit_ch_sims/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p01_audit_ch_sims/`
- Experiment log: `paper/experiment_log/P01.md` (format in `CLAUDE.md`)
- Fill the rows this prompt owns in `paper/tables/table_01_dataset_statistics.md`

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
- [ ] `paper/experiment_log/P01.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Paper table rows filled
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
