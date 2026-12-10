"""The FC connector (IEC 61754-13) with its moving parts articulated.

An FC plug screws onto its adapter: its coupling nut turns on the plug body, the body does not turn
(its key sits in the adapter's keyway), and the ferrule, on a spring inside the body, meets the
ferrule on the other side of the adapter and is pushed back until the spring gives its rated force.
So the plug is three rigid bodies, not one:

- the body (frame): what the cable holds, with the key, the shoulder that seats on the adapter's
  end face, and the boot;
- the coupling nut: a revolute joint about the plug's axis, with an internal M8 x 0.75 thread;
- the ferrule: a prismatic joint along the axis, its spring a linear drive (stiffness, target 0).

The fixed receptacle is an FC adapter in a device face: an external M8 x 0.75 thread on its
barrel, a keyway, the alignment sleeve, and the other side's ferrule standing at the optical plane.

Frames as everywhere in Filaire (connectors.py): the plug's origin on its mating plane (here the
shoulder's front face, which meets the adapter's end face when the plug is fully screwed on), +Z
out of the tip; the adapter's origin on its end face, +Z into it. Lengths in metres here.

Values: the thread (M8 x 0.75), the spring force when mated (7.8 to 11.8 N), the key width
(at most 2.14 mm) and the coupling nut's diameter (9.7 mm) are the standard's and the datasheets'
(sources.py); the rest is marked approximate in the connector's entry (connectors.py).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import threads
from .mesh3d import TriMesh, mass_properties, merge

MM = 1e-3
PITCH = 0.75 * MM
MAJOR = 8.0 * MM
PROFILE = threads.iso_profile(MAJOR, PITCH)

# the plug (mm values from the standard and datasheets, see sources.py "fc_*")
KEY_WIDTH = 2.0 * MM  # under the 2.14 mm limit of an FC/PC plug key
NUT_RADIUS = 9.7 / 2 * MM  # coupling nut, Ø9.7
SPRING_FORCE = (7.8, 11.8)  # N, ferrule compression force when mated
FERRULE_RADIUS = 1.25 * MM  # Ø2.5 ferrule
# approximate (connectors.py, approximate list)
SPRING_RATE = 10.0 / MM  # N/m: the standard fixes the force when mated, not the rate
FERRULE_TRAVEL = 1.5 * MM
FERRULE_LENGTH = 10.0 * MM
NUT_FRICTION = 1e-3  # N m: the nut turns freely on the body, by hand; not zero, so it does not spin on
NOSE = (1.30 * MM, 2.0 * MM, 2.0 * MM)  # nose around the ferrule: inner, outer radius, length
KEY_RADIAL = (1.95 * MM, 2.6 * MM)
SHOULDER = (2.0 * MM, 3.2 * MM, 1.0 * MM)  # inner, outer radius, length behind the mating plane
BODY = (3.2 * MM, 9.0 * MM)  # radius, back to z = -9 mm
BOOT = (3.4 * MM, 1.9 * MM, 40.0 * MM)  # radius at the body, at the cable, back to z = -40 mm
NUT_SPAN = (-3.0 * MM, 4.0 * MM)  # the nut from its back lip to its front
NUT_THREAD = (-0.2 * MM, 3.8 * MM)  # its internal thread, 4 mm, when the plug is mated
NUT_LIP = 3.4 * MM  # inner radius of the lip behind the thread
# the adapter
BARREL_THREAD = 5.5 * MM  # thread length on the barrel, (15 - 4) / 2 from an adapter drawing
BORE = 2.1 * MM  # radius of the barrel's bore (the nose goes in)
KEYWAY = (30.0, 2.9 * MM, 2.5 * MM)  # half angle (degrees), outer radius, depth
SLEEVE = (1.265 * MM, 2.6 * MM)  # bore radius of the alignment sleeve, where it starts
OPTICAL_PLANE = 7.5 * MM  # the adapter's middle: the other ferrule's end face
FLANGE = (15.0 * MM, 4.0 * MM)  # square flange, thickness
DEVICE = (24.0 * MM, 16.0 * MM)  # the device face around the adapter: square side, depth

STEEL, NICKEL, ZIRCONIA, BOOT_PLASTIC = "#8c9096", "#c9ccd1", "#f2f0ea", "#e8c62c"
DENSITY = {"frame": 7900.0, "nut": 8500.0, "ferrule": 6000.0, "boot": 1200.0, "adapter": 8500.0}


@dataclass
class MovingPart:
    """A part of a connector end that moves on its own joint, in the end's frame at rest."""

    name: str  # prim name: Nut, Ferrule
    joint: str  # revolute | prismatic, about or along the end's +Z
    visuals: list  # [(TriMesh, colour, look)]
    hulls: list
    mass: float
    com: np.ndarray
    inertia: np.ndarray
    limits: tuple | None = None  # (lower, upper): m for a prismatic joint, None: free
    stiffness: float = 0.0  # N/m (prismatic) or N m/rad (revolute) towards the rest position
    damping: float = 0.0  # N s/m or N m s/rad
    friction: float = 0.0  # N or N m: dry friction of the joint (a nut on its body)
    attrs: dict = field(default_factory=dict)  # filaire:* attributes of its joint


