"""The SATA signal connector (7 positions) with its latch articulated.

A latching SATA cable connector carries a metal latch spring on its top: a plate fixed to the
housing at its front, its tail rising behind into a release tab, and two shoulders on top pointing
up. Pushed onto the device's L-shaped tongue, the connector slides under the device's top cover,
which presses the shoulders down; at the end they spring up into two depressions in the cover's
underside, and a pull on the cable draws their back faces against the depressions' front edges.
Pressing the tab down lowers the shoulders out of the depressions and the cable comes out. (A
latching connector of this kind: US 7083459 B1, "Latching connector assembly".) So the cable end is
two rigid bodies:

- the housing (body): what the cable holds, with the cavity for the device's tongue (the L-shaped
  key at one end) and the overmold behind;
- the latch (`Latch`): a revolute joint about the housing's X axis at its front, a spring (an
  angular drive, target 0) holding its tail up and its shoulders up.

The fixed receptacle is the device's (or host's) SATA signal connector: the L-shaped tongue, the
walls and floor around the cable connector, the top cover with the two depressions, the back wall.

Frames as everywhere in Filaire (connectors.py): the mate frame's origin on the device connector's
front face when the cable connector is latched, +Z the insertion direction. Lengths in metres.

The contact pitch (1.27 mm) and the mating forces (45 N at most to insert, 10 N at least to pull
out without the latch) are from datasheets (sources.py, connectors.py); the housing, the tongue,
the latch and its spring, and the latch's strength are approximate (connectors.py, approximate).
"""

from __future__ import annotations

import math

import numpy as np

from . import leadin
from .mesh3d import TriMesh, merge
from .moving import MovingPart, box, props, shift

MM = 1e-3
PITCH = 1.27 * MM  # the contacts (7 in a row)
# approximate
HW, HH = 5.0 * MM, 2.1 * MM  # the housing: half width, half height
FRONT = 7.0 * MM  # the housing's front, latched (how far it is in the device connector)
BACK = -6.0 * MM  # the housing's back, where the overmold starts
OVERMOLD = (11.0 * MM, 5.0 * MM, -20.0 * MM)  # width, height, back to
BLADE = (3.9 * MM, -1.0 * MM, 0.0)  # the tongue's blade: half width, from y, to y
FOOT = (3.9 * MM, 4.6 * MM, 1.4 * MM)  # the L-shaped key at +X: from x, to x, up to y
TONGUE_Z = 0.8 * MM  # the tongue's tip, from the device connector's face
C = 0.1 * MM  # clearance of the housing's cavity around the tongue
# how much deeper than the tongue the cavity is: the connector goes that far past its latched place.
# Pressed down, the shoulders clear the cover's edge after 0.19 mm: with 0.2 mm they had 0.01 mm to
# spring up in, which MuJoCo's soft contacts gave them and PhysX's did not every time.
CAVITY = 0.4 * MM
HINGE = (HH, 6.0 * MM)  # the latch's root on the housing's top: y, z
REST = 0.12  # rad: the latch's rest angle, its tail up from the housing's top
LEVER = (6.0 * MM, 0.3 * MM, 9.0 * MM)  # plate: width, thickness, length back from the root
SHOULDERS = (2.2 * MM, 1.2 * MM)  # the two shoulders: at x = ±first, each this wide
LUG = (1.0 * MM, 2.5 * MM, 0.8 * MM, 1.0 * MM)  # shoulder: from, to (back from the root), height, ramp
UNDERCUT = 0.1 * MM  # the shoulders' back faces lean back at their top beyond the rest tilt
LATCH_RATE = 0.01  # N m/rad, the latch spring
LATCH_RANGE = (-0.195, 0.02)  # rad from rest: pressed down into its pocket, a little up
POCKET = (3.2 * MM, 0.8 * MM, -3.3 * MM)  # under the plate, in the housing's top: half width, depth, from z
GAP = 0.06 * MM  # the device connector's walls around the housing
CEIL = 3.2 * MM  # the top cover's underside, above the housing (room for the latch at rest)
WALL = 1.0 * MM
STOP = 7.6 * MM  # the back wall, for the housing's front (0.6 mm past latched)
DEPTH = 10.0 * MM
DEVICE = (16.0 * MM, 8.0 * MM, 10.0 * MM)  # the device around it: width, height, depth
HOUSING, LATCH, DEVICE_COLOR, CONNECTOR = "#1b1c1e", "#b8bcc2", "#2b2d31", "#1b1c1e"
DENSITY = 1300.0
STEEL = 7900.0
LATCH_STRENGTH = 20.0  # N the check pulls with: an estimate (no public figure found)


