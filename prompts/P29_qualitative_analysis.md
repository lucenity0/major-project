**Phase 8 — Statistical Analysis and External Validation** · Prompt 29 of 30

Run on Saanvi's laptop with **`/run-prompt 29`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Perform qualitative analysis using predefined selection criteria:\
> successful/unsuccessful intervention, high/low CMC, high/low distribution shift,\
> high/low leakage, and high/low weight–contribution disagreement.\
> Do not cherry-pick examples merely because they support the hypothesis.\
> Save all selected examples and the selection rule.

## Context

| | |
|---|---|
| Problem-statement experiment | — |
| Paper tables | — |
| Paper figures | F9 Representative valid versus invalid counterfactual examples |
| RQ / hypothesis | — |
| Depends on | P28 |

### Notes for this step

- **Pre-registration:** commit the selection rule (criteria, thresholds, sampling seed, number per category) before selecting examples.
- Save every selected example together with the rule. No cherry-picking.

### Applicable stopping rules

- **SR3.** Do not change the intervention definition after observing test results.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p29_qualitative_analysis/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p29_qualitative_analysis/`
- Experiment log: `paper/experiment_log/P29.md` (format in `CLAUDE.md`)

## Definition of done

- [ ] Verbatim prompt fully executed (or BLOCKED path taken with evidence)
- [ ] Outputs committed; no raw data, large feature arrays or secrets committed
- [ ] No validation/test information used for selection, thresholds or tuning
- [ ] `paper/experiment_log/P29.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
