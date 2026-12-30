"""The DisplayPort plug (standard size, 20 positions) with its latch articulated.

A latching DisplayPort plug has two metal latch arms inside its shell, one near each side, fixed in
the overmold at their back; each ends at the front in a hook that stands up through a slot in the
top of the plug's shell, a ramp in front and a steep face behind. Pushed in, the receptacle's shell
presses the hooks down; at the end they spring up into two holes in the top of the receptacle's
shell, and a pull draws their back faces against the holes' front edges. A release button on the
overmold presses both arms down at once and the plug comes out. So the plug is four rigid bodies:

- the shell and overmold (body): what the cable holds, D-shaped (one corner chamfered);
- the two latch arms (`Latch_R`, `Latch_L`): revolute joints about the plug's X axis at their back,
  each with a spring (an angular drive, target 0) holding its hook up;
- the release button (`Button`): a prismatic joint along -Y in the overmold's top, sprung up, whose
  stem rests on both arms.

The fixed receptacle is a DisplayPort receptacle in a device face: its shell around the plug with
the two latch holes in its top, and its back.

Frames as everywhere in Filaire (connectors.py): the mate frame's origin on the receptacle's front
face when the plug is latched, +Z the insertion direction. Lengths in metres.

The shell (16.10 × 4.76 mm, D-shaped) and the mating forces (44.1 N at most to insert, the latch
holding 49.0 N at least) are from sources (connectors.py); the arms, hooks, button and their
springs, the chamfer's size and the receptacle's depth are approximate (connectors.py, approximate).
"""

from __future__ import annotations

import numpy as np

from . import geometry2d as g2
from . import leadin
from .mesh3d import TriMesh, extrude, merge
from .moving import MovingPart, box, props, shift

MM = 1e-3
WIDTH, HEIGHT = 16.10, 4.76  # the shell (mm)
LATCHED_MIN = 49.0  # N, the latch's strength (connectors.py, Mating.latched_min)
# approximate
CHAMFER = 1.5  # mm, the cut corner (bottom, -X): the D shape
FRONT = 8.5 * MM  # the shell's front, latched
SHELL_BACK = -2.0 * MM  # the shell's back, where the overmold starts
OVERMOLD = (20.0, 8.0, 1.5, -30.0 * MM)  # width, height, corner radius (mm), back to
HH = HEIGHT / 2 * MM
ARM_X = 5.55 * MM  # the arms' and hooks' centres, ±X
ARM = (1.2 * MM, 0.3 * MM, -12.0 * MM, 6.5 * MM)  # width, thickness, root z, front z
ARM_TOP = HH - 0.2 * MM  # the arms' top surface (inside the shell's top)
HOOK = (3.5 * MM, 5.0 * MM, 6.3 * MM, 0.9 * MM)  # back face z, top's front z, ramp's foot z, height
UNDERCUT = 0.1 * MM  # the hook's back face leans back at its top
ARM_RATE = 0.02  # N m/rad, each arm's spring
ARM_RANGE = (-0.02, 0.25)  # rad: a little up, pressed down (the hooks are in front of the roots)
BUTTON = (6.6 * MM, 3.0 * MM, -4.5 * MM)  # the stem across both arms: half width, length, centre z
BUTTON_TRAVEL = 1.2 * MM
BUTTON_RATE = 300.0  # N/m, its spring
GAP = 0.06 * MM  # the receptacle's shell around the plug's
WALL = 0.4 * MM
CEIL = HH + GAP
HOLE = (1.8 * MM, 2.2 * MM)  # the latch holes in the receptacle's top: width, length
STOP = 9.1 * MM  # the receptacle's back, for the plug's front (0.6 mm past latched)
DEPTH = 10.5 * MM
DEVICE = (24.0 * MM, 12.0 * MM, 10.0 * MM)  # the device around it: width, height, depth
SHELL, OVERMOLD_COLOR, METAL, DEVICE_COLOR = "#b8bcc2", "#1b1c1e", "#b8bcc2", "#2b2d31"
STEEL, PLASTIC = 7900.0, 1300.0


def outline(grow: float = 0.0):
    """The shell's D-shaped section (mm), grown by `grow` mm."""
    w, h, c = WIDTH / 2 + grow, HEIGHT / 2 + grow, CHAMFER
    return g2.Polygon([(-w + c, -h), (w, -h), (w, h), (-w, h), (-w, -h + c)])


def _lean() -> float:
    return UNDERCUT


def _hook_points(xc: float) -> np.ndarray:
    """A hook at rest, in the end's frame: its back face leaning back at its top, a ramp in front."""
    zb, zt, zr, hh = HOOK
    hw = ARM[0] / 2
    y0 = ARM_TOP
    return np.array(
        [
            [x, y, z]
            for x in (xc - hw, xc + hw)
            for (y, z) in ((y0, zb), (y0 + hh, zb - _lean()), (y0 + hh, zt), (y0, zr))
        ]
    )


def hole_edge() -> float:
    """Where the latch holes start (m from the receptacle's face): a hook's back face, plug latched,
    crosses the receptacle's ceiling there."""
    zb, _, _, hh = HOOK
    k = (CEIL - ARM_TOP) / hh
    if not 0.0 < k < 1.0:
        raise ValueError("the hooks do not reach the receptacle's ceiling")
    return zb - k * _lean()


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


