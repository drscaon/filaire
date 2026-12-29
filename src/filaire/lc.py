"""The LC connector (IEC 61754-20) with its moving parts articulated.

An LC plug latches into its adapter: a latch lever, hinged at the front of the housing and held up
by its own spring, is pressed down by the adapter's ceiling on the way in, and its lug snaps up into
a window of the ceiling. The ferrule, on a spring inside the housing, meets the ferrule on the other
side and pushes the plug back until the lug's back face rests on the window's front edge: that is
the latched position, where the spring gives its rated force. Pulled, the plug stays; with the latch
pressed, it comes out. So the plug is three rigid bodies:

- the housing (body): what the cable holds, square, with the boot behind it;
- the latch (`Latch`): a revolute joint about the housing's X axis through its hinge, a torsion
  spring (an angular drive, target 0) holding it up;
- the ferrule (`Ferrule`): a prismatic joint along +Z, its spring a linear drive.

The fixed receptacle is an LC adapter in a device face: a square bore 0.05 mm around the housing,
with a channel above it for the latch only, the window, a stop for the housing's front, the sleeve
around the ferrule and the other side's ferrule at the optical plane.

Frames as everywhere in Filaire (connectors.py): the mate frame's origin on the adapter's front
face when the plug is latched, +Z the insertion direction. Lengths in metres.

The ferrule's diameter (1.25 mm) and its force when mated (5.0 to 6.0 N) are the standard's
(sources.py); the housing, the latch's geometry and stiffness, and the adapter are approximate:
the interface standard's figure that gives them was not available (connectors.py, approximate).
"""

from __future__ import annotations

import math

import numpy as np

from . import leadin
from .mesh3d import TriMesh, merge
from .moving import MovingPart, box, cone, cylinder_hull, pocketed_box, props, ring, shift

MM = 1e-3
SPRING_FORCE = (5.0, 6.0)  # N, ferrule compression force when mated (IEC 61754-20)
FERRULE_RADIUS = 1.249 / 2 * MM  # the middle of grade 1, 1.2485 to 1.2495
# approximate
SPRING_RATE = 5.0 / MM  # N/m
# the latch springs up 0.29 mm past the latched place, where the ferrule is already pushed back by up to
# 1.2 mm: with 1.5 mm of travel a plug with the strongest spring had 0.01 mm left to latch in
FERRULE_TRAVEL = 2.0 * MM
FERRULE_LENGTH = 7.0 * MM
HW = 2.25 * MM  # housing: half width and half height
HOUSING = (-10.0 * MM, 6.5 * MM)  # housing from its back to its front (in the adapter when latched)
BOOT = (2.1 * MM, 1.3 * MM, 30.0 * MM)  # boot radius at the housing, at the cable, back to z = -30 mm
HINGE = (HW, 5.5 * MM)  # the latch's hinge: y, z
REST = 0.09  # rad: the latch's rest angle, its tail up from the housing's top
LEVER = (3.0 * MM, 0.5 * MM, 8.0 * MM)  # plate: width, thickness, length back from the hinge
LUG = (
    1.0 * MM,
    3.0 * MM,
    2.4 * MM,
    0.75 * MM,
    1.4 * MM,
)  # from, to (back from the hinge), width, height, ramp
UNDERCUT = 0.15 * MM  # the lug's back face leans back at its top beyond the rest tilt: a pull lifts it
LATCH_RATE = 0.02  # N m/rad, the latch's torsion spring
LATCH_RANGE = (-0.235, 0.02)  # rad from rest: pressed down into its pocket, a little up
POCKET = (1.7 * MM, 1.25 * MM, -2.8 * MM)  # under the plate, in the housing's top: half width, depth, from z
BORE = 2.30 * MM  # adapter: half width of the bore (0.05 mm around the housing)
CEIL = 3.30 * MM  # the latch channel's ceiling, above the housing (room for the latch)
WALL = 1.0 * MM
STOP = 7.2 * MM  # the stop for the housing's front (0.7 mm past latched)
OPTICAL_PLANE = 9.0 * MM
DEPTH = 13.0 * MM  # the adapter's depth
DEVICE = (14.0 * MM, 12.0 * MM)  # the device face around it: square side, depth
HOUSING_COLOR, ADAPTER_COLOR, ZIRCONIA = "#2a6ebb", "#2a6ebb", "#f2f0ea"
DENSITY = {"housing": 1300.0, "ferrule": 6000.0, "adapter": 1300.0}


