**Phase 5 — Compute Counterfactual Modality Contribution** · Prompt 20 of 30 · 🚦 decision gate · 🏁 closes a supervisor checkpoint

Run on Saanvi's laptop with **`/run-prompt 20`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Evaluate stability of modality attribution across intervention variants and random seeds.\
> Use Spearman correlation, Kendall correlation, and pairwise ranking agreement.\
> Report confidence intervals and identify whether modality rankings are stable across intervention choices.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 11 — Attribution Stability |
| Paper tables | Table 8 — Attribution stability (`paper/tables/table_08_attribution_stability.md`) |
| Paper figures | — |
| RQ / hypothesis | RQ3 / H3 |
| Decision gate | **Gate 4:** Is attribution stable? — *if not satisfied:* Investigate intervention variance. |
| Supervisor checkpoint | **After Phase 5:** CMC estimates and attribution stability results. |
| Depends on | P19 |

### Related experiment spec (problem statement, Experiment 11)

> Compare attribution estimates across intervention methods and seeds using Spearman correlation, Kendall tau and pairwise ranking agreement.

### Notes for this step

- Document what "random seeds" varies here (for example the five baseline seeds from P05–P08, or candidate-sampling seeds) and keep it fixed once chosen.
- Pre-register the Gate 4 criterion in `analysis/GATE_CRITERIA.md` before computing stability, if it isn't there already.

### Applicable stopping rules

- **SR3.** Do not change the intervention definition after observing test results.
- **SR4.** Do not claim causal effects unless the required causal assumptions and identification strategy are explicitly established.

> [!WARNING]
> **Hard stop.** If this gate/stopping rule is not satisfied, or no pre-registered criterion exists to judge it, take the BLOCKED path: draft PR, `status:blocked`, evidence comment with @lucenity0, and do not start the next prompt. Negative results are kept and reported, never hidden or tuned away.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p20_attribution_stability/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p20_attribution_stability/`
- Experiment log: `paper/experiment_log/P20.md` (format in `CLAUDE.md`)
- Fill the rows this prompt owns in `paper/tables/table_08_attribution_stability.md`
- Supervisor checkpoint summary: `paper/checkpoints/phase-5.md`

<details><summary>Result table skeleton — Experiment 11</summary>

| **Intervention** | **Spearman ↑** | **Kendall ↑** | **Ranking agreement ↑** |
|------------------|----------------|---------------|-------------------------|
| Zero             |                |               |                         |
| Mean             |                |               |                         |
| Noise            |                |               |                         |
| Proposed         |                |               |                         |

</details>

## Definition of done

- [ ] Verbatim prompt fully executed (or BLOCKED path taken with evidence)
- [ ] Outputs committed; no raw data, large feature arrays or secrets committed
- [ ] No validation/test information used for selection, thresholds or tuning
- [ ] `paper/experiment_log/P20.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Paper table rows filled
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
- [ ] Checkpoint summary written and posted on the tracker (mentions @lucenity0)