def _prism(poly, z0: float, z1: float) -> np.ndarray:
    xy = np.asarray(poly.exterior.coords)[:-1] * MM
    return np.vstack([np.c_[xy, np.full(len(xy), z)] for z in (z0, z1)])


def _scaled(region):
    from shapely import affinity

    return affinity.scale(region, MM, MM, origin=(0, 0))


def plug(cable_color: str) -> dict:
    """The DisplayPort plug's four bodies: {"frame": (...), "moving": [Latch_R, Latch_L, Button]}."""
    section = _scaled(outline())
    leads = leadin.leads(section, FRONT - SHELL_BACK)
    shell = leadin.mesh(section, SHELL_BACK, FRONT, leads)
    ow, oh, orad, oback = OVERMOLD
    mold_region = _scaled(g2.rrect(ow, oh, orad))
    mold = extrude(mold_region, oback, SHELL_BACK)
    m_s, c_s, i_s = props([shell], STEEL * 0.3)  # a thin metal shell around an insert, on average
    m_o, c_o, i_o = props([mold], PLASTIC)
    mass = m_s + m_o
    com = (m_s * c_s + m_o * c_o) / mass
    inertia = shift(i_s, m_s, c_s - com) + shift(i_o, m_o, c_o - com)
    hulls = [leadin.prism(p, SHELL_BACK, FRONT, leads) for p in g2.convex_parts(section)]
    hulls += [_prism(p, oback, SHELL_BACK) for p in g2.convex_parts(g2.rrect(ow, oh, orad))]
    frame_vis = [(shell, SHELL, "metal"), (mold, OVERMOLD_COLOR, "plastic")]

    w, t, z0, z1 = ARM
    arms = []
    for side, xc in (("R", -ARM_X), ("L", ARM_X)):
        plate = box(xc - w / 2, xc + w / 2, ARM_TOP - t, ARM_TOP, z0, z1)
        hook = _hook_points(xc)
        meshes = [plate, _mesh_of(hook)]
        m, c, i = props(meshes, STEEL)
        arms.append(
            MovingPart(
                f"Latch_{side}",
                "revolute",
                [(merge(meshes), METAL, "metal")],
                [plate.points, hook],
                m,
                c,
                i,
                limits=ARM_RANGE,
                stiffness=ARM_RATE,
                damping=1e-5,
                attrs={"filaire:latchRate": ARM_RATE},
                axis="X",
                anchor=(0.0, ARM_TOP - t / 2, z0),
            )
        )
    bw, bl, bz = BUTTON
    top = oh / 2 * MM
    stem = box(-bw, bw, ARM_TOP + 0.05 * MM, top, bz - bl / 2, bz + bl / 2)  # down to just above the arms
    cap = box(-bw * 0.6, bw * 0.6, top, top + 0.8 * MM, bz - bl / 2, bz + bl / 2)
    m, c, i = props([stem, cap], PLASTIC)
    button = MovingPart(
        "Button",
        "prismatic",
        [(merge([stem, cap]), OVERMOLD_COLOR, "plastic")],
        [stem.points, cap.points],
        m,
        c,
        i,
        limits=(-BUTTON_TRAVEL, 0.0),
        stiffness=BUTTON_RATE,
        damping=5.0,  # a finger's pace: the stem does not jump through the thin arms
        attrs={"filaire:buttonRate": BUTTON_RATE},
        axis="Y",
    )
    return {"frame": (frame_vis, hulls, mass, com, inertia), "moving": [*arms, button]}


def adapter(device_color: str = DEVICE_COLOR) -> dict:
    """The DisplayPort receptacle in a device face, origin on its front face, +Z into it:
    {"visuals", "hulls", "mass"}."""
    w0 = hole_edge()
    w1 = w0 + HOLE[1]
    g = GAP / MM
    cavity = outline(g)
    wall = outline(g + WALL / MM).difference(cavity)
    holes = g2.union(
        *(g2.rect(HOLE[0] / MM, 2.0, x / MM, (HEIGHT / 2 + g + WALL / MM / 2)) for x in (-ARM_X, ARM_X))
    )
    hulls = [_prism(p, 0.0, w0) for p in g2.convex_parts(wall)]
    hulls += [_prism(p, w0, w1) for p in g2.convex_parts(wall.difference(holes))]
    hulls += [_prism(p, w1, DEPTH) for p in g2.convex_parts(wall)]
    hulls += [_prism(p, STOP, DEPTH) for p in g2.convex_parts(cavity)]  # the back
    hulls = leadin.guide(hulls, 0.0, "mouth")
    dw, dh, dd = DEVICE
    device = box(-dw / 2, dw / 2, -dh / 2, dh / 2, DEPTH, DEPTH + dd)
    body = merge([_mesh_of(h) for h in hulls])
    hulls.append(device.points)
    visuals = [(body, METAL, "metal"), (device, device_color, "plastic")]
    return {"visuals": visuals, "hulls": hulls, "mass": props([body], STEEL * 0.3)[0]}
