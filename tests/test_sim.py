import importlib.util
from pathlib import Path

import pytest

mujoco = pytest.importorskip("mujoco")

from pxr import Usd  # noqa: E402

from filaire import generate_scene, write_outputs  # noqa: E402
from filaire.connectors import CONNECTORS, receptacle_parts  # noqa: E402
from filaire.sim.checks import coil_check, drop_check, insertion_suite, run_folder, sag_check  # noqa: E402
from filaire.sim.usd_reader import cable_paths, read_cable  # noqa: E402


@pytest.fixture(scope="module")
def usb(tmp_path_factory):
    scene = generate_scene("usb_c", count=1, length=0.4, seed=2)
    return write_outputs(scene, tmp_path_factory.mktemp("sim"))


def _cable(folder, name):
    stage = Usd.Stage.Open(str(folder / f"filaire_{name}.usdc"))
    return read_cable(stage, cable_paths(stage)[0])


def test_sag_matches_beam_theory(usb):
    r = sag_check(_cable(usb, "usb_c"))
    assert r["passed"], r


def test_drop_comes_to_rest(usb):
    r = drop_check(_cable(usb, "usb_c"), seconds=1.5)
    assert r["finite"] and r["max_ground_penetration_mm"] < 1.0


def test_coil_matches_spring_theory(tmp_path):
    folder = write_outputs(generate_scene("coiled_handset", count=1, length=0.2), tmp_path)
    r = coil_check(_cable(folder, "coiled_handset"))
    assert r["passed"], r


def test_the_coil_rod_agrees_with_the_coil_itself():
    """The rod's three springs against an independent model, the wire wound turn by turn: each joint
    has the bending and twist of the bare wire, and nothing of the coil's formulas."""
    path = Path(__file__).parent.parent / "scripts" / "coil_model.py"
    spec = importlib.util.spec_from_file_location("coil_model", path)
    coil_model = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(coil_model)
    cable = coil_model.cord()
    pulled = coil_model.stretch(cable, 1.5, turns=4, per_turn=12)
    assert pulled["coil"] - 1 == pytest.approx(pulled["rod"] - 1, rel=0.08)
    bent = coil_model.bend(cable, 0.05, turns=4)
    assert bent["coil"] == pytest.approx(bent["rod"], rel=0.03)
    twisted = coil_model.twist(cable, 10, turns=4)
    assert twisted["coil"] == pytest.approx(twisted["rod"], rel=0.03)


def test_the_suite_hangs_a_coiled_cord_by_its_coil(tmp_path):
    # its first joints are those of a straight lead: the suite took it for a straight cable
    folder = write_outputs(generate_scene("coiled_handset", count=1, length=0.2), tmp_path)
    r = run_folder(folder, cables=0, verbose=False)["stiffness"]
    assert r["passed"] and r["extension_mm"] > 10, r


@pytest.mark.parametrize("key", ["usb_c", "usb_a", "jack35"])
def test_insertion_and_keying(key, usb):
    from filaire.cable import connector_end
    from filaire.sim.usd_reader import Body

    spec = CONNECTORS[key]
    end = connector_end(f"{key}_plug", "#000000")
    plug = Body(key, None, None, end.mass, end.com, [1e-7] * 3, None, hulls=end.hulls)
    rec = [h for p in receptacle_parts(spec) for h in p.convex_hulls()]
    r = insertion_suite(plug, rec, spec.depth * 1e-3, spec.keying)
    assert r["passed"], r


def test_run_folder(usb):
    report = run_folder(usb, cables=1, seconds=1.0, verbose=False)
    assert (usb / "sim_test" / "sim_test.json").exists()
    assert report["insertion"]["usb_c"]["panel"]["passed"]
    assert "tip_deflection_mm" in report["stiffness"]


