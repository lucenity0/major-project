**Phase 1 — Establish Frozen Baselines** · Prompt 5 of 30

Run on Saanvi's laptop with **`/run-prompt 5`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Train a text-only sentiment model using the fixed training/validation/test protocol.\
> Use the validation set for model selection and keep the test set untouched until final evaluation.\
> Save checkpoint, configuration, metrics, predictions, and random seed.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 3 — Unimodal Baselines |
| Paper tables | Table 2 — Baseline performance (`paper/tables/table_02_baseline_performance.md`) |
| Paper figures | — |
| RQ / hypothesis | RQ-baseline |
| Depends on | P04 |

### Related experiment spec (problem statement, Experiment 3)

> Train text-only, audio-only and visual-only sentiment regression models using fixed splits/features. Tune only on validation data. Use at least five seeds and report mean and standard deviation.

### Notes for this step

- Experiment 3 adds: tune only on validation data, **at least five seeds**, report mean and standard deviation.
- Report MAE, Pearson and a CI for each metric. Save per-seed checkpoints, configs, predictions and seeds.

### Applicable stopping rules

- **SR2.** Do not proceed if validation/test information leaks into candidate selection or parameter tuning.
- **SR7.** Do not optimize the study around higher sentiment accuracy; the central question is whether the intervention gives a more valid modality-level attribution.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p05_text_baseline/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p05_text_baseline/`
- Experiment log: `paper/experiment_log/P05.md` (format in `CLAUDE.md`)
- Fill the rows this prompt owns in `paper/tables/table_02_baseline_performance.md`

<details><summary>Result table skeleton — Experiment 3</summary>

| **Model** | **MAE ↓** | **Pearson ↑** | **CI** | **Seed Std** |
|-----------|-----------|---------------|--------|--------------|
| Text      |           |               |        |              |
| Audio     |           |               |        |              |
| Visual    |           |               |        |              |

</details>

## Definition of done

- [ ] Verbatim prompt fully executed (or BLOCKED path taken with evidence)
- [ ] Outputs committed; no raw data, large feature arrays or secrets committed
- [ ] No validation/test information used for selection, thresholds or tuning
- [ ] `paper/experiment_log/P05.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Paper table rows filled
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
