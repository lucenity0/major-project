**Phase 2 — Conventional Counterfactual Interventions** · Prompt 13 of 30 · 🏁 closes a supervisor checkpoint

Run on Saanvi's laptop with **`/run-prompt 13`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Compare original and intervened modality representations using Maximum Mean Discrepancy (MMD) as the primary distribution-shift metric.\
> Use only one additional complementary distance metric.\
> Report bootstrap 95% confidence intervals. Do not yet claim that lower distribution shift proves better attribution.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 5 — Conventional Intervention, Experiment 7 — Distribution Preservation |
| Paper tables | Table 3 — Conventional intervention artifacts (`paper/tables/table_03_conventional_intervention_artifacts.md`) |
| Paper figures | F2 Original versus intervened modality distribution |
| RQ / hypothesis | RQ1 / H1 |
| Supervisor checkpoint | **After Phase 2:** Evidence that conventional interventions can create measurable distribution shift. |
| Depends on | P12 |

### Related experiment spec (problem statement, Experiment 5)

> For every test sample, intervene independently on text, audio and visual modalities using zero replacement, mean replacement and controlled Gaussian noise. Do not retrain the model. Measure distribution shift and prediction shift. Do not yet interpret prediction change as causal contribution.

### Related experiment spec (problem statement, Experiment 7)

> Compare zero, mean, noise and proposed interventions using a primary distribution metric such as MMD and one secondary distance metric. Report bootstrap 95% confidence intervals.

### Notes for this step

- Fix the MMD kernel/bandwidth rule and the single secondary metric *before* computing them, using a rule that doesn't depend on test results, and document both. P16 must reuse exactly the same definitions.
- Bootstrap with ≥1,000 resamples (§7).

### Applicable stopping rules

- **SR3.** Do not change the intervention definition after observing test results.
- **SR4.** Do not claim causal effects unless the required causal assumptions and identification strategy are explicitly established.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p13_distribution_shift/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p13_distribution_shift/`
- Experiment log: `paper/experiment_log/P13.md` (format in `CLAUDE.md`)
- Fill the rows this prompt owns in `paper/tables/table_03_conventional_intervention_artifacts.md`
- Supervisor checkpoint summary: `paper/checkpoints/phase-2.md`

<details><summary>Result table skeleton — Experiment 5</summary>

| **Intervention** | **Modality** | **Distribution Shift** | **Prediction Shift** | **MAE Change** |
|----|----|----|----|----|
| Zero | Text |  |  |  |
| Zero | Audio |  |  |  |
| Zero | Visual |  |  |  |
| Mean | Text |  |  |  |
| Mean | Audio |  |  |  |
| Mean | Visual |  |  |  |
| Noise | Text |  |  |  |
| Noise | Audio |  |  |  |
| Noise | Visual |  |  |  |

</details>

<details><summary>Result table skeleton — Experiment 7</summary>

| **Intervention** | **Text MMD ↓** | **Audio MMD ↓** | **Visual MMD ↓** | **Overall MMD ↓** |
|----|----|----|----|----|
| Zero |  |  |  |  |
| Mean |  |  |  |  |
| Noise |  |  |  |  |
| Proposed |  |  |  |  |

</details>

## Definition of done

- [ ] Verbatim prompt fully executed (or BLOCKED path taken with evidence)
- [ ] Outputs committed; no raw data, large feature arrays or secrets committed
- [ ] No validation/test information used for selection, thresholds or tuning
- [ ] `paper/experiment_log/P13.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Paper table rows filled
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
- [ ] Checkpoint summary written and posted on the tracker (mentions @lucenity0)
