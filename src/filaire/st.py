"""The ST connector (BFOC/2.5, IEC 61754-2) with its moving parts articulated: a bayonet coupling nut.

An ST plug couples to its adapter by a quarter turn of its nut. The adapter's barrel carries two
studs; the nut has two slots, each an axial entry from its front, a quarter-turn arc at its far end,
and a small notch at the arc's end toward the front. Pushed in, the studs run down the entries (the
key on the plug's nose in the barrel's keyway keeps the body from turning); the nut is turned a
quarter turn, the studs run along the arcs; let go, the ferrule's spring pushes the plug back and the
studs drop into the notches, which hold the nut from turning back. To uncouple: push, turn back,
pull. So the plug is three rigid bodies:

- the body: what the cable holds, its nose with the key, the boot;
- the coupling nut (`Nut`): a revolute joint about the plug's +Z, slotted;
- the ferrule (`Ferrule`): a prismatic joint along +Z, its spring a linear drive.

The fixed receptacle is an ST adapter in a device face: the barrel with its bore, keyway and two
studs, the sleeve and the other side's ferrule at the optical plane.

Frames as everywhere in Filaire (connectors.py): the mate frame's origin on the barrel's front face
when the plug is coupled, +Z the insertion direction. Lengths in metres.

The ferrule's diameter (2.5 mm) and the bayonet coupling with a spring-loaded ferrule are the
standard's (sources.py); its force when mated is not in its public preview: the range of the other
Ø2.5 ferrule families (FC, SC: 7.8 to 11.8 N) is used, marked approximate, like the nut, the
studs, the slots and the adapter (connectors.py, approximate).
"""

from __future__ import annotations

import math

import numpy as np

from . import geometry2d as g2
from . import leadin
from .mesh3d import TriMesh, merge
from .moving import MovingPart, box, cone, cylinder_hull, props, ring, shift

MM = 1e-3
SPRING_FORCE = (7.8, 11.8)  # N when mated: the Ø2.5 families' range (FC, SC), approximate here
FERRULE_RADIUS = 1.25 * MM
# approximate
SPRING_RATE = 10.0 / MM
FERRULE_TRAVEL = 2.0 * MM
FERRULE_LENGTH = 10.0 * MM
NOSE = (1.35 * MM, 2.0 * MM, 4.0 * MM)  # nose around the ferrule: inner, outer radius, length
KEY = (1.0 * MM, 2.0 * MM, 2.55 * MM)  # key on the nose (+X): width, radial from, to
BODY_R, BODY_BACK = 3.1 * MM, -12.0 * MM
SHOULDER = -0.6 * MM  # the body's front: 0.6 mm short of the barrel when coupled (room to push in)
BOOT = (3.0 * MM, 1.8 * MM, 40.0 * MM)
NUT_R = (3.25 * MM, 4.8 * MM)  # coupling nut: bore, outside radius
NUT_Z = (-3.0 * MM, 4.5 * MM)  # the nut (plug frame, coupled)
SLOT_W = 1.7 * MM  # slot width (studs Ø1.5)
ARC = (1.65 * MM, 3.35 * MM)  # the arc band (z)
NOTCH = (
    3.35 * MM,
    3.75 * MM,
)  # the notch above the arc's end (z): its top holds the stud's top at the mated position
TURN = 90.0  # degrees, the nut's quarter turn (counter-clockwise seen from behind the plug)
BARREL = (2.1 * MM, 3.1 * MM, 8.0 * MM)  # adapter barrel: bore, outside radius, length
STUD = (0.75 * MM, 4.2 * MM, 3.0 * MM)  # studs at ±Y: half size, outer radius, z of their centre
KEYWAY = (0.6 * MM, 2.7 * MM, 4.5 * MM)  # keyway in the bore at +X: half width, outer radius, depth
SLEEVE = (1.265 * MM, 4.6 * MM)  # sleeve bore radius, from z
OPTICAL_PLANE = 7.5 * MM
FLANGE = (12.0 * MM, 3.0 * MM)  # the adapter's flange behind the barrel: square side, thickness
DEVICE = (18.0 * MM, 10.0 * MM)
METAL, NICKEL, ZIRCONIA = "#8c9096", "#c9ccd1", "#f2f0ea"
DENSITY = {"body": 7900.0, "nut": 8500.0, "ferrule": 6000.0, "boot": 1200.0, "adapter": 8500.0}


