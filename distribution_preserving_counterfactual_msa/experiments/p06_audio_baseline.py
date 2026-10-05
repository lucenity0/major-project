"""P06: audio-only baseline (shared protocol in experiments/baseline_training.py).

    .venv/Scripts/python -m experiments.p06_audio_baseline
"""
import sys

from experiments.baseline_training import run_baseline

if __name__ == "__main__":
    sys.exit(run_baseline("P06", "audio_baseline", "Train audio-only baseline", "audio"))
