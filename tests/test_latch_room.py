"""Every latch has room to spring up: the plug goes far enough past its latched place.

Pressed down by the ceiling of its receptacle, a latch's lug reaches further back than at rest. It springs
up into its window only once the plug has gone past the latched place by that much, before the plug is
stopped. An engine whose contacts give a little hides a margin that is too small; one whose contacts do
not leaves the latch pressed down, and the plug comes out at the first pull."""

import numpy as np
import pytest

from filaire import dp, lc, rj45, sata

MARGIN = 0.15e-3  # m, beyond what the lug needs


def _turned(points, anchor, angle):
    """Points turned about the latch's hinge, along X."""
    c, s = np.cos(angle), np.sin(angle)
    return (points - anchor) @ np.array([[1, 0, 0], [0, c, -s], [0, s, c]]).T + anchor


def _needed(latch, ceiling, edge) -> float:
    """How far past its latched place a plug must be for this latch to pass from pressed to rest."""
    highest = {id(h): np.asarray(h)[np.asarray(h)[:, 1].argmax()] for h in latch.hulls}
    # the lugs: above the ceiling inside the receptacle; the tail of the lever is outside it
    lugs = [np.asarray(h) for h in latch.hulls if highest[id(h)][1] > ceiling and highest[id(h)][2] > 0]
    points, anchor = np.vstack(lugs), np.asarray(latch.anchor)
    needed = 0.0
    for angle in np.linspace(0, max(latch.limits, key=abs), 2000):  # from rest to pressed as far as it goes
        above = _turned(points, anchor, angle)
        above = above[above[:, 1] > ceiling]
        if not len(above):
            return needed
        needed = max(needed, edge - above[:, 2].min())
    raise AssertionError("the latch cannot be pressed under the ceiling")


def _latch(module, *args):
    return next(m for m in module.plug("#000000", *args)["moving"] if m.joint == "revolute")


@pytest.mark.parametrize("force", lc.SPRING_FORCE)
def test_lc_whatever_the_spring_of_its_ferrule(force):
    room = min(lc.STOP - lc.HOUSING[1], lc.FERRULE_TRAVEL - force / lc.SPRING_RATE)
    needed = _needed(_latch(lc, force), lc.CEIL, lc.window_edge())
    assert 0 < needed < room - MARGIN


def test_rj45():
    needed = _needed(_latch(rj45), rj45.CEIL, rj45.recess_edge())
    assert 0 < needed < rj45.STOP - rj45.HOUSING[1] - MARGIN


def test_sata():
    needed = _needed(_latch(sata), sata.CEIL, sata.depression_edge())
    assert 0 < needed < min(sata.STOP - sata.FRONT, sata.CAVITY) - MARGIN


def test_displayport():
    needed = _needed(_latch(dp), dp.CEIL, dp.hole_edge())
    assert 0 < needed < dp.STOP - dp.FRONT - MARGIN
