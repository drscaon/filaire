"""The articulated FC plug (fc.py): its moving parts, their joints in OpenUSD, its threads' fit."""

from dataclasses import replace

import numpy as np
import pytest
from pxr import Usd, UsdPhysics

from filaire import fc, generate_scene, threads, write_outputs
from filaire.cable import connector_end
from filaire.sim.usd_reader import cable_paths, read_cable, read_sockets


@pytest.fixture(scope="module")
def fc_folder(tmp_path_factory):
    return write_outputs(generate_scene("fiber_fc", count=2, seed=3), tmp_path_factory.mktemp("fc"))


def test_thread_fit_is_6g_on_6h():
    """M8 x 0.75: a 6g barrel sits 11.6 to 60.9 um under the profile per side, a 6H nut 0 to 65.1
    (ISO 965-1 formulas), never under the simulation's floor of 15 um."""
    lo, hi = threads.clearance_range("external", fc.PITCH, fc.MAJOR)
    assert lo == pytest.approx(threads.SIM_FLOOR) and hi * 1e6 == pytest.approx(60.9, abs=0.1)
    lo, hi = threads.clearance_range("internal", fc.PITCH, fc.MAJOR)
    assert lo == pytest.approx(threads.SIM_FLOOR) and hi * 1e6 == pytest.approx(65.1, abs=0.1)


def test_the_plug_has_a_nut_and_a_sprung_ferrule():
    end = connector_end("fc_plug", "#e8c62c", articulation={"spring_force": 10.0, "nut_clearance": 3e-5})
    kinds = {m.name: m.joint for m in end.moving}
    assert kinds == {"Nut": "revolute", "Ferrule": "prismatic"}
    ferrule = next(m for m in end.moving if m.name == "Ferrule")
    # free, its tip stands out so that pushed back to the optical plane it gives the drawn force
    tip = max(h[:, 2].max() for h in ferrule.hulls)
    assert ferrule.stiffness * (tip - fc.OPTICAL_PLANE) == pytest.approx(10.0, rel=1e-6)
    assert ferrule.limits[0] < -(tip - fc.OPTICAL_PLANE)  # the travel covers the compression
    assert fc.KEY_WIDTH <= 2.14e-3
    assert all(m.mass > 0 for m in end.moving) and end.mass > 0


def test_joints_are_written_in_openusd(fc_folder):
    stage = Usd.Stage.Open(str(next(fc_folder.glob("filaire_*.usdc"))))
    cable = stage.GetPrimAtPath(cable_paths(stage)[0])
    end = cable.GetChild("End_A")
    nut = UsdPhysics.RevoluteJoint(end.GetChild("NutJoint"))
    ferrule = UsdPhysics.PrismaticJoint(end.GetChild("FerruleJoint"))
    assert nut and ferrule
    for j, part in ((nut, "Nut"), (ferrule, "Ferrule")):
        assert j.GetAxisAttr().Get() == "Z"
        assert [str(t) for t in j.GetBody0Rel().GetTargets()] == [str(end.GetChild("Body").GetPath())]
        assert [str(t) for t in j.GetBody1Rel().GetTargets()] == [str(end.GetChild(part).GetPath())]
        assert end.GetChild(part).HasAPI(UsdPhysics.RigidBodyAPI)
    drive = UsdPhysics.DriveAPI(ferrule.GetPrim(), "linear")
    assert drive.GetStiffnessAttr().Get() == pytest.approx(fc.SPRING_RATE)
    assert ferrule.GetLowerLimitAttr().Get() == pytest.approx(-fc.FERRULE_TRAVEL)
    force = ferrule.GetPrim().GetAttribute("filaire:springForceMated").Get()
    assert fc.SPRING_FORCE[0] <= force <= fc.SPRING_FORCE[1]
    lo, hi = threads.clearance_range("internal", fc.PITCH, fc.MAJOR)
    assert lo <= nut.GetPrim().GetAttribute("filaire:threadClearance").Get() <= hi * (1 + 1e-6)


def test_the_adapter_has_its_drawn_thread(fc_folder):
    sock = read_sockets(fc_folder / "sockets.usdc")["fc"]
    lo, hi = threads.clearance_range("external", fc.PITCH, fc.MAJOR)
    assert lo <= sock["attrs"]["filaire:threadClearance"] <= hi * (1 + 1e-6)
    assert len(sock["hulls"]) > 100  # the thread's convex pieces


def test_the_reader_gives_the_moving_parts(fc_folder):
    stage = Usd.Stage.Open(str(next(fc_folder.glob("filaire_*.usdc"))))
    body = read_cable(stage, cable_paths(stage)[0]).ends["a"][0]
    assert sorted(m.kind for m in body.moving) == ["prismatic", "revolute"]
    for m in body.moving:
        assert m.body.mate_hulls and all(np.isfinite(h).all() for h in m.body.mate_hulls)


@pytest.mark.slow
def test_the_plug_screws_on_and_off(fc_folder):
    from filaire.sim.checks import screw_check

    stage = Usd.Stage.Open(str(next(fc_folder.glob("filaire_*.usdc"))))
    body = read_cable(stage, cable_paths(stage)[0], {"a": "fc_plug"}).ends["a"][0]
    adapter = read_sockets(fc_folder / "sockets.usdc")["fc"]["hulls"]
    r = screw_check(replace(body, hulls=body.mate_hulls), adapter)
    assert r["passed"], r
