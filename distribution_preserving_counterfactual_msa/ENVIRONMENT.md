# Environment: the one machine for P00–P30

The professor requires every prompt P00–P30 to run on this one laptop. Before every prompt from P01 on,
`/run-prompt` compares the line below with `python3 scripts/machine_fingerprint.py --short` and stops on a
mismatch. Every run under `logs/` also records the fingerprint in its `meta.json`, and `common.experiment.Run`
refuses to start on another machine (`reproducibility.require_same_machine` in `config.yaml`).

Machine fingerprint: a4709e9c5b97ab43

Recorded by P00 on 2026-10-01 (UTC). The fingerprint is the first 16 hex characters of
SHA-256(Windows MachineGuid | CPU architecture). The raw MachineGuid is never stored.

## `python3 scripts/machine_fingerprint.py`

```json
{
  "fingerprint": "a4709e9c5b97ab43",
  "fingerprint_source": "MachineGuid",
  "os": "Windows 11",
  "os_version": "10.0.26300",
  "arch": "AMD64",
  "cpu": "AMD64 Family 25 Model 68 Stepping 1, AuthenticAMD",
  "cpu_count": 16,
  "ram_gb": null,
  "gpu": "NVIDIA GeForce RTX 3050 6GB Laptop GPU",
  "python": "3.12.10"
}
```

On Windows the script reports only a generic CPU string and `ram_gb: null`. The hardware table below gives the
values from Windows (WMI) and `nvidia-smi`.

## Hardware

| | |
|---|---|
| CPU | AMD Ryzen 7 7735HS with Radeon Graphics, 8 cores / 16 threads |
| RAM | 16 GB installed (15.2 GB visible to Windows) |
| GPU (used by PyTorch) | NVIDIA GeForce RTX 3050 6GB Laptop GPU, 6144 MiB, compute capability 8.6, driver 582.05 (supports CUDA 13.0) |
| GPU (integrated) | AMD Radeon 680M, not used |
| Disk | C: 338 GB free at setup |

## Software

| | |
|---|---|
| OS | Windows 11 Home Single Language, version 10.0.26300 (build 26300), AMD64 |
| Python | 3.12.10 (python.org build), project virtual environment in `.venv/` (git-ignored), pip 25.0.1 |
| PyTorch | 2.14.1+cu130 (CUDA runtime 13.0, cuDNN 9.24.0); compiled for sm_75 to sm_120, including the GPU's sm_86 |
| Python packages | exact pins in `requirements.txt` (direct) and `requirements-lock.txt` (full environment) |
| git | 2.55.0.windows.3; this clone uses `core.autocrlf=input` and `core.hooksPath=.githooks` |
| GitHub CLI | 2.101.0 |
| Shell | Git Bash 5.3.15 |
| Claude Code | 2.1.286 |
| Model | claude-opus-5-5 (Opus 5.5), pinned in `.claude/settings.json` |

## Recreate the Python environment

From `distribution_preserving_counterfactual_msa/`, in Git Bash:

```bash
python3 -m venv .venv                                  # must be Python 3.12
.venv/Scripts/python -m pip install -r requirements-lock.txt
.venv/Scripts/python -m pytest                         # unit tests
.venv/Scripts/python -m experiments.p00_smoke_test     # reproducibility smoke test
```

## Changes during the study

If the OS, NVIDIA driver, Python or any package changes after P00, add a row here in the PR of the prompt
where it happened (date, what changed, why) and mention it in that prompt's experiment log. The machine
fingerprint must never change.

| Date | Prompt | Change | Reason |
|---|---|---|---|
| 2026-10-01 | P02 | Added `transformers==5.18.0` and its dependencies (see `requirements-lock.txt`). Pretrained artifacts: `google-bert/bert-base-chinese` @ `8f23c25`, `openai/whisper-small` @ `973afd2`, in the Hugging Face cache outside the repo. | Alignment checks: re-tokenizing transcripts, recomputing BERT features, ASR. |
| 2026-10-01 | P02 | `av==19.0.0` (PyAV) was installed and then removed. | Windows Smart App Control blocks its DLLs ("An Application Control policy has blocked this file"). The same policy makes every ffmpeg/ffprobe launch take about 5 s, so media is decoded with ffmpeg, many clips per call. |
| 2026-10-07 | P15 | `pandas` 3.0.6 → **3.0.5** (`requirements.txt`, `requirements-lock.txt`). Nothing else changed. | From 2026-10-07 23:09 IST, Windows Smart App Control blocked one file of the pandas 3.0.6 wheel, `pandas/_libs/ops_dispatch.cp312-win_amd64.pyd` (Code Integrity events 3033/3077, error 4551), so pandas could not be imported. The same file had loaded without problems from P00 to P15 (last on 2026-10-05). A fresh byte-identical copy was also blocked, while the 3.0.5 build loads, so the block is on the 3.0.6 file hash. Before switching, the full test suite passed under 3.0.5, and re-running P14 candidate selection under 3.0.5 reproduced `candidates.csv` (sha256 `0233cc85…`), the figure and all statistics byte for byte; only run id and commit differed. The verification run was then discarded. Earlier results are unaffected. |
