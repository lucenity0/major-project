"""P08: simple multimodal baseline: plain concatenation [z_T, z_A, z_V] followed by the shared prediction head.

No attention, modality reliability, uncertainty, trust gates, GNNs, auxiliary losses or adaptive weighting
(protocol Prompt 8, SR6). Shared protocol in experiments/baseline_training.py.

    .venv/Scripts/python -m experiments.p08_multimodal_concat_baseline
"""
import sys

from experiments.baseline_training import run_baseline

if __name__ == "__main__":
    sys.exit(run_baseline("P08", "multimodal_concat_baseline", "Train simple multimodal baseline", "concat"))
