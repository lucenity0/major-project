import pytest

from analysis.integrated import BETTER, NOT_SIGNIFICANT, WORSE, cell, marker, number, side


def test_side():
    assert side((0.01, 0.2)) == "higher"
    assert side((-0.3, -0.001)) == "lower"
    assert side((-0.1, 0.1)) == "not significant"
    assert side((0.0, 0.1)) == "not significant"      # touching 0 is not "entirely above"
    with pytest.raises(ValueError):
        side((0.2, 0.1))


def test_marker_follows_the_row_direction():
    assert marker((0.1, 0.2), "up") == BETTER         # proposed higher on a higher-is-better row
    assert marker((0.1, 0.2), "down") == WORSE        # proposed higher on a lower-is-better row
    assert marker((-0.2, -0.1), "down") == BETTER
    assert marker((-0.2, -0.1), "up") == WORSE
    assert marker((-0.1, 0.1), "up") == NOT_SIGNIFICANT
    assert marker((-0.1, 0.1), "down") == NOT_SIGNIFICANT
    with pytest.raises(ValueError):
        marker((0.1, 0.2), "sideways")


def test_marker_checks_the_source_label():
    assert marker((-0.2, -0.1), "down", "lower") == BETTER
    with pytest.raises(ValueError):
        marker((-0.2, -0.1), "down", "higher")
    with pytest.raises(ValueError):
        marker((-0.1, 0.1), "up", "higher")


def test_formatting():
    assert number(-0.00061, 4) == "−0.0006"
    assert number(0.112, 3, signed=True) == "+0.112"
    assert cell(None, None, 3) == "—"
    assert cell(0.0530, (0.0516, 0.0565), 4, mark=BETTER) == "0.0530 [0.0516, 0.0565] ✓"
    assert cell(0.065, (0.015, 0.112), 3, signed=True) == "+0.065 [+0.015, +0.112]"
