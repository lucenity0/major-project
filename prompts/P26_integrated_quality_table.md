**Phase 7 — Behavioral Validation with Controlled Corruption** · Prompt 26 of 30 · 🏁 closes a supervisor checkpoint

Run on Saanvi's laptop with **`/run-prompt 26`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Create one final table containing, for each intervention and modality:\
> distribution shift, target semantic change, non-target semantic drift, cross-modal leakage,\
> attribution stability, and behavioral correlation.\
> \
> Do not create an arbitrary single composite score. Keep each dimension separately interpretable.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 14 — Integrated Intervention Quality |
| Paper tables | Supplementary S4 — Integrated intervention quality (`paper/tables/supp_s4_integrated_intervention_quality.md`) |
| Paper figures | — |
| RQ / hypothesis | RQ1–RQ4 |
| Supervisor checkpoint | **After Phase 7:** Behavioral relationship between CMC and controlled corruption sensitivity. |
| Depends on | P25 |

### Related experiment spec (problem statement, Experiment 14)

> Report distribution shift, target semantic change, non-target drift, leakage and attribution stability together. Do not invent an arbitrary weighted composite score.

### Notes for this step

- Experiment 14: **no arbitrary weighted composite score**. Each dimension stays separately interpretable.

### Applicable stopping rules

- **SR4.** Do not claim causal effects unless the required causal assumptions and identification strategy are explicitly established.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p26_integrated_quality_table/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p26_integrated_quality_table/`
- Experiment log: `paper/experiment_log/P26.md` (format in `CLAUDE.md`)
- Fill the rows this prompt owns in `paper/tables/supp_s4_integrated_intervention_quality.md`
- Supervisor checkpoint summary: `paper/checkpoints/phase-7.md`

<details><summary>Result table skeleton — Experiment 14</summary>

| **Intervention** | **Distribution shift ↓** | **Target change ↑** | **Non-target drift ↓** | **Leakage ↓** | **Stability ↑** |
|----|----|----|----|----|----|
| Zero |  |  |  |  |  |
| Mean |  |  |  |  |  |
| Noise |  |  |  |  |  |
| Proposed |  |  |  |  |  |

</details>

## Definition of done

- [ ] Verbatim prompt fully executed (or BLOCKED path taken with evidence)
- [ ] Outputs committed; no raw data, large feature arrays or secrets committed
- [ ] No validation/test information used for selection, thresholds or tuning
- [ ] `paper/experiment_log/P26.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Paper table rows filled
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
- [ ] Checkpoint summary written and posted on the tracker (mentions @lucenity0)
