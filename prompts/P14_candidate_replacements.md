**Phase 3 — Design the Distribution-Preserving Counterfactual Intervention** · Prompt 14 of 30 · ⚠️ critical

Run on Saanvi's laptop with **`/run-prompt 14`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Design a distribution-preserving replacement mechanism using naturally occurring training-set candidates.\
> For a target modality, select a candidate that changes the intended modality-level sentiment attribute while minimizing\
> representation distance and preserving non-target contextual characteristics as far as measurable.\
> \
> Do not use validation/test samples as candidate sources. Define explicit candidate-selection constraints separately for\
> text, audio, and visual modalities. Do not simply replace one speaker, scene, or utterance with an unrelated sample.\
> Document every constraint, distance function, threshold, and fallback rule before running the final experiment.

## Context

| | |
|---|---|
| Problem-statement experiment | Experiment 6 — Distribution-Preserving Candidate Generation |
| Paper tables | Supplementary S2 — Candidate counterfactual examples (`paper/tables/supp_s2_candidate_examples.md`) |
| Paper figures | — |
| RQ / hypothesis | RQ2 |
| Depends on | P13 |

### Related experiment spec (problem statement, Experiment 6)

> Develop a candidate-selection algorithm using naturally occurring training-set replacements. For each target modality, identify candidates with a changed target sentiment attribute while minimizing representation distance and preserving non-target/contextual characteristics as far as measurable. Never use validation/test candidates for training-time construction.

### Notes for this step

- **Most technically sensitive step of the study** (protocol: Important Implementation Note). A replacement that merely changes speaker, recording environment, topic, facial identity or unrelated content is *not* automatically a valid counterfactual.
- **Pre-registration:** write the full candidate-selection specification (constraints per modality, distance functions, thresholds, fallback rules) to `interventions/CANDIDATE_SPEC.md` and push it in its own commit **before** generating final candidates. Thresholds are chosen on train/validation evidence only.
- Also pre-register the pass criteria for decision gates 1–3 (P16–P18) in `analysis/GATE_CRITERIA.md` in that commit (or a separate pre-results one), so the gates aren't judged after seeing test numbers.
- Candidate *sources* are training samples only. Log, per original sample, the candidate ID, distances, matching score and which fallback (if any) fired.
- Keep the mechanism simple: no generative models stacked for complexity, no RAMWN/TG-RAMWN pieces.

### Applicable stopping rules

- **SR2.** Do not proceed if validation/test information leaks into candidate selection or parameter tuning.
- **SR3.** Do not change the intervention definition after observing test results.
- **SR5.** Do not use CH-SIMS modality-specific annotations as causal ground truth; use them as semantic supervision.
- **SR6.** Do not add RAMWN/TG-RAMWN components or stack reliability, uncertainty, trust, GNN, or multiple auxiliary mechanisms into the proposed method.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p14_candidate_replacements/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p14_candidate_replacements/`
- Experiment log: `paper/experiment_log/P14.md` (format in `CLAUDE.md`)
- Fill the rows this prompt owns in `paper/tables/supp_s2_candidate_examples.md`

<details><summary>Result table skeleton — Experiment 6</summary>

| **Target** | **Original ID** | **Candidate ID** | **Original label** | **CF label** | **Distance** | **Matching score** |
|----|----|----|----|----|----|----|
| Text |  |  |  |  |  |  |
| Audio |  |  |  |  |  |  |
| Visual |  |  |  |  |  |  |

</details>

## Definition of done

- [ ] Verbatim prompt fully executed (or BLOCKED path taken with evidence)
- [ ] Outputs committed; no raw data, large feature arrays or secrets committed
- [ ] No validation/test information used for selection, thresholds or tuning
- [ ] `paper/experiment_log/P14.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Paper table rows filled
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
