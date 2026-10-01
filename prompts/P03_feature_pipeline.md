**Phase 0 — Standalone Project Setup** · Prompt 3 of 30

Run on Saanvi's laptop with **`/run-prompt 3`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Implement a fixed feature-extraction pipeline for text, audio, and visual modalities.\
> Document extractor/model name and version, feature dimensionality, preprocessing, normalization, temporal aggregation,\
> and missing-modality handling. Create a sample-level manifest linking IDs to all modality features.\
> The same preprocessing must be used for all intervention experiments.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 2 — Fixed Feature Pipeline |
| Paper tables | Supplementary S1 — Feature statistics (`paper/tables/supp_s1_feature_statistics.md`) |
| Paper figures | — |
| RQ / hypothesis | — |
| Depends on | P02 |

### Related experiment spec (problem statement, Experiment 2)

> Create a fixed, reproducible text/audio/visual feature pipeline. Save feature version, dimensions and preprocessing. Verify alignment and missing values. Do not perform counterfactual intervention at this stage.

### Notes for this step

- This choice is made here and frozen for the rest of the study. Consider laptop compute: if the official pre-extracted CH-SIMS features are used, document the exact extractor names/versions they come from. If features are extracted locally, pin model names, versions and checkpoints.
- Normalization statistics (if any) are computed on the **training split only**.
- Write the sample-level manifest with SHA-256 hashes of feature files. Feature arrays themselves are not committed.

### Applicable stopping rules

- **SR2.** Do not proceed if validation/test information leaks into candidate selection or parameter tuning.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p03_feature_pipeline/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p03_feature_pipeline/`
- Experiment log: `paper/experiment_log/P03.md` (format in `CLAUDE.md`)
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
- [ ] `paper/experiment_log/P03.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Paper table rows filled
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
