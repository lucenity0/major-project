**Phase 2 — Conventional Counterfactual Interventions** · Prompt 12 of 30

Run on Saanvi's laptop with **`/run-prompt 12`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Create mild, medium, and severe noise interventions independently for text, audio, and visual representations.\
> Set noise parameters using training-set statistics only. Keep all other modalities unchanged.\
> Record the exact noise parameters, predictions, and loss changes for every condition.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 5 — Conventional Intervention |
| Paper tables | Table 3 — Conventional intervention artifacts (`paper/tables/table_03_conventional_intervention_artifacts.md`) |
| Paper figures | — |
| RQ / hypothesis | RQ1 / H1 |
| Depends on | P11 |

### Related experiment spec (problem statement, Experiment 5)

> For every test sample, intervene independently on text, audio and visual modalities using zero replacement, mean replacement and controlled Gaussian noise. Do not retrain the model. Measure distribution shift and prediction shift. Do not yet interpret prediction change as causal contribution.

### Notes for this step

- Noise scales are derived from training-set statistics only and fixed before looking at any test result. Record the exact parameters and RNG seed for every condition.

### Applicable stopping rules

- **SR2.** Do not proceed if validation/test information leaks into candidate selection or parameter tuning.
- **SR3.** Do not change the intervention definition after observing test results.
- **SR4.** Do not claim causal effects unless the required causal assumptions and identification strategy are explicitly established.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p12_noise_intervention/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p12_noise_intervention/`
- Experiment log: `paper/experiment_log/P12.md` (format in `CLAUDE.md`)
- Fill the rows this prompt owns in `paper/tables/table_03_conventional_intervention_artifacts.md`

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

## Definition of done

- [ ] Verbatim prompt fully executed (or BLOCKED path taken with evidence)
- [ ] Outputs committed; no raw data, large feature arrays or secrets committed
- [ ] No validation/test information used for selection, thresholds or tuning
- [ ] `paper/experiment_log/P12.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Paper table rows filled
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
