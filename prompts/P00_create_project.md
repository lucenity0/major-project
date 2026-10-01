**Phase 0 — Standalone Project Setup** · Prompt 0 of 30

Run on Saanvi's laptop with **`/run-prompt 0`** (see `RUNBOOK.md`). Repo rules are in `CLAUDE.md`.

## Prompt (verbatim from the protocol — run this)

> Create a completely new project named distribution_preserving_counterfactual_msa for multimodal sentiment analysis.\
> Do not import or reuse any code, checkpoints, reliability scores, trust gates, uncertainty estimates, quality scores,\
> or previous results from RAMWN or TG-RAMWN.\
> \
> Create this directory structure:\
> data/raw, data/processed, data/splits, features/text, features/audio, features/visual,\
> models, interventions, corruption, experiments, analysis, configs, results, figures, logs.\
> \
> Create requirements.txt, README.md, config.yaml, seed management, experiment logging, and a reproducible run configuration.\
> Do not implement the research method yet. First make the project executable and reproducible.

## Context

| | |
|---|---|
| Problem-statement experiment | — |
| Paper tables | — |
| Paper figures | — |
| RQ / hypothesis | — |
| Depends on | — |

### Notes for this step

- The project folder `distribution_preserving_counterfactual_msa/` is created **inside this repo** (repo root holds docs/prompts/workflow tooling).
- Also create `distribution_preserving_counterfactual_msa/ENVIRONMENT.md` from `python3 scripts/machine_fingerprint.py` (OS, CPU/GPU, RAM, Python, hashed machine ID) plus Claude Code version and model. Every later prompt is checked against this fingerprint, because the professor requires all prompts to run on this one laptop.
- Pick a Python version with wheels for the libraries you need (3.11 or 3.12 is the safe choice for PyTorch) and pin exact versions in `requirements.txt`.
- Make sure large data never gets committed: extend the root `.gitignore` if the project adds new data/feature/cache locations.

### Applicable stopping rules

- **SR6.** Do not add RAMWN/TG-RAMWN components or stack reliability, uncertainty, trust, GNN, or multiple auxiliary mechanisms into the proposed method.

## Expected outputs

- Results (machine-readable + report): `distribution_preserving_counterfactual_msa/results/p00_create_project/`
- Figures: `distribution_preserving_counterfactual_msa/figures/p00_create_project/`
- Experiment log: `paper/experiment_log/P00.md` (format in `CLAUDE.md`)

## Definition of done

- [ ] Verbatim prompt fully executed (or BLOCKED path taken with evidence)
- [ ] Outputs committed; no raw data, large feature arrays or secrets committed
- [ ] No validation/test information used for selection, thresholds or tuning
- [ ] `paper/experiment_log/P00.md` written (incl. decisions, deviations, negative results, machine/model)
- [ ] Filled result table posted as a comment on this issue
- [ ] PR opened with `Closes` this issue, `no-ai-attribution` check green
