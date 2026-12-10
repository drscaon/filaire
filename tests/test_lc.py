"""The articulated LC plug (lc.py): its latch and ferrule, their joints in OpenUSD, the latching."""

from dataclasses import replace

import numpy as np
import pytest
from pxr import Usd, UsdPhysics

from filaire import generate_scene, lc, write_outputs
from filaire.cable import connector_end
from filaire.sim.usd_reader import cable_paths, read_cable, read_sockets


@pytest.fixture(scope="module")
def lc_folder(tmp_path_factory):
    return write_outputs(generate_scene("fiber_lc", count=2, seed=4), tmp_path_factory.mktemp("lc"))


def test_the_plug_has_a_latch_and_a_sprung_ferrule():
    end = connector_end("lc_plug", "#e8c62c", articulation={"spring_force": 5.5})
    parts = {m.name: m for m in end.moving}
    assert {n: m.joint for n, m in parts.items()} == {"Latch": "revolute", "Ferrule": "prismatic"}
    assert parts["Latch"].axis == "X" and parts["Latch"].anchor == (0.0, lc.HINGE[0], lc.HINGE[1])
    tip = max(h[:, 2].max() for h in parts["Ferrule"].hulls)
    assert parts["Ferrule"].stiffness * (tip - lc.OPTICAL_PLANE) == pytest.approx(5.5, rel=1e-6)


def test_the_window_holds_the_lug_where_the_plug_is_latched():
    """At rest, the lug's back face crosses the ceiling's height at the window's edge."""
    _plate, lug = lc._lever_points(lc.REST)
    back = lug[lug[:, 2] <= lug[:, 2].min() + lc._lean() + 1e-9]  # the back face's points
    assert back[:, 1].min() < lc.CEIL < back[:, 1].max()
    assert 0 < lc.window_edge() < lc.HINGE[1]


def test_joints_are_written_in_openusd(lc_folder):
    stage = Usd.Stage.Open(str(next(lc_folder.glob("filaire_*.usdc"))))
    end = stage.GetPrimAtPath(cable_paths(stage)[0]).GetChild("End_A")
    latch = UsdPhysics.RevoluteJoint(end.GetChild("LatchJoint"))
    assert latch.GetAxisAttr().Get() == "X"
    assert latch.GetLowerLimitAttr().Get() == pytest.approx(np.degrees(lc.LATCH_RANGE[0]), rel=1e-5)
    assert np.allclose(latch.GetLocalPos0Attr().Get(), (0.0, lc.HINGE[0], lc.HINGE[1]))
    drive = UsdPhysics.DriveAPI(latch.GetPrim(), "angular")
    assert drive.GetStiffnessAttr().Get() == pytest.approx(lc.LATCH_RATE * np.pi / 180, rel=1e-5)
    force = (
        UsdPhysics.PrismaticJoint(end.GetChild("FerruleJoint"))
        .GetPrim()
        .GetAttribute("filaire:springForceMated")
    )
    assert lc.SPRING_FORCE[0] <= force.Get() <= lc.SPRING_FORCE[1]


def test_the_reader_gives_the_latch_back(lc_folder):
    stage = Usd.Stage.Open(str(next(lc_folder.glob("filaire_*.usdc"))))
    body = read_cable(stage, cable_paths(stage)[0]).ends["a"][0]
    latch = next(m for m in body.moving if m.kind == "revolute")
    assert latch.axis == (1.0, 0.0, 0.0)
    assert latch.limits == pytest.approx(lc.LATCH_RANGE, rel=1e-5)  # back in radians
    assert read_sockets(lc_folder / "sockets.usdc")["lc"]["attrs"]["filaire:articulated"] == "lc"


@pytest.mark.slow
def test_the_plug_latches_holds_and_releases(lc_folder):
    from filaire.sim.checks import latch_check

    stage = Usd.Stage.Open(str(next(lc_folder.glob("filaire_*.usdc"))))
    body = read_cable(stage, cable_paths(stage)[0], {"a": "lc_plug"}).ends["a"][0]
    adapter = read_sockets(lc_folder / "sockets.usdc")["lc"]["hulls"]
    r = latch_check(replace(body, hulls=body.mate_hulls), adapter)
    assert r["passed"], r
