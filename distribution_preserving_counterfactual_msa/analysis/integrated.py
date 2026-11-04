"""Integrated intervention-quality table (P26): comparison markers and cell formatting, by
analysis/INTEGRATED_TABLE_SPEC.md (sections 3-4).

Nothing here computes a statistic. The markers label paired differences "proposed - X" that the owning prompts
(P16-P25) already computed, and the formatting copies their estimates and 95% CIs. No composite score is formed.
"""
from __future__ import annotations

from typing import Sequence

BETTER, WORSE, NOT_SIGNIFICANT = "✓", "✗", "≈"
DIRECTIONS = ("up", "down")   # the row's better direction: "up" = higher is better, "down" = lower is better


def side(ci: Sequence[float]) -> str:
    """'higher' / 'lower' when the 95% CI of a difference lies entirely above / below 0, else 'not significant'."""
    lo, hi = float(ci[0]), float(ci[1])
    if lo > hi:
        raise ValueError(f"CI bounds out of order: {ci}")
    return "higher" if lo > 0 else "lower" if hi < 0 else "not significant"


def marker(ci: Sequence[float], direction: str, result: str | None = None) -> str:
    """Marker for the paired difference proposed - X with 95% CI `ci`, on a row whose better direction is `direction`.

    `result` is the owning prompt's own significance label for the same difference. When given, it must agree with
    the CI, so a wrongly signed or mislabelled difference fails loudly instead of flipping a marker.
    """
    if direction not in DIRECTIONS:
        raise ValueError(f"direction must be one of {DIRECTIONS}, got {direction!r}")
    s = side(ci)
    if result is not None and result != s:
        raise ValueError(f"source label {result!r} disagrees with CI {tuple(ci)} ({s})")
    if s == "not significant":
        return NOT_SIGNIFICANT
    return BETTER if s == ("higher" if direction == "up" else "lower") else WORSE


def number(value: float, decimals: int, signed: bool = False) -> str:
    """A number as in the paper tables: fixed decimals, a typographic minus, an explicit + when `signed`."""
    text = f"{value:+.{decimals}f}" if signed else f"{value:.{decimals}f}"
    return text.replace("-", "−")


def cell(estimate: float | None, ci: Sequence[float] | None, decimals: int, signed: bool = False,
         mark: str | None = None) -> str:
    """'estimate [low, high]' plus an optional marker; '—' for an undefined cell."""
    if estimate is None:
        return "—"
    text = f"{number(estimate, decimals, signed)} [{number(ci[0], decimals, signed)}, {number(ci[1], decimals, signed)}]"
    return f"{text} {mark}" if mark else text
