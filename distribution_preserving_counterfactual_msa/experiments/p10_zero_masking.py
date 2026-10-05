"""P10: zero masking of one modality at a time (interventions/CONVENTIONAL_SPEC.md).

    .venv/Scripts/python -m experiments.p10_zero_masking
"""
import sys
from functools import partial

from common import features as F
from experiments.conventional_runner import run_conventional
from interventions.conventional import zero_mask


def conditions(r):
    return [(m, "zero", partial(zero_mask, modality=m)) for m in F.MODALITIES], {"replacement": "zero vector in raw pooled space"}


if __name__ == "__main__":
    sys.exit(run_conventional("P10", "zero_masking", "Zero masking", "zero", conditions))