def test_cables_fall_on_an_obstacle_and_each_other(tmp_path):
    import numpy as np
    from scipy.spatial.transform import Rotation

    from filaire.sim.mujoco_model import coarsen, scene_model, transformed

    cables = []
    for k, preset in enumerate(("usb_c", "audio_jack")):
        folder = write_outputs(generate_scene(preset, count=1, layout="straight", length=0.3), tmp_path)
        c = _cable(folder, preset)
        R = Rotation.from_euler("zx", [90, 30 * (k + 1)], degrees=True).as_matrix()
        centre = np.mean([s.position for s in c.segments], axis=0)
        cables.append(coarsen(transformed(c, R, np.array([0, 0, 0.2 + 0.1 * k]) - R @ centre), 20))
    bar = {"type": "cylinder", "pos": [0, 0, 0.03], "size": [0.03, 0.2], "euler": [0, 90, 0]}
    model, init = scene_model(cables, dt=5e-4, obstacles=[bar])
    data = mujoco.MjData(model)
    init(data)

    # how fast the pile settles depends on the platform's floating point (contact order),
    # so simulate until it is at rest rather than for a fixed time
    def speed():
        return np.abs(data.cvel[1:, 3:]).max()

    while data.time < 1.0 or (speed() > 0.01 and data.time < 6.0):
        mujoco.mj_step(model, data)
    assert data.warning[mujoco.mjtWarning.mjWARN_BADQACC].number == 0
    heights = data.xpos[1:, 2]
    assert heights.min() > -0.001 and heights.max() < 0.08  # on the floor or over the bar
    assert speed() < 0.05, f"still moving after {data.time:.1f} s"


def test_coarsen_keeps_a_coiled_cords_leads_rigid_axially(tmp_path):
    from filaire.sim.mujoco_model import coarsen

    folder = write_outputs(generate_scene("coiled_handset", count=1, length=0.3), tmp_path)
    fine = _cable(folder, "coiled_handset")
    assert not fine.joints[0].free_axial and fine.joints[len(fine.joints) // 2].free_axial
    coarse = coarsen(fine, len(fine.segments) // 2)
    g = 2
    mid = len(coarse.joints) // 2
    # in the coil, two joints in series: half the stiffness of one
    assert coarse.joints[mid].stiffness["transX"] == pytest.approx(
        fine.joints[g * mid].stiffness["transX"] / 2
    )
    assert not coarse.joints[0].free_axial


def test_coil_joints_neither_compress_nor_overstretch(tmp_path):
    folder = write_outputs(generate_scene("coiled_handset", count=1, length=0.3), tmp_path)
    c = _cable(folder, "coiled_handset")
    coil = [j for j in c.joints if j.free_axial]
    assert coil and all(j.axial_range is not None and j.axial_range[0] == 0.0 for j in coil)
    # stretched to the limit, the axis is as long as the wire (leads included)
    total = sum(j.axial_range[1] for j in coil) + float(c.attrs["filaire:length"])
    assert total == pytest.approx(float(c.attrs["filaire:coil:wireLength"]), rel=0.1)


@pytest.mark.slow
def test_bnc_locks_with_a_quarter_turn():
    """Pushed in and turned 90°, a BNC plug stays in when pulled; not turned, it comes out. Its sleeve
    (a body of its own, bnc.py) held to it: the lock is the geometry's."""
    from filaire.cable import connector_end
    from filaire.sim.checks import twist_lock_suite
    from filaire.sim.usd_reader import Body

    spec = CONNECTORS["bnc"]
    end = connector_end("bnc_plug", "#000000")
    hulls = list(end.hulls) + [h for m in end.moving for h in m.hulls]
    plug = Body("bnc", None, None, end.mass, end.com, [1e-7] * 3, None, hulls=hulls)
    rec = [h for p in receptacle_parts(spec) for h in p.convex_hulls()]
    r = twist_lock_suite(plug, rec, spec.depth * 1e-3, spec.twist)
    assert r["passed"], r
    assert r["turned"]["remaining"] > 0.9 and r["not_turned"]["remaining"] < 0.5


@pytest.mark.parametrize("key", ["usb_c", "usb_a"])
@pytest.mark.parametrize("end", [0, 1])
def test_insertion_at_both_ends_of_the_published_tolerance(key, end):
    """The tightest and the loosest receptacle the drawn opening can give still mate and key (FIL-10)."""
    from filaire.cable import connector_end
    from filaire.connectors import opening_band, with_opening
    from filaire.sim.usd_reader import Body

    spec = CONNECTORS[key]
    (w, h) = (band[end] for band in opening_band(spec))
    plug_end = connector_end(f"{key}_plug", "#000000")
    plug = Body(key, None, None, plug_end.mass, plug_end.com, [1e-7] * 3, None, hulls=plug_end.hulls)
    rec = [hull for p in receptacle_parts(with_opening(spec, (w, h))) for hull in p.convex_hulls()]
    r = insertion_suite(plug, rec, spec.depth * 1e-3, spec.keying)
    assert r["passed"], r
