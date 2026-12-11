"""The articulated SATA cable connector (sata.py): its latch spring and the device's connector."""

from dataclasses import replace

import numpy as np
import pytest
from pxr import Usd, UsdPhysics

from filaire import generate_scene, sata, write_outputs
from filaire.cable import connector_end
from filaire.sim.usd_reader import cable_paths, read_cable, read_sockets


@pytest.fixture(scope="module")
def sata_folder(tmp_path_factory):
    return write_outputs(generate_scene("sata_data", count=2, seed=5), tmp_path_factory.mktemp("sata"))


def test_the_latch_is_hinged_at_the_front_with_its_shoulders_up():
    """As on a latching SATA connector: fixed at the front, the tab behind, shoulders pointing up."""
    end = connector_end("sata_plug", "#c0392b")
    (latch,) = end.moving
    assert (latch.name, latch.joint, latch.axis) == ("Latch", "revolute", "X")
    plate, *shoulders = latch.hulls
    assert latch.anchor[2] == pytest.approx(plate[:, 2].max(), abs=1e-4)  # the root is the plate's front
    assert plate[:, 2].min() < 0  # the tab reaches out of the device connector
    assert len(shoulders) == 2 and all(s[:, 1].max() > sata.CEIL for s in shoulders)
    assert end.drawn == {}


def test_pressing_the_tab_lowers_the_shoulders():
    rest = sata._lever_points(sata.REST)
    pressed = sata._lever_points(sata.REST + sata.LATCH_RANGE[0])
    assert all(p[:, 1].max() < r[:, 1].max() for p, r in zip(pressed[1:], rest[1:], strict=True))
    assert max(p[:, 1].max() for p in pressed[1:]) < sata.CEIL


def test_the_device_connector_is_written_with_its_mating_forces(sata_folder):
    sock = read_sockets(sata_folder / "sockets.usdc")["sata"]
    assert sock["attrs"]["filaire:articulated"] == "sata"
    assert sock["attrs"]["filaire:insertionForceMax"] == pytest.approx(45.0)
    assert sock["attrs"]["filaire:extractionForceMin"] == pytest.approx(10.0)
    assert all(np.isfinite(h).all() for h in sock["hulls"])
    stage = Usd.Stage.Open(str(next(sata_folder.glob("filaire_*.usdc"))))
    joint = next(p for p in stage.Traverse() if p.GetName() == "LatchJoint")
    assert joint.IsA(UsdPhysics.RevoluteJoint)


@pytest.mark.slow
def test_the_connector_latches_holds_and_comes_out_with_the_tab_pressed(sata_folder):
    from filaire.sim.checks import latch_check

    stage = Usd.Stage.Open(str(next(sata_folder.glob("filaire_*.usdc"))))
    body = read_cable(stage, cable_paths(stage)[0], {"a": "sata_plug"}).ends["a"][0]
    plug = replace(body, hulls=body.mate_hulls)
    plug.moving = body.moving
    r = latch_check(
        plug, read_sockets(sata_folder / "sockets.usdc")["sata"]["hulls"], pull=sata.LATCH_STRENGTH
    )
    assert r["passed"], r