def _ring(r0: float, r1: float, z0: float, z1: float, n: int = 48) -> TriMesh:
    """A closed tube (r0 inner, 0 for a solid cylinder) between z0 and z1."""
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c, s = np.cos(th), np.sin(th)
    pts = [np.c_[r * c, r * s, np.full(n, z)] for r in (r1, r0) for z in (z0, z1)]
    P = np.vstack(pts)
    o0, o1, i0, i1 = 0, n, 2 * n, 3 * n
    F = []
    for i in range(n):
        j = (i + 1) % n
        F += [[o0 + i, o0 + j, o1 + j], [o0 + i, o1 + j, o1 + i]]  # outside
        if r0 > 0:
            F += [[i0 + i, i1 + j, i0 + j], [i0 + i, i1 + i, i1 + j]]  # bore
            F += [[o0 + i, i0 + j, o0 + j], [o0 + i, i0 + i, i0 + j]]  # bottom ring
            F += [[o1 + i, o1 + j, i1 + j], [o1 + i, i1 + j, i1 + i]]  # top ring
    if r0 == 0:  # caps
        P = np.vstack([P[: 2 * n], [[0, 0, z0], [0, 0, z1]]])
        cb, ct = 2 * n, 2 * n + 1
        for i in range(n):
            j = (i + 1) % n
            F += [[cb, o0 + j, o0 + i], [ct, o1 + i, o1 + j]]
    return TriMesh(P, np.array(F, dtype=np.int64))


def _cone(r0: float, r1: float, z0: float, z1: float, n: int = 48) -> TriMesh:
    """A closed frustum: radius r0 at z0, r1 at z1."""
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    P = np.vstack([np.c_[r * np.cos(th), r * np.sin(th), np.full(n, z)] for r, z in ((r0, z0), (r1, z1))])
    P = np.vstack([P, [[0, 0, z0], [0, 0, z1]]])
    F = []
    for i in range(n):
        j = (i + 1) % n
        F += [[i, j, n + j], [i, n + j, n + i], [2 * n, j, i], [2 * n + 1, n + i, n + j]]
    return TriMesh(P, np.array(F, dtype=np.int64))


def _box(x0, x1, y0, y1, z0, z1) -> TriMesh:
    P = np.array([[x, y, z] for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)], float)
    F = [
        [0, 2, 1],
        [1, 2, 3],
        [4, 5, 6],
        [5, 7, 6],
        [0, 1, 4],
        [1, 5, 4],
        [2, 6, 3],
        [3, 6, 7],
        [0, 4, 2],
        [2, 4, 6],
        [1, 3, 5],
        [3, 7, 5],
    ]
    return TriMesh(P, np.array(F, dtype=np.int64))


def _cylinder_hull(r: float, z0: float, z1: float, n: int = 16) -> np.ndarray:
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.array([[r * math.cos(t), r * math.sin(t), z] for z in (z0, z1) for t in th])


