"""The articulated SC plug and adapter (sc.py): the grip, the ferrule, the adapter's latch arms."""

from dataclasses import replace

import numpy as np
import pytest
from pxr import Usd, UsdPhysics

from filaire import generate_scene, sc, write_outputs
from filaire.cable import connector_end
from filaire.sim.usd_reader import cable_paths, read_cable, read_sockets


@pytest.fixture(scope="module")
def sc_folder(tmp_path_factory):
    return write_outputs(generate_scene("fiber_sc", count=2, seed=5), tmp_path_factory.mktemp("sc"))


def test_the_plug_has_a_grip_and_a_sprung_ferrule():
    end = connector_end("sc_plug", "#e8c62c", articulation={"spring_force": 9.8})
    parts = {m.name: m for m in end.moving}
    assert {n: m.joint for n, m in parts.items()} == {"Grip": "prismatic", "Ferrule": "prismatic"}
    assert parts["Grip"].stiffness == 0 and parts["Grip"].limits == (-sc.GRIP_TRAVEL, 0.0)
    tip = max(h[:, 2].max() for h in parts["Ferrule"].hulls)
    assert parts["Ferrule"].stiffness * (tip - sc.OPTICAL_PLANE) == pytest.approx(9.8, rel=1e-6)


def test_the_arms_turn_out_in_mirror():
    """Each arm turns about Y at its deep end; outward is a negative turn for the right arm, a positive
    one for the left: their ranges are mirrored."""
    right, left = sc.adapter()["moving"]
    assert (right.axis, left.axis) == ("Y", "Y")
    assert right.anchor[0] == -left.anchor[0] > 0
    assert right.limits == (-left.limits[1], -left.limits[0])


def test_the_adapter_and_its_arms_are_written(sc_folder):
    stage = Usd.Stage.Open(str(sc_folder / "sockets.usdc"))
    sock = stage.GetPrimAtPath("/World/Sockets/sc")
    for side in ("R", "L"):
        j = UsdPhysics.RevoluteJoint(sock.GetChild(f"Latch_{side}Joint"))
        assert [str(t) for t in j.GetBody0Rel().GetTargets()] == [str(sock.GetPath())]  # static
        assert sock.GetChild(f"Latch_{side}").HasAPI(UsdPhysics.RigidBodyAPI)
    read = read_sockets(sc_folder / "sockets.usdc")["sc"]
    assert len(read["moving"]) == 2
    assert all(np.isfinite(h).all() for m in read["moving"] for h in m.body.mate_hulls)


def test_the_cable_end_has_its_grip(sc_folder):
    stage = Usd.Stage.Open(str(next(sc_folder.glob("filaire_*.usdc"))))
    body = read_cable(stage, cable_paths(stage)[0]).ends["a"][0]
    assert sorted(m.body.name for m in body.moving) == ["Ferrule", "Grip"]


@pytest.mark.slow
def test_the_plug_latches_holds_and_comes_out_by_its_grip(sc_folder):
    from filaire.sim.checks import push_pull_check

    stage = Usd.Stage.Open(str(next(sc_folder.glob("filaire_*.usdc"))))
    body = read_cable(stage, cable_paths(stage)[0], {"a": "sc_plug"}).ends["a"][0]
    r = push_pull_check(replace(body, hulls=body.mate_hulls), read_sockets(sc_folder / "sockets.usdc")["sc"])
    assert r["passed"], r


def test_without_physics_the_arms_are_xforms(tmp_path):
    """A typeless parent is skipped by importers (Blender drops it and its children lose the
    receptacle's transform), so each arm is an Xform even with no physics."""
    from filaire.usd_export import export_sockets

    path = tmp_path / "sockets.usdc"
    export_sockets(path, ["sc"], physics=False)
    stage = Usd.Stage.Open(str(path))
    for side in ("R", "L"):
        assert stage.GetPrimAtPath(f"/World/Sockets/sc/Latch_{side}").GetTypeName() == "Xform"
