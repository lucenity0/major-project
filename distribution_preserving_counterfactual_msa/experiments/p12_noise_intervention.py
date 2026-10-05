"""P12: mild / medium / severe Gaussian noise on one modality at a time (interventions/CONVENTIONAL_SPEC.md).

Noise scale per dimension = severity factor x the TRAINING-split std of the raw pooled representation
(the frozen normalisation std); RNG = derive_seed(0, "P12", modality, severity), one draw per test row.

    .venv/Scripts/python -m experiments.p12_noise_intervention
"""
import sys
from functools import partial

import numpy as np

from common import features as F
from common.seed import derive_seed
from experiments.conventional_runner import run_conventional
from interventions.conventional import NOISE_SEVERITY, gaussian_noise


def conditions(r):
    stats = F.load_normalization()
    conds, meta = [], {"scale_rule": "s x training std per dimension (features/normalization_train.json)", "conditions": []}
    for m in F.MODALITIES:
        sd = stats[m][1]
        for sev, s in NOISE_SEVERITY.items():
            conds.append((m, sev, partial(gaussian_noise, modality=m, train_std=sd, severity=sev)))
            meta["conditions"].append({"modality": m, "severity": sev, "s": s, "rng_seed": derive_seed(0, "P12", m, sev),
                                       "noise_std_range": [float(s * sd.min()), float(s * sd.max())],
                                       "noise_std_mean": float(s * sd.mean())})
    return conds, meta


if __name__ == "__main__":
    sys.exit(run_conventional("P12", "noise_intervention", "Noise intervention", "noise", conditions))