def _sector_hulls(r0: float, r1: float, z0: float, z1: float, n: int = 24, skip=None) -> list:
    """An annulus as n convex sectors; skip(angle_deg) drops the sectors it is true for (by their
    middle angle, measured from +Y, the key's side)."""
    out = []
    d = 2 * np.pi / n
    for k in range(n):
        a0, a1 = k * d, (k + 1) * d
        mid = math.degrees((a0 + a1) / 2)
        if skip is not None and skip(((mid - 90.0) + 180.0) % 360.0 - 180.0):
            continue
        pts = [
            [r * math.cos(a), r * math.sin(a), z]
            for a in (a0, (a0 + a1) / 2, a1)
            for r in (r0, r1)
            for z in (z0, z1)
        ]
        out.append(np.array(pts))
    return out


def _props(meshes: list, density: float):
    mp = mass_properties(merge(meshes), density)
    return mp["mass"], mp["com"], mp["inertia"]


def ferrule_protrusion(force: float) -> float:
    """How far the free ferrule's tip stands past the mating plane (m) for the spring to give
    `force` (N) against the other ferrule at the optical plane."""
    return OPTICAL_PLANE + force / SPRING_RATE


def plug(cable_color: str, spring_force: float, nut_clearance: float) -> dict:
    """The FC plug's three bodies: {"frame": (visuals, hulls, mass, com, inertia), "moving": [MovingPart]}.
    spring_force: N when mated (drawn in SPRING_FORCE); nut_clearance: m, radial per side (6H)."""
    zn, zs, rb = NOSE[2], SHOULDER[2], BODY[0]
    # ---- the body: nose and key ahead of the mating plane, shoulder, body, boot
    nose = _ring(NOSE[0], NOSE[1], 0.0, zn)
    key = _box(-KEY_WIDTH / 2, KEY_WIDTH / 2, KEY_RADIAL[0], KEY_RADIAL[1], 0.0, zn)
    shoulder = _ring(SHOULDER[0], SHOULDER[1], -zs, 0.0)
    body = _ring(NOSE[0], rb, -BODY[1], -zs)
    boot = _cone(BOOT[0], BOOT[1], -BODY[1], -BOOT[2])
    boot = TriMesh(boot.points * [1, 1, 1], boot.faces[:, [0, 2, 1]])  # frustum built with z1 < z0
    metal = [nose, key, shoulder, body]
    m_metal, c_metal, i_metal = _props(metal, DENSITY["frame"])
    m_boot, c_boot, i_boot = _props([boot], DENSITY["boot"])
    mass = m_metal + m_boot
    com = (m_metal * c_metal + m_boot * c_boot) / mass
    inertia = _shift(i_metal, m_metal, c_metal - com) + _shift(i_boot, m_boot, c_boot - com)
    frame_hulls = (
        _sector_hulls(NOSE[0], NOSE[1], 0.0, zn, 12)
        + [
            np.array(
                [[x, y, z] for x in (-KEY_WIDTH / 2, KEY_WIDTH / 2) for y in KEY_RADIAL for z in (0.0, zn)]
            )
        ]
        + _sector_hulls(SHOULDER[0], SHOULDER[1], -zs, 0.0, 12)
        + [_cylinder_hull(rb, -BODY[1], -zs)]
        + [
            _cylinder_hull(BOOT[0], -BODY[1] - 8 * MM, -BODY[1]),
            _cylinder_hull(BOOT[1] + 0.6 * MM, -BOOT[2], -BODY[1] - 8 * MM),
        ]
    )
    frame_vis = [
        (merge(metal), NICKEL, "metal"),
        (boot, BOOT_PLASTIC if cable_color is None else cable_color, "plastic"),
    ]

    # ---- the coupling nut: internal thread, a lip behind it, round and knurled outside
    t0, t1 = NUT_THREAD
    nut_mesh = threads.round_nut(PROFILE, t0, t1, NUT_RADIUS, nut_clearance, knurl=36)
    lip = _ring(NUT_LIP, NUT_RADIUS, NUT_SPAN[0], t0)
    front = _ring(PROFILE["d"] / 2 + nut_clearance, NUT_RADIUS, t1, NUT_SPAN[1])
    nut_hulls = threads.segments(PROFILE, t0, t1, nut_clearance, "internal", outer=NUT_RADIUS)
    nut_hulls += _sector_hulls(NUT_LIP, NUT_RADIUS, NUT_SPAN[0], t0, 12)
    m, c, inertia_n = _props([nut_mesh, lip, front], DENSITY["nut"])
    nut = MovingPart(
        "Nut",
        "revolute",
        [(merge([nut_mesh, lip, front]), STEEL, "metal")],
        nut_hulls,
        m,
        c,
        inertia_n,
        damping=1e-5,
        friction=NUT_FRICTION,
        attrs={
            "filaire:threadPitch": PITCH,
            "filaire:threadMajorDiameter": MAJOR,
            "filaire:threadClearance": nut_clearance,
        },
    )

    # ---- the ferrule on its spring: free, it stands out so that mated it gives spring_force
    tip = ferrule_protrusion(spring_force)
    fer = _ring(0.0, FERRULE_RADIUS, tip - FERRULE_LENGTH, tip)
    m, c, inertia_f = _props([fer], DENSITY["ferrule"])
    ferrule = MovingPart(
        "Ferrule",
        "prismatic",
        [(fer, ZIRCONIA, "plastic")],
        [_cylinder_hull(FERRULE_RADIUS, tip - FERRULE_LENGTH, tip, 24)],
        m,
        c,
        inertia_f,
        limits=(-FERRULE_TRAVEL, 0.0),
        stiffness=SPRING_RATE,
        damping=0.2,
        attrs={"filaire:springForceMated": float(spring_force), "filaire:springRate": SPRING_RATE},
    )
    return {"frame": (frame_vis, frame_hulls, mass, com, inertia), "moving": [nut, ferrule]}


