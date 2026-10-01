**Phase 3 — Design the Distribution-Preserving Counterfactual Intervention** · Prompt 16 of 30 · 🚦 decision gate · 🏁 closes a supervisor checkpoint

Run on Saanvi's laptop with **`/run-prompt 16`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Compare zero masking, mean replacement, noise intervention, and the proposed distribution-preserving intervention.\
> For each modality, compute MMD and one secondary distribution metric with bootstrap 95% confidence intervals.\
> Produce a table comparing the four intervention types. Do not combine metrics into an arbitrary composite score.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 7 — Distribution Preservation |
| Paper tables | Table 4 — Distribution preservation (`paper/tables/table_04_distribution_preservation.md`) |
| Paper figures | F2 Original versus intervened modality distribution<br>F3 Distribution-shift comparison |
| RQ / hypothesis | RQ1 / H1 |
| Decision gate | **Gate 1:** Does the proposed intervention reduce distribution shift? — *if not satisfied:* Redesign intervention. |
| Supervisor checkpoint | **After Phase 3:** Precisely defined proposed intervention and documented candidate-selection constraints. |
| Depends on | P15 |

### Related experiment spec (problem statement, Experiment 7)

> Compare zero, mean, noise and proposed interventions using a primary distribution metric such as MMD and one secondary distance metric. Report bootstrap 95% confidence intervals.

### Notes for this step

- Use exactly the MMD/secondary metric definitions frozen in P13. Bootstrap ≥1,000 resamples, paired where applicable.
- Evaluate Decision Gate 1 against the pre-registered criterion in `analysis/GATE_CRITERIA.md`.

### Applicable stopping rules

- **SR3.** Do not change the intervention definition after observing test results.
- **SR4.** Do not claim causal effects unless the required causal assumptions and identification strategy are explicitly established.

> [!WARNING]
> **Hard stop.** If this gate/stopping rule is not satisfied, or no pre-registered criterion exists to judge it, take the BLOCKED path: draft PR, `status:blocked`, evidence comment with @lucenity0, and do not start the next prompt. Negative results are kept and reported, never hidden or tuned away.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p16_compare_distribution_shift/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p16_compare_distribution_shift/`
- Experiment log: `paper/experiment_log/P16.md` (format in `CLAUDE.md`)
- Fill the rows this prompt owns in `paper/tables/table_04_distribution_preservation.md`
- Supervisor checkpoint summary: `paper/checkpoints/phase-3.md`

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
- [ ] `paper/experiment_log/P16.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Paper table rows filled
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
- [ ] Checkpoint summary written and posted on the tracker (mentions @lucenity0)