def _prism(poly, z0: float, z1: float) -> np.ndarray:
    """Points of a 2D convex polygon (mm) extruded between z0 and z1 (m)."""
    xy = np.asarray(poly.exterior.coords)[:-1] * MM
    return np.vstack([np.c_[xy, np.full(len(xy), z)] for z in (z0, z1)])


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


def _wedge(a0: float, a1: float, r: float):
    """A pie slice (mm) from angle a0 to a1 (degrees), out to radius r."""
    angles = np.radians(np.linspace(a0, a1, 16))
    return g2.Polygon([(0.0, 0.0)] + [(r * math.cos(a), r * math.sin(a)) for a in angles])


def _nut_bands() -> list:
    """The nut's wall, band by band along z, as 2D regions (mm) in the nut's frame: full behind the
    arcs, the arcs, the notches with the entries, the entries alone at the front."""
    r_in, r_out = NUT_R[0] / MM, NUT_R[1] / MM
    wall = g2.circle(2 * r_out).difference(g2.circle(2 * r_in))
    w, big = SLOT_W / MM, 2 * r_out + 2
    entries = g2.rect(w, big)  # through the axis: both entries, at ±Y (90° and 270°)
    notches = g2.rect(big, w)  # both notches, at 0° and 180° (the studs after the quarter turn)
    half = math.degrees(math.asin((w / 2) / r_in))
    arcs = g2.union(_wedge(-half, TURN + half, big), _wedge(180 - half, 180 + TURN + half, big))
    return [
        (NUT_Z[0], ARC[0], wall),
        (ARC[0], ARC[1], wall.difference(arcs)),
        (NOTCH[0], NOTCH[1], wall.difference(g2.union(entries, notches))),
        (NOTCH[1], NUT_Z[1], wall.difference(entries)),
    ]


def ferrule_protrusion(force: float) -> float:
    return OPTICAL_PLANE + force / SPRING_RATE


def plug(cable_color: str, spring_force: float) -> dict:
    """The ST plug: {"frame": (visuals, hulls, mass, com, inertia), "moving": [nut, ferrule]}."""
    round_nose = g2.circle(2 * NOSE[1]).difference(g2.circle(2 * NOSE[0]))
    tab = g2.box(KEY[1] - 0.1 * MM, -KEY[0] / 2, KEY[2], KEY[0] / 2)  # the key, from inside the nose
    leads = leadin.leads(g2.union(round_nose, tab), NOSE[2])
    nose = leadin.mesh(round_nose, SHOULDER, NOSE[2], leads)
    key = leadin.mesh(tab.difference(g2.circle(2 * NOSE[1])), 0.0, NOSE[2], leads)
    body = ring(NOSE[0], BODY_R, BODY_BACK, SHOULDER)
    boot = cone(BOOT[0], BOOT[1], BODY_BACK, -BOOT[2])
    boot = TriMesh(boot.points, boot.faces[:, [0, 2, 1]])
    m_m, c_m, i_m = props([nose, key, body], DENSITY["body"])
    m_b, c_b, i_b = props([boot], DENSITY["boot"])
    mass = m_m + m_b
    com = (m_m * c_m + m_b * c_b) / mass
    inertia = shift(i_m, m_m, c_m - com) + shift(i_b, m_b, c_b - com)
    hulls = [leadin.prism(poly, SHOULDER, NOSE[2], leads) for poly in g2.convex_parts(round_nose)]
    hulls += [leadin.prism(tab, 0.0, NOSE[2], leads), cylinder_hull(BODY_R, BODY_BACK, SHOULDER, 24)]
    hulls += [
        cylinder_hull(BOOT[0], BODY_BACK - 10 * MM, BODY_BACK),
        cylinder_hull(BOOT[1] + 0.4 * MM, -BOOT[2], BODY_BACK - 10 * MM),
    ]
    frame_vis = [(merge([nose, key, body]), NICKEL, "metal"), (boot, cable_color, "plastic")]

    pieces = [_prism(poly, z0, z1) for z0, z1, region in _nut_bands() for poly in g2.convex_parts(region)]
    pieces = leadin.guide(pieces, NUT_Z[1], "tip")
    meshes = [_mesh_of(p) for p in pieces]
    m, c, i_n = props(meshes, DENSITY["nut"])
    nut = MovingPart(
        "Nut",
        "revolute",
        [(merge(meshes), METAL, "metal")],
        pieces,
        m,
        c,
        i_n,
        damping=1e-5,
        friction=1e-3,
        attrs={"filaire:bayonetTurn": TURN},
    )

    tip = ferrule_protrusion(spring_force)
    fer, fer_hull = leadin.peg(FERRULE_RADIUS, tip - FERRULE_LENGTH, tip, 24)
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
        damping=0.2,
        attrs={"filaire:springForceMated": float(spring_force), "filaire:springRate": SPRING_RATE},
    )
    return {"frame": (frame_vis, hulls, mass, com, inertia), "moving": [nut, ferrule]}


