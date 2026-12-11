"""A pressed latch goes down into the pocket in its housing's top, not through the housing, and is
then low enough to clear the receptacle's catch."""

import pytest

from filaire import lc, rj45, sata

TOP = {rj45: rj45.HH, lc: lc.HW, sata: sata.HH}


@pytest.mark.parametrize("mod", [rj45, lc, sata], ids=["rj45", "lc", "sata"])
def test_the_pressed_latch_stays_above_the_pocket_floor(mod):
    width, depth, _ = mod.POCKET
    plate, *lugs = mod._lever_points(mod.REST + mod.LATCH_RANGE[0])
    assert plate[:, 1].min() > TOP[mod] - depth  # above the pocket's floor
    assert abs(plate[:, 0]).max() < width  # within its sides
    assert max(lug[:, 1].max() for lug in lugs) < mod.CEIL  # clear of the catch


@pytest.mark.parametrize("mod", [rj45, lc, sata], ids=["rj45", "lc", "sata"])
def test_the_pocket_reaches_back_past_the_tail(mod):
    _, _, back = mod.POCKET
    plate, *_ = mod._lever_points(mod.REST + mod.LATCH_RANGE[0])
    assert back < plate[:, 2].min()
