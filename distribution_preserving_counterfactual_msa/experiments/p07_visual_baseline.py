"""P07: visual-only baseline (shared protocol in experiments/baseline_training.py).

    .venv/Scripts/python -m experiments.p07_visual_baseline
"""
import sys

from experiments.baseline_training import run_baseline

if __name__ == "__main__":
    sys.exit(run_baseline("P07", "visual_baseline", "Train visual-only baseline", "visual"))
