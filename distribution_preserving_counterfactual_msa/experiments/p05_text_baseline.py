"""P05: text-only baseline (shared protocol in experiments/baseline_training.py).

    .venv/Scripts/python -m experiments.p05_text_baseline
"""
import sys

from experiments.baseline_training import run_baseline

if __name__ == "__main__":
    sys.exit(run_baseline("P05", "text_baseline", "Train text-only baseline", "text"))