def _rot(phi: float) -> np.ndarray:
    c, s = math.cos(phi), math.sin(phi)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def _lean() -> float:
    return LUG[2] * math.tan(REST) + UNDERCUT


def _lever_points(phi: float) -> list[np.ndarray]:
    """The plate and the two shoulders' points, in the end's frame, with the latch at angle phi."""
    w, t, length = LEVER
    z0, z1, lh, ramp = LUG
    plate = np.array([[x, y, z] for x in (-w / 2, w / 2) for y in (0, t) for z in (-length, 0)])
    back = _lean()
    out = [plate]
    for xc in (-SHOULDERS[0], SHOULDERS[0]):
        hw = SHOULDERS[1] / 2
        out.append(
            np.array(
                [
                    [x, y, z]
                    for x in (xc - hw, xc + hw)
                    for (y, z) in ((t, -z1), (t + lh, -z1 - back), (t + lh, -z0 - ramp), (t, -z0))
                ]
            )
        )
    R, h = _rot(phi), np.array([0.0, HINGE[0], HINGE[1]])
    return [p @ R.T + h for p in out]


def depression_edge() -> float:
    """Where the depressions start (m from the device connector's face): a shoulder's back face,
    latch at rest and connector latched, crosses the cover's underside there."""
    t, lh, z1 = LEVER[1], LUG[2], LUG[1]
    R, h = _rot(REST), np.array([0.0, HINGE[0], HINGE[1]])
    a = R @ np.array([0.0, t, -z1]) + h
    b = R @ np.array([0.0, t + lh, -z1 - _lean()]) + h
    if not a[1] <= CEIL <= b[1]:
        raise ValueError("the shoulders' back faces do not reach the cover")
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


def _housing_pieces() -> list[TriMesh]:
    """The housing in convex boxes: around the tongue's cavity at the front, solid behind."""
    z0, z1 = TONGUE_Z - CAVITY, FRONT
    bx, by0, by1 = BLADE[0] + C, BLADE[1] - C, BLADE[2] + C
    fx0, fx1, fy1 = FOOT[0] - C, FOOT[1] + C, FOOT[2] + C
    pw, pd, pz0 = POCKET
    # the outside in pieces as long as the housing: where two pieces meet, a step of the rounding's size
    # caught the device connector's mouth
    return [
        box(-HW, HW, -HH, by0, BACK, z1),  # under the blade
        box(-HW, fx0, by1, HH - pd, BACK, z1),  # over the blade, under the pocket's floor
        box(fx0, fx1, fy1, HH, BACK, z1),  # over the foot
        box(fx1, HW, by0, HH, BACK, z1),  # the side beyond the foot
        box(-HW, -bx, by0, by1, BACK, z1),  # the side beyond the blade's other end
        # solid behind the cavity
        box(-bx, fx0, by0, by1, BACK, z0),
        box(fx0, fx1, by0, fy1, BACK, z0),
        # the top around the pocket the latch's tail is pressed into
        box(-HW, -pw, HH - pd, HH, BACK, z1),
        box(pw, fx0, HH - pd, HH, BACK, z1),
        box(-pw, pw, HH - pd, HH, BACK, pz0),
        box(-pw, pw, HH - pd, HH, HINGE[1], z1),
    ]


