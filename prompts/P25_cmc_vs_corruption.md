**Phase 7 — Behavioral Validation with Controlled Corruption** · Prompt 25 of 30 · 🚦 decision gate

Run on Saanvi's laptop with **`/run-prompt 25`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> For each modality compute corruption sensitivity:\
> CS_m = L(y, prediction_corrupted_m) - L(y, prediction_original).\
> \
> Measure the Spearman relationship between CMC_m and CS_m across samples/modalities.\
> Compare the relationship for zero, mean, noise, and proposed interventions.\
> Interpret this as behavioral validation, not causal proof.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 13 — Controlled Modality Corruption |
| Paper tables | Table 9 — Behavioral validation (`paper/tables/table_09_behavioral_validation.md`) |
| Paper figures | F8 Counterfactual contribution versus corruption sensitivity |
| RQ / hypothesis | RQ4 / H4 |
| Decision gate | **Gate 5:** Does CMC relate to corruption sensitivity? — *if not satisfied:* Reconsider contribution validity. |
| Depends on | P24 |

### Related experiment spec (problem statement, Experiment 13)

> Apply independent mild, medium and severe corruption to each modality. Measure prediction degradation and correlate corruption sensitivity with CMC from each intervention method. Do not tune corruption severity on the test set.

### Notes for this step

- Interpret as behavioral validation, not causal proof.
- Report the Spearman relationship with bootstrap CI for each intervention method and severity.

### Applicable stopping rules

- **SR3.** Do not change the intervention definition after observing test results.
- **SR4.** Do not claim causal effects unless the required causal assumptions and identification strategy are explicitly established.

> [!WARNING]
> **Hard stop.** If this gate/stopping rule is not satisfied, or no pre-registered criterion exists to judge it, take the BLOCKED path: draft PR, `status:blocked`, evidence comment with @lucenity0, and do not start the next prompt. Negative results are kept and reported, never hidden or tuned away.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p25_cmc_vs_corruption/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p25_cmc_vs_corruption/`
- Experiment log: `paper/experiment_log/P25.md` (format in `CLAUDE.md`)
- Fill the rows this prompt owns in `paper/tables/table_09_behavioral_validation.md`

<details><summary>Result table skeleton — Experiment 13</summary>

| **Attribution method** | **Severity** | **CMC–Sensitivity Spearman ↑** |
|------------------------|--------------|--------------------------------|
| Zero                   | Mild         |                                |
| Zero                   | Medium       |                                |
| Zero                   | Severe       |                                |
| Proposed               | Mild         |                                |
| Proposed               | Medium       |                                |
| Proposed               | Severe       |                                |

</details>

## Definition of done

- [ ] Verbatim prompt fully executed (or BLOCKED path taken with evidence)
- [ ] Outputs committed; no raw data, large feature arrays or secrets committed
- [ ] No validation/test information used for selection, thresholds or tuning
- [ ] `paper/experiment_log/P25.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Paper table rows filled
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
