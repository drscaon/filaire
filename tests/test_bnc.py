"""The articulated BNC plug (bnc.py): its coupling sleeve on a joint, its jacks derived as before."""

from dataclasses import replace

import pytest
from pxr import Usd, UsdPhysics

from filaire import bnc, generate_scene, write_outputs
from filaire.cable import connector_end
from filaire.connectors import CONNECTORS
from filaire.sim.usd_reader import cable_paths, read_cable, read_sockets


@pytest.fixture(scope="module")
def bnc_folder(tmp_path_factory):
    return write_outputs(generate_scene("bnc_coax", count=2, seed=5), tmp_path_factory.mktemp("bnc"))


def test_the_plug_has_a_sleeve_and_nothing_drawn():
    end = connector_end("bnc_plug", "#1c1c1c")
    assert [(m.name, m.joint) for m in end.moving] == [("Sleeve", "revolute")]
    sleeve = end.moving[0]
    assert sleeve.stiffness == 0 and sleeve.attrs["filaire:bayonetTurn"] == CONNECTORS["bnc"].twist
    assert end.drawn == {}


def test_the_body_and_sleeve_split_at_the_cut():
    """The body keeps what is inside the cut (contacts, pin); the sleeve what is outside."""
    r = bnc.CUT / 2 * 1e-3
    body = connector_end("bnc_plug", "#1c1c1c")
    front = [h for h in body.hulls if h[:, 2].max() > 0]
    assert all((h[:, 0] ** 2 + h[:, 1] ** 2).max() ** 0.5 <= r + 1e-9 for h in front)
    for h in body.moving[0].hulls:
        assert (h[:, 0] ** 2 + h[:, 1] ** 2).min() ** 0.5 >= r - 1e-3  # a hull's corner may cut a chord


def test_the_cable_end_has_its_sleeve_joint(bnc_folder):
    stage = Usd.Stage.Open(str(next(bnc_folder.glob("filaire_*.usdc"))))
    body = read_cable(stage, cable_paths(stage)[0]).ends["a"][0]
    assert [m.body.name for m in body.moving] == ["Sleeve"]
    joint = next(p for p in stage.Traverse() if p.GetName() == "SleeveJoint")
    assert joint.IsA(UsdPhysics.RevoluteJoint)


def test_the_jack_is_still_derived(bnc_folder):
    sock = read_sockets(bnc_folder / "sockets.usdc")["bnc"]
    assert sock["attrs"].get("filaire:articulated") is None
    assert sock["attrs"]["filaire:lockTwist"] == pytest.approx(90.0)


@pytest.mark.slow
def test_the_sleeve_turns_on_holds_and_comes_off(bnc_folder):
    from filaire.sim.checks import bayonet_check

    stage = Usd.Stage.Open(str(next(bnc_folder.glob("filaire_*.usdc"))))
    body = read_cable(stage, cable_paths(stage)[0], {"a": "bnc_plug"}).ends["a"][0]
    hulls = read_sockets(bnc_folder / "sockets.usdc")["bnc"]["hulls"]
    r = bayonet_check(replace(body, hulls=body.mate_hulls), hulls)
    assert r["passed"], r
