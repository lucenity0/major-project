**Phase 2 — Conventional Counterfactual Interventions** · Prompt 11 of 30

Run on Saanvi's laptop with **`/run-prompt 11`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> For each modality separately, replace the target modality with its training-set mean representation.\
> Compute T-mean, A-mean, and V-mean interventions. Do not calculate the mean using validation or test samples.\
> Run the frozen model and save predictions, losses, and intervention metadata.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 5 — Conventional Intervention |
| Paper tables | Table 3 — Conventional intervention artifacts (`paper/tables/table_03_conventional_intervention_artifacts.md`) |
| Paper figures | — |
| RQ / hypothesis | RQ1 / H1 |
| Depends on | P10 |

### Related experiment spec (problem statement, Experiment 5)

> For every test sample, intervene independently on text, audio and visual modalities using zero replacement, mean replacement and controlled Gaussian noise. Do not retrain the model. Measure distribution shift and prediction shift. Do not yet interpret prediction change as causal contribution.

### Notes for this step

- Means come from the training split only. Save them as an artifact with their hash.

### Applicable stopping rules

- **SR2.** Do not proceed if validation/test information leaks into candidate selection or parameter tuning.
- **SR3.** Do not change the intervention definition after observing test results.
- **SR4.** Do not claim causal effects unless the required causal assumptions and identification strategy are explicitly established.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p11_mean_replacement/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p11_mean_replacement/`
- Experiment log: `paper/experiment_log/P11.md` (format in `CLAUDE.md`)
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
- [ ] `paper/experiment_log/P11.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Paper table rows filled
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
