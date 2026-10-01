**Phase 8 — Statistical Analysis and External Validation** · Prompt 30 of 30 · 🏁 closes a supervisor checkpoint

Run on Saanvi's laptop with **`/run-prompt 30`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Perform a final reproducibility audit.\
> Check data leakage, test-set tuning, candidate leakage, inconsistent preprocessing, random seeds,\
> missing experiment logs, undocumented thresholds, inconsistent feature extraction, and accidental reuse\
> of previous RAMWN/TG-RAMWN artifacts.\
> \
> Create a final reproducibility checklist and mark every item PASS, FAIL, or NOT APPLICABLE.

## Context

| | |
|---|---|
| Problem-statement experiment | — |
| Paper tables | — |
| Paper figures | — |
| RQ / hypothesis | — |
| Supervisor checkpoint | **After Phase 8:** Statistical analysis, external validation, qualitative audit, and reproducibility checklist. |
| Depends on | P29 |

### Notes for this step

- Also verify the repo ground rule: no AI-attribution trailers anywhere in git history (`bash scripts/check_attribution.sh --all`).
- Also verify every prompt P00–P30 has an experiment log and ran on the machine fingerprint recorded in ENVIRONMENT.md.

### Applicable stopping rules

- **SR1.** Do not proceed to the next phase if data alignment is incorrect.
- **SR2.** Do not proceed if validation/test information leaks into candidate selection or parameter tuning.
- **SR3.** Do not change the intervention definition after observing test results.
- **SR6.** Do not add RAMWN/TG-RAMWN components or stack reliability, uncertainty, trust, GNN, or multiple auxiliary mechanisms into the proposed method.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p30_reproducibility_audit/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p30_reproducibility_audit/`
- Experiment log: `paper/experiment_log/P30.md` (format in `CLAUDE.md`)
- Supervisor checkpoint summary: `paper/checkpoints/phase-8.md`

## Definition of done

- [ ] Verbatim prompt fully executed (or BLOCKED path taken with evidence)
- [ ] Outputs committed; no raw data, large feature arrays or secrets committed
- [ ] No validation/test information used for selection, thresholds or tuning
- [ ] `paper/experiment_log/P30.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
- [ ] Checkpoint summary written and posted on the tracker (mentions @lucenity0)
