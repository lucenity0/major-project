"""Tests for the pure helpers of the P30 reproducibility audit (experiments/p30_reproducibility_audit.py)."""
from __future__ import annotations

from experiments.p30_reproducibility_audit import Item, _json_equal, baseline_cells, decimals, log_ok, shown_ok


def test_shown_ok_half_unit_of_last_digit():
    assert decimals("0.754") == 3 and decimals("12") == 0
    assert shown_ok("0.006", 0.006491202176889008)[0]
    assert not shown_ok("0.007", 0.006491202176889008)[0]  # the Table 2 slip P27 flagged
    assert shown_ok("0.0065", 0.006491202176889008)[0]
    assert shown_ok("0.4172", 0.4172298137761734)[0]


def test_baseline_cells_reads_mean_std_ci_and_seed_std():
    text = "\n".join([
        "| **Model** | **MAE ↓** | **Pearson ↑** | **CI** | **Seed Std** |",
        "|---|---|---|---|---|",
        "| Text | 0.450 ± 0.005 | 0.573 ± 0.011 | MAE [0.420, 0.482]; r [0.505, 0.630] | MAE 0.005; r 0.011 |",
        "",
        "| Model | Source | MAE ↓ | Pearson ↑ | Acc-2 ↑ | F1 ↑ |",
        "|---|---|---|---|---|---|",
        "| **T+A+V (plain concatenation)** | P08 | **0.399 ± 0.004** | 0.668 ± 0.008 | 0.804 ± 0.012 | 0.805 ± 0.012 |",
        "| Gating (P21) | P21 | 0.413 ± 0.009 | 0.641 ± 0.014 | 0.795 ± 0.009 | 0.799 ± 0.009 |",
    ])
    cells = baseline_cells(text)
    text_cells = [c for c in cells if c["model"] == "Text"]
    assert len(text_cells) == 10  # 2 metrics x (mean, std) + 4 CI ends + 2 seed stds
    tav = [c for c in cells if c["model"] == "T+A+V"]
    assert len(tav) == 8 and {c["metric"] for c in tav} == {"mae", "pearson", "acc2", "f1"}
    assert not [c for c in cells if c["model"] not in ("Text", "T+A+V")]  # gating rows are not baseline rows


def test_log_ok_finds_missing_sections_and_fingerprint():
    sections = ["## What was done", "## Key results", "## Files produced", "## Decisions and thresholds",
                "## Ambiguities and deviations from the prompt", "## Negative or unexpected results",
                "## Gate / stopping-rule outcome", "## Notes for the paper"]
    head = ["# P20 — Title", "Issue: #21 · PR: #54 · Branch: p20-x · Status: DONE",
            "Ran: a → b · Machine fingerprint: a4709e9c5b97ab43 · Claude Code 2.1.286 · Model: m", ""]
    full = "\n".join(head + ["## In plain words", "x"] + [f"{s}\nx" for s in sections])
    r = log_ok(full, 20)
    assert r["title"] and r["issue_line"] and r["model_line"] and r["fingerprint"] == "a4709e9c5b97ab43" and not r["missing_sections"]
    r = log_ok("\n".join(head + [f"{s}\nx" for s in sections]), 20)
    assert r["missing_sections"] == ["## In plain words"]  # required from P15 on
    assert not log_ok("\n".join(head + [f"{s}\nx" for s in sections]).replace("# P20", "# P10"), 10)["missing_sections"]


def test_item_status_found_and_final():
    it = Item("K1", "t", "r")
    it.add("a", True)
    assert it.final == "PASS" and it.found == "PASS"
    it.found_checks = [{"check": "a", "ok": False}]
    assert it.found == "FAIL" and it.final == "PASS"
    it.na = "reason"
    assert it.final == "NOT APPLICABLE"
    empty = Item("A1", "t", "r")
    assert empty.final == "FAIL"  # an item with no evidence never passes


def test_json_equal_tolerates_float_noise_only():
    assert _json_equal({"a": [1.0, 2.0]}, {"a": [1.0, 2.0 + 1e-12]})
    assert not _json_equal({"a": 1.0}, {"a": 1.001})
    assert not _json_equal({"a": 1}, {"b": 1})
