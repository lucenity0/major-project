# distribution_preserving_counterfactual_msa

The research project of the study *Distribution-Preserving Counterfactual Intervention for Faithful Modality
Attribution in Multimodal Sentiment Analysis*. The study itself, its rules and its prompts are described one level
up: [`../README.md`](../README.md), [`../CLAUDE.md`](../CLAUDE.md), [`../docs/`](../docs/).

**Standalone.** Nothing from RAMWN / TG-RAMWN is imported, copied or reused: no code, checkpoints,
reliability/uncertainty/trust/quality scores or results (stopping rule SR6).

**Status.** P00 created the executable, reproducible skeleton. No part of the research method is implemented yet.
Later prompts add code in the folders below.

## Layout

| Folder | Holds | Committed? |
|---|---|---|
| `data/raw/` | CH-SIMS (P01) and CMU-MOSEI (P28) exactly as downloaded | no (licence), only `.gitkeep` |
| `data/processed/` | derived data | no |
| `data/splits/` | official split ID lists and manifests | yes (small) |
| `features/text/`, `features/audio/`, `features/visual/` | fixed feature arrays (P03) | arrays no; manifests with SHA-256 yes |
| `models/` | model code: unimodal baselines (P05–P07), concatenation baseline (P08), gating/attention (P21–P22) | yes |
| `interventions/` | zero, mean, noise (P10–P12) and the counterfactual replacement (P14) | yes |
| `corruption/` | controlled modality corruption (P24) | yes |
| `experiments/` | entry points, one module per prompt (`python -m experiments.pNN_<name>`) | yes |
| `analysis/` | analysis code and pre-registered `GATE_CRITERIA.md` | yes |
| `configs/` | one YAML per experiment, merged over `config.yaml` | yes |
| `results/pNN_<slug>/` | machine-readable results (JSON/CSV) and a short `report.md` per prompt | yes |
| `figures/pNN_<slug>/` | figures per prompt | yes |
| `logs/pNN_<slug>/` | one folder per run (see below) and long-job logs | text yes, binaries no |
| `common/` | shared infrastructure: paths, config, seeds, run logging, environment capture | yes |
| `tests/` | unit tests (`pytest`) | yes |

The root `.gitignore` keeps raw/processed data, feature arrays, caches, media and `.venv/` out of git, and
`tests/test_structure.py` checks this.

## Setup

Python 3.12 is required (`config.yaml` → `project.python`). The exact environment of this study is recorded in
[`ENVIRONMENT.md`](ENVIRONMENT.md). From this folder, in Git Bash:

```bash
python3 -m venv .venv
.venv/Scripts/python -m pip install -r requirements-lock.txt     # bin/ instead of Scripts/ on macOS/Linux
.venv/Scripts/python -m pytest                                   # unit tests
.venv/Scripts/python -m experiments.p00_smoke_test               # reproducibility smoke test
```

`requirements.txt` lists the direct dependencies. `requirements-lock.txt` freezes the whole environment.
Both use exact pins. PyTorch is the CUDA 13.0 build (`+cu130`) from the PyTorch package index.

## Running an experiment

Run every experiment from this folder as a module:

```bash
.venv/Scripts/python -m experiments.p00_smoke_test [--config configs/x.yaml] [--seed N] [--set key.sub=value ...]
```

The run configuration resolves in this order, later winning: `config.yaml` → the experiment's `configs/*.yaml`
→ `--seed` / `--set`. A `--set` key must already exist, so a typo fails instead of being ignored.

## Seeds and determinism

- `config.yaml` fixes the seeds before any result exists. A single-seed run uses `reproducibility.seed`. Every
  multi-seed result uses the five seeds in `reproducibility.seeds`. Seeds are never picked after seeing results.
- `common.seed.set_seed()` seeds Python, NumPy and PyTorch (CPU and GPU) and turns on deterministic PyTorch
  kernels (`torch.use_deterministic_algorithms`, cuDNN deterministic, `CUBLAS_WORKSPACE_CONFIG`). `Run` calls it
  for you.
- Pass explicit generators (`numpy_rng`, `torch_generator`) to sampling code and DataLoaders. Use
  `derive_seed(seed, "noise", "audio")` when one run needs independent streams. Its values are stable across
  processes and Python versions.
- Don't rely on the iteration order of a set of strings. Python randomises it per process, so sort first.

## Experiment logging

Every run executes inside `common.experiment.Run`:

```python
config = load_config("configs/p05_text_baseline.yaml")
for seed in config["reproducibility"]["seeds"]:
    with Run("P05", "text_baseline", "train", config, seed=seed) as run:
        run.logger.info("training on %s", run.device)
        run.log_metrics(step=epoch, val_mae=mae)
```

Each run creates `logs/pNN_<slug>/<name>_<UTC start>_seed<seed>/` with:

- `config.yaml`: the fully resolved config, including the seed actually used
- `meta.json`: seed record, device, config SHA-256, git commit, any uncommitted changes to project code or
  configs (run outputs in `logs/`, `results/` and `figures/` don't count), machine fingerprint, Python,
  PyTorch, CUDA and package versions, start/end time, and status `completed` or `failed`
- `run.log`: everything the run logged
- `metrics.jsonl`: one JSON object per `log_metrics()` call

A `Run` refuses to start on a machine whose fingerprint differs from `ENVIRONMENT.md`. For a clean provenance
trail, run final experiments from committed code. `meta.json` records it when the tree had uncommitted changes.

## Rules that the code supports

- Means, noise scales, normalisation statistics, candidate pools and probes come from the **training split only**.
  Model selection and thresholds use validation, never test.
- Anything a prompt says to define before running (and every gate criterion in `analysis/GATE_CRITERIA.md`) is
  committed and pushed in its own commit before the results it governs.
- After P09 the frozen baseline is never retrained. Later prompts check its SHA-256 before use.
- Statistics: at least 1,000 bootstrap resamples for 95% CIs, and mean ± std over at least 5 seeds
  (`config.yaml` → `statistics`).

## Adding a dependency

Pin it with `==` in `requirements.txt`, install it into `.venv`, then regenerate the lock file:

```bash
.venv/Scripts/python -m pip install -r requirements.txt
{ printf '%s\n' "# Full frozen environment (pip freeze of .venv)." "--extra-index-url https://download.pytorch.org/whl/cu130" ""; \
  .venv/Scripts/python -m pip freeze; } | tr -d '\r' > requirements-lock.txt
```

Note the change in that prompt's experiment log, and add a row to the "Changes" table in `ENVIRONMENT.md`. The
smoke test's `locked_packages` check fails until the installed environment matches the lock file again.
