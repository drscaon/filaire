"""The articulated DisplayPort plug (dp.py): two sprung latch arms and the button that presses them."""

from dataclasses import replace

import pytest
from pxr import Usd, UsdPhysics

from filaire import dp, generate_scene, write_outputs
from filaire.cable import connector_end
from filaire.connectors import CONNECTORS
from filaire.sim.usd_reader import cable_paths, read_cable, read_sockets


@pytest.fixture(scope="module")
def dp_folder(tmp_path_factory):
    return write_outputs(generate_scene("displayport", count=2, seed=5), tmp_path_factory.mktemp("dp"))


def test_the_plug_has_two_arms_and_a_button():
    end = connector_end("dp_plug", "#1c1c1c")
    parts = {m.name: m for m in end.moving}
    assert {n: (m.joint, m.axis) for n, m in parts.items()} == {
        "Latch_R": ("revolute", "X"),
        "Latch_L": ("revolute", "X"),
        "Button": ("prismatic", "Y"),
    }
    right, left = parts["Latch_R"], parts["Latch_L"]
    assert right.anchor == left.anchor and right.limits == left.limits
    # the hooks are in front of the roots: pressing them down is a positive turn about X
    assert right.limits[1] > 0 > right.limits[0]
    assert all(h[:, 2].min() >= right.anchor[2] - 1e-9 for h in right.hulls)


def test_the_button_rests_just_above_both_arms():
    end = connector_end("dp_plug", "#1c1c1c")
    parts = {m.name: m for m in end.moving}
    stem = parts["Button"].hulls[0]
    for side in ("Latch_R", "Latch_L"):
        plate = parts[side].hulls[0]
        assert 0 < stem[:, 1].min() - plate[:, 1].max() < 0.1e-3
        assert stem[:, 0].min() < plate[:, 0].min() and plate[:, 0].max() < stem[:, 0].max()


def test_the_published_figures():
    spec = CONNECTORS["dp"]
    x0, y0, x1, y1 = spec.layers[0].region.bounds
    assert (x1 - x0, y1 - y0) == pytest.approx((16.10, 4.76))
    assert spec.mating.latched_min == dp.LATCHED_MIN == 49.0


def test_the_receptacle_and_joints_are_written(dp_folder):
    sock = read_sockets(dp_folder / "sockets.usdc")["dp"]
    assert sock["attrs"]["filaire:latchedExtractionForceMin"] == pytest.approx(49.0)
    stage = Usd.Stage.Open(str(next(dp_folder.glob("filaire_*.usdc"))))
    names = {p.GetName(): p for p in stage.Traverse()}
    assert names["Latch_RJoint"].IsA(UsdPhysics.RevoluteJoint)
    assert names["ButtonJoint"].IsA(UsdPhysics.PrismaticJoint)


@pytest.mark.slow
def test_the_plug_latches_holds_its_strength_and_comes_out_with_the_button(dp_folder):
    from filaire.sim.checks import latch_check

    stage = Usd.Stage.Open(str(next(dp_folder.glob("filaire_*.usdc"))))
    body = read_cable(stage, cable_paths(stage)[0], {"a": "dp_plug"}).ends["a"][0]
    plug = replace(body, hulls=body.mate_hulls)
    plug.moving = body.moving
    r = latch_check(plug, read_sockets(dp_folder / "sockets.usdc")["dp"]["hulls"], pull=dp.LATCHED_MIN)
    assert r["passed"], r
