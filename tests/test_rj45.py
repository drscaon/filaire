"""The articulated RJ45 plug (rj45.py): its sprung latch, its own jack, the inline coupler derived."""

from dataclasses import replace

import pytest
from pxr import Usd, UsdPhysics

from filaire import generate_scene, rj45, write_outputs
from filaire.cable import connector_end
from filaire.connectors import CONNECTORS
from filaire.sim.usd_reader import cable_paths, read_cable, read_sockets


@pytest.fixture(scope="module")
def rj45_folder(tmp_path_factory):
    return write_outputs(generate_scene("ethernet", count=2, seed=5), tmp_path_factory.mktemp("rj45"))


def test_the_plug_has_a_sprung_latch_and_nothing_drawn():
    end = connector_end("rj45_plug", "#2a6fbf")
    assert [(m.name, m.joint, m.axis) for m in end.moving] == [("Latch", "revolute", "X")]
    assert end.moving[0].stiffness == rj45.LATCH_RATE
    assert end.drawn == {}


def test_the_latch_strength_is_the_published_one():
    assert rj45.LATCHED_MIN == CONNECTORS["rj45"].mating.latched_min


def test_the_coupler_keeps_clear_of_the_latch_at_rest():
    """The sections an inline coupler is derived from hold the latch at rest inside the jack."""
    plate, lug = rj45._lever_points(rj45.REST)
    top = max(p[p[:, 2] >= 0, 1].max() for p in (plate, lug))
    bounds = CONNECTORS["rj45"].layers[0].region.bounds
    assert top < bounds[3] * 1e-3


def test_the_jack_and_the_latch_joint_are_written(rj45_folder):
    stage = Usd.Stage.Open(str(next(rj45_folder.glob("filaire_*.usdc"))))
    joint = next(p for p in stage.Traverse() if p.GetName() == "LatchJoint")
    assert joint.IsA(UsdPhysics.RevoluteJoint)
    sock = read_sockets(rj45_folder / "sockets.usdc")["rj45"]
    assert sock["attrs"]["filaire:articulated"] == "rj45"


@pytest.mark.slow
def test_the_plug_latches_holds_its_strength_and_comes_out_pressed(rj45_folder):
    from filaire.sim.checks import latch_check

    stage = Usd.Stage.Open(str(next(rj45_folder.glob("filaire_*.usdc"))))
    body = read_cable(stage, cable_paths(stage)[0], {"a": "rj45_plug"}).ends["a"][0]
    plug = replace(body, hulls=body.mate_hulls)
    plug.moving = body.moving
    r = latch_check(plug, read_sockets(rj45_folder / "sockets.usdc")["rj45"]["hulls"], pull=rj45.LATCHED_MIN)
    assert r["passed"], r


def test_the_jack_keeps_its_published_mating_forces(rj45_folder):
    sock = read_sockets(rj45_folder / "sockets.usdc")["rj45"]
    assert sock["attrs"]["filaire:latchedExtractionForceMin"] == pytest.approx(rj45.LATCHED_MIN)
