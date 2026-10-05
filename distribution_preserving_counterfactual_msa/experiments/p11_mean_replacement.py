"""P11: replace one modality at a time with its training-set mean representation (interventions/CONVENTIONAL_SPEC.md).

The means are computed here from the 1,367 usable TRAINING rows only (no validation or test sample), saved as
results/p11_mean_replacement/train_means.json with its SHA-256, and checked against the frozen normalisation means.

    .venv/Scripts/python -m experiments.p11_mean_replacement
"""
import json
import sys
from functools import partial

import numpy as np

from common import ch_sims
from common import features as F
from common.paths import output_dir
from experiments.conventional_runner import run_conventional
from interventions.conventional import mean_replace


def conditions(r):
    manifest = F.load_manifest()
    train = F.usable(manifest, "train")
    raw = F.load_pooled("raw")
    means = {m: raw[m][train].astype(np.float64).mean(axis=0) for m in F.MODALITIES}
    stats = F.load_normalization()
    for m in F.MODALITIES:  # same training rows as the frozen normalisation
        assert np.allclose(means[m], stats[m][0], rtol=1e-6, atol=1e-5), m
    path = output_dir("results", "P11", "mean_replacement") / "train_means.json"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"rows": int(train.sum()), "split": "train (after committed exclusions)",
                   **{m: means[m].tolist() for m in F.MODALITIES}}, f)
        f.write("\n")
    meta = {"train_means": {"path": "results/p11_mean_replacement/train_means.json", "sha256": ch_sims.sha256_file(path),
                            "rows": int(train.sum()), "dims": {m: int(len(means[m])) for m in F.MODALITIES},
                            "matches_frozen_normalization_mean": True}}
    return [(m, "train_mean", partial(mean_replace, modality=m, train_mean=means[m])) for m in F.MODALITIES], meta


if __name__ == "__main__":
    sys.exit(run_conventional("P11", "mean_replacement", "Mean replacement", "mean", conditions))
