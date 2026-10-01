**Phase 0 — Standalone Project Setup** · Prompt 4 of 30

Run on Saanvi's laptop with **`/run-prompt 4`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Perform descriptive quality checks on text, audio, and visual features.\
> Report dimensions, missingness, basic distributions, outliers, and representative visualizations.\
> Save all statistics and figures. Do not tune the research method based on test-set observations.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 2 — Fixed Feature Pipeline |
| Paper tables | Supplementary S1 — Feature statistics (`paper/tables/supp_s1_feature_statistics.md`) |
| Paper figures | — |
| RQ / hypothesis | — |
| Depends on | P03 |

### Related experiment spec (problem statement, Experiment 2)

> Create a fixed, reproducible text/audio/visual feature pipeline. Save feature version, dimensions and preprocessing. Verify alignment and missing values. Do not perform counterfactual intervention at this stage.

### Notes for this step

- Descriptive only. Nothing observed on the test split may be used to change preprocessing or any later method choice.

### Applicable stopping rules

- **SR2.** Do not proceed if validation/test information leaks into candidate selection or parameter tuning.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p04_feature_quality/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p04_feature_quality/`
- Experiment log: `paper/experiment_log/P04.md` (format in `CLAUDE.md`)
- Fill the rows this prompt owns in `paper/tables/supp_s1_feature_statistics.md`

<details><summary>Result table skeleton — Experiment 2</summary>

| **Modality** | **Dimension** | **Samples** | **Missing** | **Mean norm** | **Std norm** |
|--------------|---------------|-------------|-------------|---------------|--------------|
| Text         |               |             |             |               |              |
| Audio        |               |             |             |               |              |
| Visual       |               |             |             |               |              |

</details>

## Definition of done

- [ ] Verbatim prompt fully executed (or BLOCKED path taken with evidence)
- [ ] Outputs committed; no raw data, large feature arrays or secrets committed
- [ ] No validation/test information used for selection, thresholds or tuning
- [ ] `paper/experiment_log/P04.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Paper table rows filled
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