def _rot(phi: float) -> np.ndarray:
    """The latch's tilt about X: its tail (-Z) rises with phi."""
    c, s = math.cos(phi), math.sin(phi)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def _lever_points(phi: float) -> tuple[np.ndarray, np.ndarray]:
    """Plate and lug points, in the plug's frame, with the latch at angle phi."""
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
    )  # back face leaning back at its top (undercut), front a ramp down to the plate
    R, h = _rot(phi), np.array([0.0, HINGE[0], HINGE[1]])
    return plate @ R.T + h, lug @ R.T + h


def _lean() -> float:
    """How far back the lug's back face reaches at its top (m, lever coordinates): enough to cancel
    the rest tilt and lean back by UNDERCUT, so that a pull on the plug lifts the lug into the window."""
    return LUG[3] * math.tan(REST) + UNDERCUT


def window_edge() -> float:
    """Where the window starts (m from the adapter's face): the lug's back face, latch at rest and
    plug latched, crosses the ceiling's height there."""
    t, lh, z1 = LEVER[1], LUG[3], LUG[1]
    R, h = _rot(REST), np.array([0.0, HINGE[0], HINGE[1]])
    a = R @ np.array([0.0, t, -z1]) + h
    b = R @ np.array([0.0, t + lh, -z1 - _lean()]) + h
    if not a[1] <= CEIL <= b[1]:
        raise ValueError("the lug's back face does not reach the ceiling")
    k = (CEIL - a[1]) / (b[1] - a[1])
    return float(a[2] + k * (b[2] - a[2]))


def ferrule_protrusion(force: float) -> float:
    """The free ferrule's tip (m past the mating plane) for the spring to give `force` (N), latched."""
    return OPTICAL_PLANE + force / SPRING_RATE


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


