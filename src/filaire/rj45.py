"""The RJ45 plug (8P8C, IEC 60603-7) with its moving part articulated: the latch.

An RJ45 plug latches into its jack: a latch tab, joined to the housing near its front and held up
by its own spring, is pressed down by the jack's ceiling on the way in, and its shoulder snaps up
into a recess of the ceiling. Pulled, the plug stays (the shoulder against the recess's front
edge); with the tab pressed, it comes out. There is no spring pushing the plug back: the plug is
held where the shoulder meets that edge. So the plug is two rigid bodies:

- the housing (body): what the cable holds, clear, with the boot behind it;
- the latch (`Latch`): a revolute joint about the housing's X axis at its root, a torsion spring
  (an angular drive, target 0) holding its tail up.

The fixed receptacle is an RJ45 jack in a device face: a bore the housing's size (a jack's cavity
is the plug's 11.68 mm by 6.60 mm, sources.py), with a channel above it for the latch only, the
recess, and a back wall. The jack on a cable (the inline coupler) is still derived from
the plug's sections (connectors.py): it keeps clear of the latch at rest and has no recess.

Frames as everywhere in Filaire (connectors.py): the mate frame's origin on the jack's front face
when the plug is latched, +Z the insertion direction. Lengths in metres.

The housing's width (11.68 mm) and height (6.60 mm) and the latch's strength (89 N) are from
sources (sources.py, connectors.py); the latch's geometry and stiffness and the jack are
approximate (connectors.py, approximate).
"""

from __future__ import annotations

import math

import numpy as np

from . import geometry2d as g2
from . import leadin
from .mesh3d import TriMesh, extrude, merge
from .moving import MovingPart, box, pocketed_box, props, shift

MM = 1e-3
HW, HH = 11.68 / 2 * MM, 6.60 / 2 * MM  # housing: half width, half height
HOUSING = (-3.0 * MM, 14.0 * MM)  # housing from the boot to its front (latched: 3 mm of it outside the jack)
BOOT = (13.0, 10.0, 2.0, -19.0 * MM)  # boot: width, height, corner radius (mm), back to
# approximate
HINGE = (HH, 13.0 * MM)  # the latch's root: y, z
REST = 0.07  # rad: the latch's rest angle, its tail up from the housing's top
LEVER = (4.2 * MM, 0.6 * MM, 15.0 * MM)  # tab: width, thickness, length back from the root
LUG = (4.0 * MM, 7.0 * MM, 4.2 * MM, 1.0 * MM, 1.6 * MM)  # shoulder: from, to, width, height, ramp
UNDERCUT = 0.15 * MM  # the shoulder's back face leans back at its top beyond the rest tilt
LATCH_RATE = 0.03  # N m/rad, the latch's spring
LATCH_RANGE = (-0.10, 0.02)  # rad from rest: pressed down into its pocket, a little up
POCKET = (2.3 * MM, 0.55 * MM, -2.3 * MM)  # under the tab, in the housing's top: half width, depth, from z
GAP = 0.06 * MM  # the bore around the housing
CEIL = 4.9 * MM  # the latch channel's ceiling, above the housing (room for the latch at rest)
WALL = 1.0 * MM
STOP = 14.7 * MM  # the back wall, for the housing's front (0.7 mm past latched)
DEPTH = 17.0 * MM
DEVICE = (20.0 * MM, 10.0 * MM)  # the device face around it: square side, depth
CLEAR, BOOT_COLOR, JACK = "#d8dde3", "#d8dde3", "#1b1c1e"
DENSITY = 1300.0
LATCHED_MIN = 89.0  # N, the latch's strength (connectors.py, Mating.latched_min)


def _rot(phi: float) -> np.ndarray:
    c, s = math.cos(phi), math.sin(phi)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def _lean() -> float:
    return LUG[3] * math.tan(REST) + UNDERCUT


def _lever_points(phi: float) -> tuple[np.ndarray, np.ndarray]:
    """Tab and shoulder points, in the plug's frame, with the latch at angle phi."""
    w, t, length = LEVER
    z0, z1, lw, lh, ramp = LUG
    plate = np.array([[x, y, z] for x in (-w / 2, w / 2) for y in (0, t) for z in (-length, 0)])
    back = _lean()
    lug = np.array(
        [
            [x, y, z]
            for x in (-lw / 2, lw / 2)
            for (y, z) in ((t, -z1), (t + lh, -z1 - back), (t + lh, -z0 - ramp), (t, -z0))
        ]
    )
    R, h = _rot(phi), np.array([0.0, HINGE[0], HINGE[1]])
    return plate @ R.T + h, lug @ R.T + h