def adapter(device_color: str = "#2b2d31") -> dict:
    """The ST adapter in a device face, origin on the barrel's front face, +Z into it."""
    bore, r_out, length = BARREL
    wall = g2.circle(2 * r_out / MM).difference(g2.circle(2 * bore / MM))
    keyway = g2.rect(KEYWAY[1] / MM, 2 * KEYWAY[0] / MM, KEYWAY[1] / MM / 2, 0.0)
    front = wall.difference(keyway)
    # the barrel's front guides the nose into its bore, and the nut over it
    hulls = leadin.guide([_prism(p, 0.0, KEYWAY[2]) for p in g2.convex_parts(front)], 0.0, "tongue")
    hulls += [_prism(p, KEYWAY[2], length) for p in g2.convex_parts(wall)]
    sleeve = g2.circle(2 * bore / MM).difference(g2.circle(2 * SLEEVE[0] / MM))
    collar = [_prism(p, SLEEVE[1], OPTICAL_PLANE) for p in g2.convex_parts(sleeve)]
    hulls += leadin.guide(collar, SLEEVE[1], "mouth")
    s, ro, zs = STUD
    studs = [
        box(-s, s, r_out - 0.2 * MM, ro, zs - s, zs + s),
        box(-s, s, -ro, -r_out + 0.2 * MM, zs - s, zs + s),
    ]
    hulls += [b.points for b in studs]
    fl, ft = FLANGE
    flange = box(-fl / 2, fl / 2, -fl / 2, fl / 2, length, length + ft)
    side, depth = DEVICE
    device = box(-side / 2, side / 2, -side / 2, side / 2, length + ft, length + ft + depth)
    other = ring(0.0, FERRULE_RADIUS, OPTICAL_PLANE, OPTICAL_PLANE + 3.0 * MM)
    hulls += [
        flange.points,
        device.points,
        cylinder_hull(FERRULE_RADIUS, OPTICAL_PLANE, OPTICAL_PLANE + 3.0 * MM, 24),
    ]
    barrel = merge([_mesh_of(h) for h in hulls[: -3 - 2]] + [flange])
    visuals = [
        (merge([barrel] + studs), NICKEL, "metal"),
        (device, device_color, "plastic"),
        (other, ZIRCONIA, "plastic"),
    ]
    return {"visuals": visuals, "hulls": hulls, "mass": props([barrel], DENSITY["adapter"])[0], "moving": []}
