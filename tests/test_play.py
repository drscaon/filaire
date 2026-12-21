"""The play check (sim/checks.py): a latched plug left free in its receptacle, with its cable's
weight at its back, tilts no more than its cavity's clearance allows."""

from dataclasses import replace

import pytest
from pxr import Usd

from filaire import generate_scene, write_outputs
from filaire.sim.usd_reader import cable_paths, end_options, read_cable, read_sockets

CASES = {"rj45": "ethernet", "lc": "fiber_lc", "sata": "sata_data", "dp": "displayport"}


def _plug(folder, key):
    stage = Usd.Stage.Open(str(next(folder.glob("filaire_*.usdc"))))
    path = cable_paths(stage)[0]
    side = "a" if f"{key}_plug" in end_options(stage, path, "a") else "b"
    cable = read_cable(stage, path, {side: f"{key}_plug"})
    body = cable.ends[side][0]
    plug = replace(body, hulls=body.mate_hulls)
    plug.moving = body.moving
    return cable, plug


@pytest.mark.slow
@pytest.mark.parametrize("key", sorted(CASES))
def test_a_latched_plug_tilts_no_more_than_its_clearance_allows(key, tmp_path):
    from filaire.sim.checks import CLEARANCE, _hanging_load, play_check

    folder = write_outputs(generate_scene(CASES[key], count=2, seed=0), tmp_path)
    cable, plug = _plug(folder, key)
    hulls = read_sockets(folder / "sockets.usdc")[key]["hulls"]
    r = play_check(plug, hulls, CLEARANCE[key], _hanging_load(cable, plug))
    assert r["passed"], r
    assert r["load_n"] > 0


@pytest.mark.slow
def test_the_check_fails_a_receptacle_with_room_above_the_housing(tmp_path):
    """The RJ45 jack as it was before 1.0: its ceiling 1.6 mm above the housing over its whole width.
    The plug tilted about 4°; the check must fail it."""
    from filaire import rj45
    from filaire.sim.checks import CLEARANCE, _hanging_load, play_check

    folder = write_outputs(generate_scene("ethernet", count=2, seed=0), tmp_path)
    cable, plug = _plug(folder, "rj45")
    hulls = read_sockets(folder / "sockets.usdc")["rj45"]["hulls"]
    top = rj45.HH + rj45.GAP
    # take away the pieces that close the bore beside the latch channel
    loose = [h for h in hulls if not (h[:, 1].min() >= top - 1e-6 and h[:, 1].max() <= rj45.CEIL + 1e-6)]
    assert len(loose) == len(hulls) - 2
    r = play_check(plug, loose, CLEARANCE["rj45"], _hanging_load(cable, plug))
    assert not r["passed"], r
