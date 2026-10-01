**Phase 8 — Statistical Analysis and External Validation** · Prompt 27 of 30

Run on Saanvi's laptop with **`/run-prompt 27`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Use 1,000 bootstrap resamples for confidence intervals unless a preregistered alternative is justified.\
> Use paired comparisons wherever the same samples are evaluated under two interventions.\
> Report effect sizes, confidence intervals, and p-values where appropriate.\
> Do not perform unplanned hypothesis fishing or select metrics after seeing results.

## Context

| | |
|---|---|
| Problem-statement experiment | §7 Statistical Analysis Plan |
| Paper tables | — |
| Paper figures | — |
| RQ / hypothesis | H1–H4 |
| Depends on | P26 |

### Notes for this step

- Follows problem statement §7: ≥1,000 bootstrap resamples, paired comparisons, effect sizes alongside p-values, Spearman and Kendall for rankings, final performance as mean ± std over ≥5 seeds.
- Only the tests/metrics already planned in earlier prompts. No new hypotheses after seeing results. Produce an H1–H4 summary of supported / not supported / inconclusive, and keep negative results.

### Applicable stopping rules

- **SR3.** Do not change the intervention definition after observing test results.
- **SR4.** Do not claim causal effects unless the required causal assumptions and identification strategy are explicitly established.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p27_statistical_analysis/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p27_statistical_analysis/`
- Experiment log: `paper/experiment_log/P27.md` (format in `CLAUDE.md`)

## Definition of done

- [ ] Verbatim prompt fully executed (or BLOCKED path taken with evidence)
- [ ] Outputs committed; no raw data, large feature arrays or secrets committed
- [ ] No validation/test information used for selection, thresholds or tuning
- [ ] `paper/experiment_log/P27.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
