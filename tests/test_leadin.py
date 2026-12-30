"""The lead-ins: every front edge that guides a plug is bevelled, in what is seen and in what collides,
and a plug a little off its line goes in all the same (leadin.py)."""

from dataclasses import replace

import numpy as np
import pytest
import shapely
from scipy.spatial import ConvexHull

from filaire import articulated, geometry2d, leadin
from filaire.connectors import CONNECTORS, plug_parts, receptacle_parts
from filaire.mesh3d import mass_properties

MM = 1e-3
DERIVED = [k for k, s in CONNECTORS.items() if not s.articulated or s.articulated == "bnc"]
SHAPED = [k for k in ("rj45", "sata", "dp", "lc", "sc", "fc", "st") if k in CONNECTORS]


def _fronts(key):
    """The parts of a connector, plug and fixed receptacle, that have a front face with lead-ins."""
    spec = CONNECTORS[key]
    return [p for p in [*plug_parts(spec), *receptacle_parts(spec, "panel")] if p.leads]


@pytest.mark.parametrize("key", DERIVED)
def test_a_plug_and_its_receptacle_take_in_an_error(key):
    spec = CONNECTORS[key]
    tip, mouth = plug_parts(spec)[0], next(p for p in receptacle_parts(spec, "panel") if p.z0 == 0)
    for part in (tip, mouth):
        faces = geometry2d.polygons(part.region)
        assert len(part.leads) == len(faces)  # each piece of the face has its own
        assert min(lead.size for lead in part.leads) > 0.08 * MM
    sizes = [min(lead.size for lead in part.leads) for part in (tip, mouth)]
    assert sum(sizes) + min(spec.outer_clearance) * MM > 0.3 * MM


@pytest.mark.parametrize("key", DERIVED)
def test_the_bevel_only_takes_matter_away_and_the_colliders_follow_it(key):
    for part in _fronts(key):
        mesh, hulls = part.mesh(), part.convex_hulls()
        seen = mass_properties(mesh, 1.0)["mass"]
        assert seen < part.region.area * (part.z1 - part.z0)
        assert sum(ConvexHull(h).volume for h in hulls) == pytest.approx(seen, rel=5e-3)
        points = np.vstack(hulls)
        assert part.z0 - 1e-9 <= points[:, 2].min() and points[:, 2].max() <= part.z1 + 1e-9
        assert shapely.distance(part.region, shapely.points(points[:, :2])).max() < 1e-8


@pytest.mark.parametrize("key", ["usb_c", "jack35", "idc10", "cee77", "de15"])
def test_the_meshes_are_closed(key):
    for part in _fronts(key):
        mesh = part.mesh()
        corners = np.round(mesh.points / 1e-9).astype(np.int64)
        edges = [(tuple(corners[f[i]]), tuple(corners[f[(i + 1) % 3]])) for f in mesh.faces for i in range(3)]
        edges = [e for e in edges if e[0] != e[1]]
        assert sorted(edges) == sorted((b, a) for a, b in edges)


def _section(hulls, z: float):
    """What the hulls cover in the plane at z."""
    out = []
    for h in hulls:
        if h[:, 2].min() < z < h[:, 2].max():
            corners = h[ConvexHull(h).vertices]
            low, high = corners[corners[:, 2] < z], corners[corners[:, 2] >= z]
            t = (z - low[:, None, 2]) / (high[None, :, 2] - low[:, None, 2])
            cut = low[:, None, :2] + t[..., None] * (high[None, :, :2] - low[:, None, :2])
            out.append(shapely.MultiPoint(cut.reshape(-1, 2)).convex_hull)
    return shapely.union_all(out, grid_size=1e-9)


def _matter(hulls, points, front: float, towards: int) -> np.ndarray:
    """How far behind the front plane the first hull is over each point (m)."""
    first = np.full(len(points), np.inf)
    for h in hulls:
        a, b, c, d = ConvexHull(h).equations.T
        v = a[:, None] * points[:, 0] + b[:, None] * points[:, 1] + d[:, None]
        wall, above, below = np.abs(c) < 1e-9, c > 1e-9, c < -1e-9
        high = (-v[above] / c[above][:, None]).min(axis=0)
        low = (-v[below] / c[below][:, None]).max(axis=0)
        inside = (v[wall] <= 1e-9).all(axis=0) & (low <= high)
        first = np.where(inside, np.minimum(first, front - high if towards > 0 else low - front), first)
    return first


@pytest.mark.parametrize("key", ["usb_c", "usb_a", "usb_micro", "hdmi_a", "idc10", "bal5", "servo3", *SHAPED])
def test_no_collider_fills_the_edge_of_a_mouth(key):
    """0.05 mm from the edge of the cavity, the wall starts that much behind the front plane. A convex
    piece that goes round a corner of the cavity would fill the bevel up to that plane."""
    if key in SHAPED:
        hulls = [np.asarray(h) for h in articulated.socket(CONNECTORS[key].articulated)["hulls"]]
    else:
        hulls = [h for p in receptacle_parts(CONNECTORS[key], "panel") for h in p.convex_hulls()]
    wall = max(geometry2d.polygons(_section(hulls, 1.1 * MM)), key=lambda p: shapely.Polygon(p.exterior).area)
    cavities = [shapely.Polygon(ring) for ring in wall.interiors]
    for cavity in (c for c in cavities if c.area > MM**2):  # not the rounding between two pieces
        inside = cavity.buffer(0.05 * MM, join_style="mitre").exterior
        points = [inside.interpolate(s) for s in np.arange(0, inside.length, 0.1 * MM)]
        points = np.array([(p.x, p.y) for p in points if wall.contains(p)])
        square = np.mean(_matter(hulls, points, 0.0, -1) < 0.05 * MM)
        assert square < 0.05, f"{square:.0%} of the edge is square"


@pytest.mark.parametrize("key", ["usb_a", "usb_micro", "hdmi_a", "idc10", "rj9"])
def test_a_plug_off_its_line_goes_in(key):
    pytest.importorskip("mujoco")
    from filaire.sim.checks import off_line_check

    spec = CONNECTORS[key]

    class Plug:
        mass = 5e-3
        hulls = [h for p in plug_parts(spec) for h in p.convex_hulls()]

    socket = [h for p in receptacle_parts(spec, "panel") for h in p.convex_hulls()]
    assert off_line_check(Plug, socket, spec.depth * MM, 45.0)["passed"]

    # with square edges it stops on the receptacle's face
    Plug.hulls = [h for p in plug_parts(spec) for h in replace(p, leads=()).convex_hulls()]
    square = [h for p in receptacle_parts(spec, "panel") for h in replace(p, leads=()).convex_hulls()]
    assert off_line_check(Plug, square, spec.depth * MM, 45.0)["fraction"] < 0.05


def test_a_ferrule_has_its_edge_bevelled():
    mesh, hull = leadin.peg(1.25 * MM, 0.0, 10 * MM, 24)
    seen, square = mass_properties(mesh, 1.0)["mass"], np.pi * (1.25 * MM) ** 2 * 10 * MM
    assert 0.95 * square < seen < square
    assert ConvexHull(hull).volume == pytest.approx(seen, rel=0.02)
    assert np.hypot(*hull[hull[:, 2] > 9.999 * MM][:, :2].T).max() == pytest.approx(0.75 * MM)