def recess_edge() -> float:
    """Where the recess starts (m from the jack's face): the shoulder's back face, latch at rest and
    plug latched, crosses the ceiling's height there."""
    t, lh, z1 = LEVER[1], LUG[3], LUG[1]
    R, h = _rot(REST), np.array([0.0, HINGE[0], HINGE[1]])
    a = R @ np.array([0.0, t, -z1]) + h
    b = R @ np.array([0.0, t + lh, -z1 - _lean()]) + h
    if not a[1] <= CEIL <= b[1]:
        raise ValueError("the shoulder's back face does not reach the ceiling")
    k = (CEIL - a[1]) / (b[1] - a[1])
    return float(a[2] + k * (b[2] - a[2]))


def _mesh_of(points: np.ndarray) -> TriMesh:
    from scipy.spatial import ConvexHull

    h = ConvexHull(points)
    faces = h.simplices.copy()
    c = points[h.vertices].mean(0)
    for f in faces:
        a, b, d = points[f]
        if np.dot(np.cross(b - a, d - a), a - c) < 0:
            f[1], f[2] = f[2], f[1]
    return TriMesh(points, faces)


def plug(cable_color: str) -> dict:
    """The RJ45 plug's two bodies: {"frame": (visuals, hulls, mass, com, inertia), "moving": [latch]}."""
    housing = pocketed_box(-HW, HW, -HH, HH, *HOUSING, *POCKET, HINGE[1])
    housing = [_mesh_of(p) for p in leadin.guide([h.points for h in housing], HOUSING[1], "tip")]
    from shapely import affinity

    bw, bh, br, back = BOOT
    outline = affinity.scale(g2.rrect(bw, bh, br), MM, MM, origin=(0, 0))
    boot = extrude(outline, back, HOUSING[0])
    m_h, c_h, i_h = props(housing, DENSITY)
    m_b, c_b, i_b = props([boot], DENSITY)
    mass = m_h + m_b
    com = (m_h * c_h + m_b * c_b) / mass
    inertia = shift(i_h, m_h, c_h - com) + shift(i_b, m_b, c_b - com)
    hulls = [h.points for h in housing] + [
        np.vstack(
            [
                np.c_[np.asarray(q.exterior.coords)[:-1], np.full(len(q.exterior.coords) - 1, z)]
                for z in (back, HOUSING[0])
            ]
        )
        for q in g2.convex_parts(outline)
    ]
    frame_vis = [(merge(housing), CLEAR, "clear"), (boot, BOOT_COLOR, "plastic")]

    plate, lug = _lever_points(REST)
    plate_m, lug_m = _mesh_of(plate), _mesh_of(lug)
    m, c, i_l = props([plate_m, lug_m], DENSITY)
    latch = MovingPart(
        "Latch",
        "revolute",
        [(merge([plate_m, lug_m]), CLEAR, "clear")],
        [plate, lug],
        m,
        c,
        i_l,
        limits=LATCH_RANGE,
        stiffness=LATCH_RATE,
        damping=1e-5,
        attrs={"filaire:latchRate": LATCH_RATE},
        axis="X",
        anchor=(0.0, HINGE[0], HINGE[1]),
    )
    return {"frame": (frame_vis, hulls, mass, com, inertia), "moving": [latch]}


def adapter(device_color: str = "#2b2d31") -> dict:
    """The fixed RJ45 jack in a device face, origin on its front face, +Z into it:
    {"visuals", "hulls", "mass"}."""
    w0 = recess_edge()
    w1 = w0 + 3.5 * MM
    b, f, c, wl = HW + GAP, HH + GAP, CEIL, WALL
    lw = LEVER[0] / 2 + 0.3 * MM  # the recess: a little wider than the shoulder
    pieces = [
        box(-b - wl, b + wl, -f - wl, -f, 0, DEPTH),  # floor
        box(-b - wl, -b, -f, c + wl, 0, DEPTH),  # side walls
        box(b, b + wl, -f, c + wl, 0, DEPTH),
        box(-b, b, c, c + wl, 0, w0),  # ceiling; the recess between w0 and w1 over the latch
        box(-b, -lw, c, c + wl, w0, w1),
        box(lw, b, c, c + wl, w0, w1),
        box(-lw, lw, c + wl, c + wl + 0.3 * MM, w0, w1),  # the recess closed on top, a pocket
        box(-b, b, c, c + wl, w1, DEPTH),
        box(-b, b, -f, c, STOP, DEPTH),  # the back wall
        # beside the latch channel the bore's ceiling is the housing's top: the cavity is the
        # housing's height, only the channel over the latch is higher
        box(-b, -lw, f, c, 0, STOP),
        box(lw, b, f, c, 0, STOP),
    ]
    side, depth = DEVICE
    cy = (c + wl - f - wl) / 2
    device = box(-side / 2, side / 2, cy - side / 2, cy + side / 2, DEPTH, DEPTH + depth)
    pieces = [_mesh_of(p) for p in leadin.guide([p.points for p in pieces], 0.0, "mouth")]
    hulls = [p.points for p in pieces + [device]]
    body = merge(pieces)
    visuals = [(body, JACK, "plastic"), (device, device_color, "plastic")]
    return {"visuals": visuals, "hulls": hulls, "mass": props([body], DENSITY)[0]}
