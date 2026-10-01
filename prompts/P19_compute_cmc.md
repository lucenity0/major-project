**Phase 5 — Compute Counterfactual Modality Contribution** · Prompt 19 of 30

Run on Saanvi's laptop with **`/run-prompt 19`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> For each intervention and each target modality, compute Counterfactual Modality Contribution:\
> CMC_m = L(y, prediction_counterfactual_m) - L(y, prediction_original).\
> \
> A positive value means the intervention increased prediction error.\
> Call this a counterfactual contribution estimate. Do not call it a proven causal effect.\
> Compute CMC for zero, mean, noise, and proposed distribution-preserving interventions.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 10 — Counterfactual Contribution |
| Paper tables | Table 7 — Counterfactual contribution (`paper/tables/table_07_counterfactual_contribution.md`) |
| Paper figures | F5 Counterfactual contribution distributions |
| RQ / hypothesis | RQ3 |
| Depends on | P18 |

### Related experiment spec (problem statement, Experiment 10)

> Using the frozen multimodal model, compute CMC for each modality under each intervention. Report raw and normalized contributions. Do not call them proven causal effects.

### Notes for this step

- Experiment 10 adds: report **raw and normalized** contributions. Document the normalization.
- Use the frozen baseline (assert its checksum). Language: "counterfactual contribution estimate", never "causal effect".

### Applicable stopping rules

- **SR3.** Do not change the intervention definition after observing test results.
- **SR4.** Do not claim causal effects unless the required causal assumptions and identification strategy are explicitly established.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p19_compute_cmc/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p19_compute_cmc/`
- Experiment log: `paper/experiment_log/P19.md` (format in `CLAUDE.md`)
- Fill the rows this prompt owns in `paper/tables/table_07_counterfactual_contribution.md`

<details><summary>Result table skeleton — Experiment 10</summary>

| **Intervention** | **Text CMC** | **Audio CMC** | **Visual CMC** |
|------------------|--------------|---------------|----------------|
| Zero             |              |               |                |
| Mean             |              |               |                |
| Noise            |              |               |                |
| Proposed         |              |               |                |

</details>

## Definition of done

- [ ] Verbatim prompt fully executed (or BLOCKED path taken with evidence)
- [ ] Outputs committed; no raw data, large feature arrays or secrets committed
- [ ] No validation/test information used for selection, thresholds or tuning
- [ ] `paper/experiment_log/P19.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Paper table rows filled
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
