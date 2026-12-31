"""A cable asked coiled looks coiled: a loop and a half at least, three as soon as it is long enough,
bent no tighter than its bending radius, its loops and its two ends clear of one another. A cable too
short for that is refused this layout, and never draws it."""

import math

import numpy as np
import pytest
from scipy.spatial import ConvexHull

from filaire import centerline as cl
from filaire import generate_scene, generator
from filaire.cable import _end_meshes, coil_of, section
from filaire.catalog import PRESETS
from filaire.generator import coils, end_variants, shortest_coil

COILED = [key for key, p in PRESETS.items() if coils(p["profile"])]
OPTIONS = {key: {end: end_variants(key, end) for end in "ab"} for key in COILED}


def _lengths(key):
    """The shortest coil, 1 m, and what the shops sell: every length a coil is drawn at."""
    shortest = shortest_coil(key)
    return sorted({shortest, *(x for x in (1.0, 3.0, *PRESETS[key]["lengths"]) if x >= shortest)})


def _width(key):
    p = PRESETS[key]
    coiled_cord = "coil" in p and (p["coil"]["diameter"] + p["profile"][1]) * 1e-3
    return coiled_cord or section(p["profile"])["width"]


@pytest.mark.parametrize("key", COILED)
def test_a_coil_has_its_loops_and_its_bending_radius(key):
    tight, bend, loose = coil_of(key, OPTIONS[key])
    for length in _lengths(key):
        if "coil" in PRESETS[key]:
            length += 0.08  # with the two straight leads
        shape = cl.coil_for(length, bend, tight, loose)
        loops = shape.loops(length)
        assert loops >= cl.MIN_LOOPS - 1e-6
        assert loops >= cl.LOOPS - 1e-6 or shape == tight, "three loops, or as tight as it can be"
        xy = cl.coil(length, 0.001, shape)
        assert cl.arc_length(xy)[-1] == pytest.approx(length, rel=1e-3)
        d = np.diff(xy, axis=0)
        heading = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
        assert (heading[-1] - heading[0]) / (2 * math.pi) == pytest.approx(loops + 0.5, abs=0.02)
        assert np.diff(heading).max() / np.linalg.norm(d, axis=1).min() < 1.02 / bend


def _apart(xy, along):
    """The smallest distance between two parts of the line further than `along` from each other on it."""
    step = np.linalg.norm(xy[1] - xy[0])
    index = np.arange(len(xy))
    far = np.abs(np.subtract.outer(index, index)) * step > along
    return np.linalg.norm(xy[:, None] - xy[None], axis=2)[far].min()


@pytest.mark.parametrize("key", COILED)
def test_the_loops_never_touch(key):
    tight, bend, loose = coil_of(key, OPTIONS[key])
    width = _width(key)
    for length in _lengths(key):
        xy = cl.coil(length, max(0.004, length / 600), cl.coil_for(length, bend, tight, loose))
        assert _apart(xy, 3 * width) > width + 0.0015, f"{length} m"


@pytest.mark.parametrize("key", COILED)
def test_every_end_is_clear_of_the_loops(key):
    """At the tightest coil, seen from above, whatever end is selected in the file."""
    width, length = _width(key), shortest_coil(key)
    cable = generate_scene(key, count=1, seed=3, length=length, layout="coil").cables[0]
    centers = np.array([s.center[:2] for s in cable.segments])
    skip = int(3 * width / cable.segments[0].length) + 2  # where the cable enters the end
    for end, order in (("a", 1), ("b", -1)):
        rest = centers[::order][skip:]
        for variant, e in cable.ends[end].items():
            meshes = _end_meshes(e)
            if not meshes:
                continue
            points = np.vstack([m.points for m in meshes]) @ e.rotation.T + e.origin
            outline = points[ConvexHull(points[:, :2]).vertices, :2]
            edge = np.vstack(
                [np.linspace(p, q, 12) for p, q in zip(outline, np.roll(outline, -1, 0), strict=True)]
            )
            gap = np.linalg.norm(edge[:, None] - rest[None], axis=2).min() - width / 2
            assert gap > 0.0005, f"{variant} touches the coil"


def test_a_cable_too_short_to_coil_is_refused():
    assert shortest_coil("battery_lead") == pytest.approx(0.59, abs=0.01)
    with pytest.raises(
        ValueError, match=r"battery_lead: 0.3 m is too short to lie coiled, which takes 0.6 m"
    ):
        generate_scene("battery_lead", count=1, length=0.3, layout="coil")
    with pytest.raises(ValueError, match="0.3 m, its longest in the shops, is too short to lie coiled"):
        generate_scene("battery_lead", count=1, length=None, layout="coil")
    assert generate_scene("battery_lead", count=1, length=0.6, layout="coil").cables[0].layout == "coil"


@pytest.mark.parametrize("key", list(PRESETS))
def test_a_cable_too_short_to_coil_never_draws_it(key, monkeypatch):
    p, shortest = PRESETS[key], shortest_coil(key)
    if "coil" in p["layouts"]:
        assert max(p["lengths"]) >= shortest, "it declares a layout it never has"
    monkeypatch.setattr(generator, "build_cable", lambda **kw: kw)  # the draws, no geometry
    drawn = [generator.make_cable(key, i, 5, generator.Variations(), length=None) for i in range(200)]
    coiled = [d["nominal_length"] for d in drawn if d["layout"] == "coil"]
    assert all(x >= shortest for x in coiled)
    assert bool(coiled) == ("coil" in p["layouts"])


def test_retail_lengths_asked_coiled_are_the_ones_long_enough():
    cables = generate_scene("servo_lead", count=12, length=None, layout="coil").cables
    assert {c.nominal_length for c in cables} == {0.5}
    assert {c.layout for c in cables} == {"coil"}


@pytest.mark.parametrize("key", ["battery_lead", "ethernet", "usb_c", "fiber_lc"])
def test_a_dropped_coil_stays_a_coil(key, tmp_path):
    """The cable is at rest in its coil: dropped, it lands as it lay. At rest straight, a coiled
    Ethernet cable sprang open at up to 20 m/s."""
    mujoco = pytest.importorskip("mujoco")
    from pxr import Usd

    from filaire import write_outputs
    from filaire.sim.mujoco_model import cable_model, coarsen
    from filaire.sim.usd_reader import cable_paths, read_cable

    out = write_outputs(generate_scene(key, count=1, seed=3, length=1.0, layout="coil"), tmp_path)
    stage = Usd.Stage.Open(str(out / f"filaire_{key}.usdc"))
    cable = coarsen(read_cable(stage, cable_paths(stage)[0]), 60)
    model, init = cable_model(cable)
    data = mujoco.MjData(model)
    init(data)
    links = slice(1, 1 + len(cable.segments))
    start = data.xpos[links].copy()
    laid = np.array([s.position[:2] for s in cable.segments])
    assert start[:, :2] == pytest.approx(laid, abs=0.003)  # m: links of two segments, a little longer
    for _ in range(int(1.0 / model.opt.timestep)):
        mujoco.mj_step(model, data)
    moved = data.xpos[links] - start
    moved -= moved.mean(0)
    assert np.linalg.norm(moved, axis=1).max() < 0.01  # m
    assert np.abs(data.cvel[1:, 3:]).max() < 0.05  # m/s