def _shift(inertia: np.ndarray, mass: float, d: np.ndarray) -> np.ndarray:
    """Parallel axis: the inertia about a point at -d from the centre of mass."""
    d = np.asarray(d, float)
    return inertia + mass * (np.dot(d, d) * np.eye(3) - np.outer(d, d))


def adapter(clearance: float, device_color: str = "#2b2d31") -> dict:
    """The fixed FC adapter in a device face, origin on the barrel's end face, +Z into it:
    {"visuals": [(TriMesh, colour, look)], "hulls": [...], "mass": kg}. clearance: m, radial per
    side of its external thread (6g)."""
    core = PROFILE["d3"] / 2 - clearance - 0.2 * MM  # under the thread pieces
    barrel = threads.threaded_tube(PROFILE, 0.0, BARREL_THREAD, BORE, clearance)
    sleeve = _ring(SLEEVE[0], BORE, SLEEVE[1], OPTICAL_PLANE)
    fl, ft = FLANGE
    flange = _box(-fl / 2, fl / 2, -fl / 2, fl / 2, BARREL_THREAD, BARREL_THREAD + ft)
    dev_side, dev_depth = DEVICE
    z_dev = BARREL_THREAD + ft
    device = _box(-dev_side / 2, dev_side / 2, -dev_side / 2, dev_side / 2, z_dev, z_dev + dev_depth)
    other = _ring(0.0, FERRULE_RADIUS, OPTICAL_PLANE, OPTICAL_PLANE + FERRULE_LENGTH / 2)
    half, kr, kd = KEYWAY
    hulls = threads.segments(PROFILE, 0.0, BARREL_THREAD, clearance, "external")
    # the barrel's wall: a keyway cut in its front at the key's side (+Y), full behind it
    hulls += _sector_hulls(kr, core, 0.0, BARREL_THREAD, 24)
    hulls += _sector_hulls(BORE, kr, 0.0, kd, 24, skip=lambda a: abs(a) < half)
    hulls += _sector_hulls(BORE, kr, kd, BARREL_THREAD, 24)
    hulls += _sector_hulls(SLEEVE[0], BORE, SLEEVE[1], OPTICAL_PLANE, 24)
    # the flange as a ring around the bore (the ferrule passes through it), the device face behind
    hulls += _sector_hulls(BORE, fl / 2, BARREL_THREAD, BARREL_THREAD + ft, 24)
    hulls += [
        device.points,
        _cylinder_hull(FERRULE_RADIUS, OPTICAL_PLANE, OPTICAL_PLANE + FERRULE_LENGTH / 2, 24),
    ]
    visuals = [
        (merge([barrel, sleeve, flange]), NICKEL, "metal"),
        (device, device_color, "plastic"),
        (other, ZIRCONIA, "plastic"),
    ]
    mass = mass_properties(merge([barrel, sleeve, flange]), DENSITY["adapter"])["mass"]
    return {"visuals": visuals, "hulls": hulls, "mass": mass}