def plug(cable_color: str) -> dict:
    """The SATA cable connector: {"frame": (visuals, hulls, mass, com, inertia), "moving": [latch]}."""
    pieces = [_mesh_of(p) for p in leadin.guide([p.points for p in _housing_pieces()], FRONT, "tip")]
    ow, oh, oback = OVERMOLD
    overmold = box(-ow / 2, ow / 2, -oh / 2, oh / 2, oback, BACK)
    m_h, c_h, i_h = props(pieces, DENSITY)
    m_o, c_o, i_o = props([overmold], DENSITY)
    mass = m_h + m_o
    com = (m_h * c_h + m_o * c_o) / mass
    inertia = shift(i_h, m_h, c_h - com) + shift(i_o, m_o, c_o - com)
    hulls = [p.points for p in pieces] + [overmold.points]
    frame_vis = [(merge(pieces), HOUSING, "plastic"), (overmold, HOUSING, "plastic")]

    parts = _lever_points(REST)
    meshes = [_mesh_of(p) for p in parts]
    m, c, i_l = props(meshes, STEEL)
    latch = MovingPart(
        "Latch",
        "revolute",
        [(merge(meshes), LATCH, "metal")],
        parts,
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


def adapter(device_color: str = DEVICE_COLOR) -> dict:
    """The device's SATA signal connector, origin on its front face, +Z into it:
    {"visuals", "hulls", "mass"}."""
    w0 = depression_edge()
    w1 = w0 + 2.5 * MM
    b, f, c, wl = HW + GAP, HH + GAP, CEIL, WALL
    pocket = 0.6 * MM
    xs = [(-SHOULDERS[0] - SHOULDERS[1] / 2 - 0.3 * MM, -SHOULDERS[0] + SHOULDERS[1] / 2 + 0.3 * MM)]
    xs.append((-xs[0][1], -xs[0][0]))
    pieces = [
        box(-b - wl, b + wl, -f - wl, -f, 0, DEPTH),  # floor
        box(-b - wl, -b, -f, c + wl, 0, DEPTH),  # side walls
        box(b, b + wl, -f, c + wl, 0, DEPTH),
        box(-b, b, c, c + wl, 0, w0),  # the top cover; the two depressions between w0 and w1
        box(-b, b, c, c + wl, w1, DEPTH),
        box(-b, b, c + pocket, c + wl, w0, w1),  # the depressions' tops
        box(-b, xs[0][0], c, c + pocket, w0, w1),
        box(xs[0][1], xs[1][0], c, c + pocket, w0, w1),
        box(xs[1][1], b, c, c + pocket, w0, w1),
        box(-b, b, -f, c, STOP, DEPTH),  # the back wall
        # beside the latch channel the cover comes down to the housing's top: only the channel
        # over the latch (its plate's width, 0.3 mm each side) is higher
        box(-b, -(LEVER[0] / 2 + 0.3 * MM), f, c, 0, STOP),
        box(LEVER[0] / 2 + 0.3 * MM, b, f, c, 0, STOP),
        box(-BLADE[0], BLADE[0], BLADE[1], BLADE[2], TONGUE_Z, STOP),  # the tongue: blade
        box(FOOT[0], FOOT[1], BLADE[1], FOOT[2], TONGUE_Z, STOP),  # and the L-shaped key
    ]
    dw, dh, dd = DEVICE
    cy = (c + wl - f - wl) / 2
    device = box(-dw / 2, dw / 2, cy - dh / 2, cy + dh / 2, DEPTH, DEPTH + dd)
    pieces = leadin.guide([p.points for p in pieces], 0.0, "mouth")
    pieces = [_mesh_of(p) for p in leadin.guide(pieces, TONGUE_Z, "tongue")]
    hulls = [p.points for p in pieces + [device]]
    body = merge(pieces)
    visuals = [(body, CONNECTOR, "plastic"), (device, device_color, "plastic")]
    return {"visuals": visuals, "hulls": hulls, "mass": props([body], DENSITY)[0]}
