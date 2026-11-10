"""Post-hoc (not pre-registered) diagnostic: why mean replacement agrees best with corruption sensitivity in P25.

Written after G5 was judged FAIL (P25) and after the G5 decision on #26. It cannot change any gate, verdict or number;
it only describes how the frozen model's predictions move under each intervention and under the P24 occlusion.

It needs no labels: it compares the per-row prediction changes Δpred = ŷ_after − ŷ_original of the primary frozen
model (seed 0) on the 457 test rows, from the committed P19 and P24 prediction files.
- (1) Spearman of signed Δpred, intervention vs occlusion, pooled over (row, modality) pairs, per severity
- (2) share of (row, modality) pairs in which intervention and severe occlusion move the prediction the same way
- (3) text: corr(Δpred, ŷ_original); strongly negative = pulled toward the middle of the scale
- (4) within-modality Spearman of |Δpred| against severe occlusion (does the size of the change track the damage?)
- (5) mean |Δpred| per modality

    .venv/Scripts/python -m experiments.posthoc_g5_mechanism
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P19 = ROOT / "results/p19_compute_cmc/predictions.csv"
P24 = ROOT / "results/p24_controlled_corruption/predictions.csv"
OUT = ROOT / "results/posthoc_notes/g5_mechanism.json"
MODALITIES = ("text", "audio", "visual")
CONDITIONS = ("zero", "mean", "noise_medium", "proposed", "random")
SEVERITIES = ("mild", "medium", "severe")


def rank_corr(a: np.ndarray, b: np.ndarray) -> float:
    return float(pd.Series(np.ravel(a)).rank().corr(pd.Series(np.ravel(b)).rank()))


def main() -> int:
    cmc = pd.read_csv(P19, dtype={"id": str})
    cor = pd.read_csv(P24, dtype={"id": str})
    cmc = cmc[cmc.model_seed == 0]
    cor = cor[(cor.model_seed == 0) & (cor.split == "test")]
    orig = cmc[cmc.condition == "original"].set_index("id")["pred"]
    ids = orig.index
    orig24 = cor[cor.severity == "none"].set_index("id")["pred"].loc[ids]
    o = orig.loc[ids].to_numpy()

    def delta(df: pd.DataFrame, col: str, value: str) -> np.ndarray:
        s = df[df[col] == value]
        return np.column_stack([s[s.modality == m].set_index("id")["pred"].loc[ids].to_numpy() - o for m in MODALITIES])

    d = {c: delta(cmc, "condition", c) for c in CONDITIONS}
    s = {v: delta(cor, "severity", v) for v in SEVERITIES}

    def same_direction(a: np.ndarray, b: np.ndarray) -> float:
        x, y = np.sign(a).ravel(), np.sign(b).ravel()
        ok = (x != 0) & (y != 0)
        return float(np.mean(x[ok] == y[ok]))

    r4 = lambda v: round(v, 4)
    res = {
        "status": "post-hoc, not pre-registered; cannot change G5 (FAIL) or any verdict",
        "rows": int(len(ids)),
        "original_predictions_identical_in_P19_and_P24": bool(np.allclose(o, orig24.to_numpy(), atol=1e-6)),
        "signed_delta_spearman_pooled": {c: {v: r4(rank_corr(d[c], s[v])) for v in SEVERITIES} for c in CONDITIONS},
        "same_direction_share_vs_severe": {c: r4(same_direction(d[c], s["severe"])) for c in CONDITIONS},
        "text_pull_toward_middle_corr": {**{c: r4(float(np.corrcoef(d[c][:, 0], o)[0, 1])) for c in CONDITIONS},
                                         "occlusion_severe": r4(float(np.corrcoef(s["severe"][:, 0], o)[0, 1]))},
        "within_modality_size_spearman_vs_severe": {
            c: {m: r4(rank_corr(np.abs(d[c][:, j]), np.abs(s["severe"][:, j]))) for j, m in enumerate(MODALITIES)}
            for c in CONDITIONS},
        "mean_abs_delta": {k: {m: r4(float(np.abs(v[:, j]).mean())) for j, m in enumerate(MODALITIES)}
                           for k, v in list(d.items()) + [(f"occlusion_{x}", s[x]) for x in SEVERITIES]},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
