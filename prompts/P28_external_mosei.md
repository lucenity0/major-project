**Phase 8 — Statistical Analysis and External Validation** · Prompt 28 of 30 · 🧑 needs Saanvi · 🚦 decision gate

Run on Saanvi's laptop with **`/run-prompt 28`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> After the CH-SIMS method and thresholds are frozen, repeat the core evaluation on CMU-MOSEI.\
> Reproduce the baseline, conventional interventions, proposed intervention, distribution-shift analysis,\
> CMC, attribution stability, and controlled corruption analysis.\
> Do not retune the method using test results from CMU-MOSEI.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 15 — External MOSEI Validation |
| Paper tables | Table 10 — External validation (`paper/tables/table_10_external_validation.md`) |
| Paper figures | — |
| RQ / hypothesis | Generalization |
| Decision gate | **Gate 6:** Does the phenomenon reproduce on MOSEI? — *if not satisfied:* Narrow generalization claims. |
| Depends on | P27 |

### Related experiment spec (problem statement, Experiment 15)

> Freeze the finalized CH-SIMS method. Reproduce the core evaluation on CMU-MOSEI without changing the method after observing test results. Report distribution/attribution/robustness results using the same metrics and table structures.

### Notes for this step

- **Needs Saanvi:** obtain CMU-MOSEI from its official source and place it under `data/raw/`. Claude tells her which files are expected, then waits.
- The CH-SIMS method, thresholds and spec files are **frozen**. Run with them unchanged.
- CMU-MOSEI has no CH-SIMS-style modality-specific annotations. If any frozen step depends on them, document exactly how it was handled and flag it in the log. Do not redesign the method.
- Use the same metrics and table structures as CH-SIMS.
- Pre-register the Gate 6 criterion (what counts as "reproduces") in `analysis/GATE_CRITERIA.md` before running the MOSEI test evaluation.

### Applicable stopping rules

- **SR2.** Do not proceed if validation/test information leaks into candidate selection or parameter tuning.
- **SR3.** Do not change the intervention definition after observing test results.
- **SR4.** Do not claim causal effects unless the required causal assumptions and identification strategy are explicitly established.

> [!WARNING]
> **Hard stop.** If this gate/stopping rule is not satisfied, or no pre-registered criterion exists to judge it, take the BLOCKED path: draft PR, `status:blocked`, evidence comment with @lucenity0, and do not start the next prompt. Negative results are kept and reported, never hidden or tuned away.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p28_external_mosei/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p28_external_mosei/`
- Experiment log: `paper/experiment_log/P28.md` (format in `CLAUDE.md`)
- Fill the rows this prompt owns in `paper/tables/table_10_external_validation.md`

<details><summary>Result table skeleton — Experiment 15</summary>

| **Method** | **CH-SIMS WCG** | **CH-SIMS CMC–Corruption ρ** | **MOSEI WCG** | **MOSEI CMC–Corruption ρ** |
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
- [ ] `paper/experiment_log/P28.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Paper table rows filled
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
