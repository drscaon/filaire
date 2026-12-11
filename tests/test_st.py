"""The articulated ST plug and adapter (st.py): the bayonet nut, the ferrule, the studs."""

from dataclasses import replace

import numpy as np
import pytest
from pxr import Usd, UsdPhysics
from shapely.geometry import Point

from filaire import generate_scene, st, write_outputs
from filaire.cable import connector_end
from filaire.sim.usd_reader import cable_paths, read_cable, read_sockets


@pytest.fixture(scope="module")
def st_folder(tmp_path_factory):
    return write_outputs(generate_scene("fiber_st", count=2, seed=5), tmp_path_factory.mktemp("st"))


def test_the_plug_has_a_bayonet_nut_and_a_sprung_ferrule():
    end = connector_end("st_plug", "#e8c62c", articulation={"spring_force": 9.8})
    parts = {m.name: m for m in end.moving}
    assert {n: m.joint for n, m in parts.items()} == {"Nut": "revolute", "Ferrule": "prismatic"}
    assert parts["Nut"].stiffness == 0 and parts["Nut"].attrs["filaire:bayonetTurn"] == st.TURN
    tip = max(h[:, 2].max() for h in parts["Ferrule"].hulls)
    assert parts["Ferrule"].stiffness * (tip - st.OPTICAL_PLANE) == pytest.approx(9.8, rel=1e-6)


def test_the_nut_slots_are_open_where_the_studs_enter():
    """Seen from the front, the nut wall leaves a gap at +Y and -Y for the studs to come in."""
    front = [region for z0, z1, region in st._nut_bands() if z1 >= st.NUT_Z[1] - 1e-9]
    assert front
    for region in front:
        for y in (1, -1):
            assert not region.contains(Point(0.0, y * (st.NUT_R[0] + st.NUT_R[1]) / 2 / st.MM))


def test_the_adapter_is_written_with_its_studs(st_folder):
    stage = Usd.Stage.Open(str(st_folder / "sockets.usdc"))
    assert stage.GetPrimAtPath("/World/Sockets/st").IsValid()
    read = read_sockets(st_folder / "sockets.usdc")["st"]
    assert read["moving"] == []
    assert all(np.isfinite(h).all() for h in read["hulls"])


def test_the_cable_end_has_its_nut(st_folder):
    stage = Usd.Stage.Open(str(next(st_folder.glob("filaire_*.usdc"))))
    body = read_cable(stage, cable_paths(stage)[0]).ends["a"][0]
    assert sorted(m.body.name for m in body.moving) == ["Ferrule", "Nut"]
    nut = next(p for p in stage.Traverse() if p.GetName() == "NutJoint")
    assert nut.IsA(UsdPhysics.RevoluteJoint)


@pytest.mark.slow
def test_the_plug_turns_on_holds_and_comes_off(st_folder):
    from filaire.sim.checks import bayonet_check

    stage = Usd.Stage.Open(str(next(st_folder.glob("filaire_*.usdc"))))
    body = read_cable(stage, cable_paths(stage)[0], {"a": "st_plug"}).ends["a"][0]
    r = bayonet_check(
        replace(body, hulls=body.mate_hulls), read_sockets(st_folder / "sockets.usdc")["st"]["hulls"]
    )
    assert r["passed"], r