def plug(cable_color: str, spring_force: float) -> dict:
    """The LC plug's three bodies: {"frame": (visuals, hulls, mass, com, inertia), "moving": [...]}."""
    housing = pocketed_box(-HW, HW, -HW, HW, *HOUSING, *POCKET, HINGE[1])
    housing = [_mesh_of(p) for p in leadin.guide([h.points for h in housing], HOUSING[1], "tip")]
    boot = cone(BOOT[0], BOOT[1], HOUSING[0], -BOOT[2])
    boot = TriMesh(boot.points, boot.faces[:, [0, 2, 1]])  # built with z1 < z0
    m_h, c_h, i_h = props(housing, DENSITY["housing"])
    m_b, c_b, i_b = props([boot], DENSITY["housing"])
    mass = m_h + m_b
    com = (m_h * c_h + m_b * c_b) / mass
    inertia = shift(i_h, m_h, c_h - com) + shift(i_b, m_b, c_b - com)
    hulls = [
        *(h.points for h in housing),
        cylinder_hull(BOOT[0], -12 * MM - 8 * MM, HOUSING[0]),
        cylinder_hull(BOOT[1] + 0.3 * MM, -BOOT[2], -20 * MM),
    ]
    frame_vis = [(merge(housing), HOUSING_COLOR, "plastic"), (boot, cable_color, "plastic")]

    plate, lug = _lever_points(REST)
    plate_m, lug_m = _mesh_of(plate), _mesh_of(lug)
    m, c, i_l = props([plate_m, lug_m], DENSITY["housing"])
    latch = MovingPart(
        "Latch",
        "revolute",
        [(merge([plate_m, lug_m]), HOUSING_COLOR, "plastic")],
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

    tip = ferrule_protrusion(spring_force)
    fer, fer_hull = leadin.peg(FERRULE_RADIUS, tip - FERRULE_LENGTH, tip, 16)
    m, c, i_f = props([fer], DENSITY["ferrule"])
    ferrule = MovingPart(
        "Ferrule",
        "prismatic",
        [(fer, ZIRCONIA, "plastic")],
        [fer_hull],
        m,
        c,
        i_f,
        limits=(-FERRULE_TRAVEL, 0.0),
        stiffness=SPRING_RATE,
        damping=0.1,
        attrs={"filaire:springForceMated": float(spring_force), "filaire:springRate": SPRING_RATE},
    )
    return {"frame": (frame_vis, hulls, mass, com, inertia), "moving": [latch, ferrule]}


def adapter(device_color: str = "#2b2d31") -> dict:
    """The fixed LC adapter in a device face, origin on its front face, +Z into it:
    {"visuals", "hulls", "mass"}."""
    w0 = window_edge()
    w1 = w0 + 3.0 * MM
    b, c, wl = BORE, CEIL, WALL
    hole = 0.8 * MM  # the stop's opening around the ferrule
    pieces = [
        box(-b - wl, b + wl, -b - wl, -b, 0, DEPTH),  # floor
        box(-b - wl, -b, -b, c + wl, 0, DEPTH),  # side walls
        box(b, b + wl, -b, c + wl, 0, DEPTH),
        box(-b, b, c, c + wl, 0, w0),  # ceiling, the window between w0 and w1
        box(-b, b, c, c + wl, w1, DEPTH),
        box(-b, b, hole, c, STOP, DEPTH),  # the stop, around the ferrule's way
        box(-b, b, -b, -hole, STOP, DEPTH),
        box(-b, -hole, -hole, hole, STOP, OPTICAL_PLANE - 0.6 * MM),
        box(hole, b, -hole, hole, STOP, OPTICAL_PLANE - 0.6 * MM),
        # beside the latch channel the bore's ceiling is the housing's top: only the channel over
        # the latch (its plate's width, 0.3 mm each side) is higher
        box(-b, -(LEVER[0] / 2 + 0.3 * MM), b, c, 0, STOP),
        box(LEVER[0] / 2 + 0.3 * MM, b, b, c, 0, STOP),
    ]
    pieces = leadin.guide([p.points for p in pieces], 0.0, "mouth")
    pieces = [_mesh_of(p) for p in leadin.guide(pieces, STOP, "mouth")]
    # the sleeve's end: a ring around the ferrule just before the optical plane
    sleeve = [box(-hole, hole, FERRULE_RADIUS + 0.01 * MM, hole, OPTICAL_PLANE - 0.6 * MM, OPTICAL_PLANE)]
    sleeve += [box(-hole, hole, -hole, -FERRULE_RADIUS - 0.01 * MM, OPTICAL_PLANE - 0.6 * MM, OPTICAL_PLANE)]
    sleeve += [
        box(
            -hole,
            -FERRULE_RADIUS - 0.01 * MM,
            -FERRULE_RADIUS,
            FERRULE_RADIUS,
            OPTICAL_PLANE - 0.6 * MM,
            OPTICAL_PLANE,
        )
    ]
    sleeve += [
        box(
            FERRULE_RADIUS + 0.01 * MM,
            hole,
            -FERRULE_RADIUS,
            FERRULE_RADIUS,
            OPTICAL_PLANE - 0.6 * MM,
            OPTICAL_PLANE,
        )
    ]
    sleeve = leadin.guide([p.points for p in sleeve], OPTICAL_PLANE - 0.6 * MM, "mouth")
    sleeve = [_mesh_of(p) for p in sleeve]
    back = box(-b, b, -b, c, OPTICAL_PLANE + 3.0 * MM, DEPTH)
    side, depth = DEVICE
    cy = (c + wl - b - wl) / 2
    device = box(-side / 2, side / 2, cy - side / 2, cy + side / 2, DEPTH, DEPTH + depth)
    other = ring(0.0, FERRULE_RADIUS, OPTICAL_PLANE, OPTICAL_PLANE + 3.0 * MM)
    hulls = [p.points for p in pieces + sleeve + [back, device]] + [
        cylinder_hull(FERRULE_RADIUS, OPTICAL_PLANE, OPTICAL_PLANE + 3.0 * MM, 16)
    ]
    body = merge(pieces + sleeve + [back])
    visuals = [
        (body, ADAPTER_COLOR, "plastic"),
        (device, device_color, "plastic"),
        (other, ZIRCONIA, "plastic"),
    ]
    return {"visuals": visuals, "hulls": hulls, "mass": props([body], DENSITY["adapter"])[0]}
