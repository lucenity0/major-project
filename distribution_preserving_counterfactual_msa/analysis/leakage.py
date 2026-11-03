"""Cross-modal leakage and Gate G3, as pre-registered in analysis/GATE_CRITERIA.md (the G3 section written in P14 and
the "P18 reporting" section).

Frozen probes p_{m->k} are ridge regressions from z_m to the CH-SIMS label l_k, fitted on training rows only with
alpha chosen by validation MSE (interventions.counterfactual.fit_probe). For target modality m, an original x and its
intervened representation y (a replacement c, or a conventional intervention), per row:
- leakage into k != m      |p_{m->k}(z_m(y)) - p_{m->k}(z_m(x))|
- probe target change      |p_{m->m}(z_m(y)) - p_{m->m}(z_m(x))|   (descriptive only; not used by G3)

G3 compares the proposed replacement's leakage with the random training replacement's through paired bootstrap
differences (the same resampled rows for every quantity). CH-SIMS labels are semantic supervision (SR5).
"""
from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.linear_model import Ridge

from analysis.semantic import ci, estimate, significance
from interventions.counterfactual import fit_probe

MODALITIES = ("text", "audio", "visual")
LABEL_KEY = {"text": "T", "audio": "A", "visual": "V"}


def fit_probes(z: dict[str, np.ndarray], labels: dict[str, np.ndarray], train: np.ndarray, valid: np.ndarray,
               alphas: list[float]) -> tuple[dict[tuple[str, str], Ridge], dict[tuple[str, str], dict[str, Any]]]:
    """All nine probes p_{m->k}: z_m -> l_k (labels keyed 'T'/'A'/'V'), fitted on `train` rows, alpha on `valid` rows."""
    probes, info = {}, {}
    for m in MODALITIES:
        for k in MODALITIES:
            y = np.asarray(labels[LABEL_KEY[k]], dtype=np.float64)
            probes[m, k], info[m, k] = fit_probe(z[m][train], y[train], z[m][valid], y[valid], alphas)
    return probes, info


def probe_change(probe: Ridge, zx: np.ndarray, zy: np.ndarray) -> np.ndarray:
    """|p(z_m(y)) - p(z_m(x))| per row."""
    return np.abs(probe.predict(zy) - probe.predict(zx))


def per_row(probes: dict[tuple[str, str], Ridge], m: str, zx: np.ndarray, zy: np.ndarray) -> dict[str, Any]:
    """Per-row probe target change and leakage into every k != m, for target m."""
    return {"target_change": probe_change(probes[m, m], zx, zy),
            "leakage": {k: probe_change(probes[m, k], zx, zy) for k in MODALITIES if k != m}}


def quantities(rows: dict[str, Any], boot: np.ndarray) -> dict[str, Any]:
    """Probe target change and leakage per k, each as a mean with its bootstrap CI and draws."""
    return {"target_change": estimate(rows["target_change"], boot),
            "leakage": {k: estimate(v, boot) for k, v in rows["leakage"].items()}, "rows": len(rows["target_change"])}


def paired(a: np.ndarray, b: np.ndarray, boot: np.ndarray) -> dict[str, Any]:
    """Mean of a - b with its paired bootstrap CI and significance ('lower' / 'higher' / 'not significant')."""
    d = np.asarray(a, dtype=np.float64) - np.asarray(b, dtype=np.float64)
    c = ci(d[boot].mean(axis=1))
    return {"difference": float(d.mean()), "ci": c, "result": significance(c)}


def g3_conditions(proposed: dict[str, Any], random: dict[str, Any], m: str, boot: np.ndarray) -> list[dict[str, Any]]:
    """The two G3 conditions of target m: Leakage_{m->k} - Leakage^rand_{m->k} significantly < 0, for each k != m.
    A difference significantly > 0 is a FAIL condition."""
    out = []
    for k in proposed["leakage"]:
        r = paired(proposed["leakage"][k], random["leakage"][k], boot)
        out.append({"target": m, "k": k, **r, "required": "lower", "holds": r["result"] == "lower",
                    "opposite": r["result"] == "higher"})
    return out


def g3_outcome(conditions: list[dict[str, Any]]) -> dict[str, Any]:
    """Gate G3 exactly as pre-registered: PASS when all six differences are significantly < 0; FAIL when any is
    significantly > 0; NEEDS-JUDGEMENT otherwise."""
    holds = sum(c["holds"] for c in conditions)
    opposite = sum(c["opposite"] for c in conditions)
    outcome = "FAIL" if opposite else "PASS" if holds == len(conditions) else "NEEDS-JUDGEMENT"
    return {"outcome": outcome, "conditions": len(conditions), "holding": holds, "opposite": opposite,
            "failing_conditions": [f"{c['target']}->{c['k']}" for c in conditions if c["opposite"]],
            "not_holding": [f"{c['target']}->{c['k']}" for c in conditions if not c["holds"]]}


def probe_record(probe: Ridge, info: dict[str, Any], m: str, k: str) -> dict[str, Any]:
    """JSON record of a frozen probe: input modality, target label, alpha, validation fit, coefficients."""
    return {"input": m, "target": LABEL_KEY[k], "alpha": info["alpha"], "valid_mse": info["valid_mse"][info["alpha"]],
            "valid_mse_by_alpha": {str(a): v for a, v in info["valid_mse"].items()}, "valid_pearson": info["valid_pearson"],
            "coef": probe.coef_.tolist(), "intercept": float(probe.intercept_)}
