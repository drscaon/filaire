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

from . import geometry2d as g2
from . import leadin, threads
from .mesh3d import TriMesh, mass_properties, merge
from .moving import MovingPart, box, cone, cylinder_hull, props, ring, sector_hulls, shift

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


def _annulus(inner: float, outer: float):
    """A ring in the face plane, 48 sides as the meshes of moving.ring."""
    axis = g2.Point(0.0, 0.0)
    return axis.buffer(outer, quad_segs=12).difference(axis.buffer(inner, quad_segs=12))


def ferrule_protrusion(force: float) -> float:
    """How far the free ferrule's tip stands past the mating plane (m) for the spring to give
    `force` (N) against the other ferrule at the optical plane."""
    return OPTICAL_PLANE + force / SPRING_RATE


def plug(cable_color: str, spring_force: float, nut_clearance: float) -> dict:
    """The FC plug's three bodies: {"frame": (visuals, hulls, mass, com, inertia), "moving": [MovingPart]}.
    spring_force: N when mated (drawn in SPRING_FORCE); nut_clearance: m, radial per side (6H)."""
    zn, zs, rb = NOSE[2], SHOULDER[2], BODY[0]
    # ---- the body: nose and key ahead of the mating plane, shoulder, body, boot
    kw, (k0, k1) = KEY_WIDTH / 2, KEY_RADIAL
    front = g2.union(_annulus(NOSE[0], NOSE[1]), g2.box(-kw, k0, kw, k1))
    nose = leadin.mesh(front, 0.0, zn, leadin.leads(front, zn))
    nose_hulls = [*sector_hulls(NOSE[0], NOSE[1], 0.0, zn, 12), box(-kw, kw, k0, k1, 0.0, zn).points]
    shoulder = ring(SHOULDER[0], SHOULDER[1], -zs, 0.0)
    body = ring(NOSE[0], rb, -BODY[1], -zs)
    boot = cone(BOOT[0], BOOT[1], -BODY[1], -BOOT[2])
    boot = TriMesh(boot.points * [1, 1, 1], boot.faces[:, [0, 2, 1]])  # frustum built with z1 < z0
    metal = [nose, shoulder, body]
    m_metal, c_metal, i_metal = props(metal, DENSITY["frame"])
    m_boot, c_boot, i_boot = props([boot], DENSITY["boot"])
    mass = m_metal + m_boot
    com = (m_metal * c_metal + m_boot * c_boot) / mass
    inertia = shift(i_metal, m_metal, c_metal - com) + shift(i_boot, m_boot, c_boot - com)
    frame_hulls = (
        leadin.guide(nose_hulls, zn, "tip")
        + sector_hulls(SHOULDER[0], SHOULDER[1], -zs, 0.0, 12)
        + [cylinder_hull(rb, -BODY[1], -zs)]
        + [
            cylinder_hull(BOOT[0], -BODY[1] - 8 * MM, -BODY[1]),
            cylinder_hull(BOOT[1] + 0.6 * MM, -BOOT[2], -BODY[1] - 8 * MM),
        ]
    )
    frame_vis = [
        (merge(metal), NICKEL, "metal"),
        (boot, BOOT_PLASTIC if cable_color is None else cable_color, "plastic"),
    ]

    # ---- the coupling nut: internal thread, a lip behind it, round and knurled outside
    t0, t1 = NUT_THREAD
    nut_mesh = threads.round_nut(PROFILE, t0, t1, NUT_RADIUS, nut_clearance, knurl=36)
    lip = ring(NUT_LIP, NUT_RADIUS, NUT_SPAN[0], t0)
    front = ring(PROFILE["d"] / 2 + nut_clearance, NUT_RADIUS, t1, NUT_SPAN[1])
    nut_hulls = threads.segments(PROFILE, t0, t1, nut_clearance, "internal", outer=NUT_RADIUS)
    nut_hulls += sector_hulls(NUT_LIP, NUT_RADIUS, NUT_SPAN[0], t0, 12)
    m, c, inertia_n = props([nut_mesh, lip, front], DENSITY["nut"])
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
    fer, fer_hull = leadin.peg(FERRULE_RADIUS, tip - FERRULE_LENGTH, tip, 24)
    m, c, inertia_f = props([fer], DENSITY["ferrule"])
    ferrule = MovingPart(
        "Ferrule",
        "prismatic",
        [(fer, ZIRCONIA, "plastic")],
        [fer_hull],
        m,
        c,
        inertia_f,
        limits=(-FERRULE_TRAVEL, 0.0),
        stiffness=SPRING_RATE,
        damping=0.2,
        attrs={"filaire:springForceMated": float(spring_force), "filaire:springRate": SPRING_RATE},
    )
    return {"frame": (frame_vis, frame_hulls, mass, com, inertia), "moving": [nut, ferrule]}


def adapter(clearance: float, device_color: str = "#2b2d31") -> dict:
    """The fixed FC adapter in a device face, origin on the barrel's end face, +Z into it:
    {"visuals": [(TriMesh, colour, look)], "hulls": [...], "mass": kg}. clearance: m, radial per
    side of its external thread (6g)."""
    core = PROFILE["d3"] / 2 - clearance - 0.2 * MM  # under the thread pieces
    half, kr, kd = KEYWAY
    # the barrel's wall: a keyway cut in its front at the key's side (+Y), full behind it
    wall = sector_hulls(kr, core, 0.0, BARREL_THREAD, 24)
    wall += sector_hulls(BORE, kr, 0.0, kd, 24, skip=lambda a: abs(a) < half)
    mouth = min(lead.size for lead in leadin.of(wall, 0.0, "mouth"))
    barrel = threads.threaded_tube(
        PROFILE, 0.0, BARREL_THREAD, BORE, clearance, lead=(mouth, leadin.SLOPE * mouth)
    )
    collar = _annulus(SLEEVE[0], BORE)
    entry = leadin.leads(collar, OPTICAL_PLANE - SLEEVE[1], g2.Polygon(collar.exterior))
    sleeve = leadin.mesh(collar, OPTICAL_PLANE, SLEEVE[1], entry)
    fl, ft = FLANGE
    flange = box(-fl / 2, fl / 2, -fl / 2, fl / 2, BARREL_THREAD, BARREL_THREAD + ft)
    dev_side, dev_depth = DEVICE
    z_dev = BARREL_THREAD + ft
    device = box(-dev_side / 2, dev_side / 2, -dev_side / 2, dev_side / 2, z_dev, z_dev + dev_depth)
    other = ring(0.0, FERRULE_RADIUS, OPTICAL_PLANE, OPTICAL_PLANE + FERRULE_LENGTH / 2)
    hulls = threads.segments(PROFILE, 0.0, BARREL_THREAD, clearance, "external")
    hulls += leadin.guide(wall, 0.0, "mouth")
    hulls += sector_hulls(BORE, kr, kd, BARREL_THREAD, 24)
    hulls += leadin.guide(sector_hulls(SLEEVE[0], BORE, SLEEVE[1], OPTICAL_PLANE, 24), SLEEVE[1], "mouth")
    # the flange as a ring around the bore (the ferrule passes through it), the device face behind
    hulls += sector_hulls(BORE, fl / 2, BARREL_THREAD, BARREL_THREAD + ft, 24)
    hulls += [
        device.points,
        cylinder_hull(FERRULE_RADIUS, OPTICAL_PLANE, OPTICAL_PLANE + FERRULE_LENGTH / 2, 24),
    ]
    visuals = [
        (merge([barrel, sleeve, flange]), NICKEL, "metal"),
        (device, device_color, "plastic"),
        (other, ZIRCONIA, "plastic"),
    ]
    mass = mass_properties(merge([barrel, sleeve, flange]), DENSITY["adapter"])["mass"]
    return {"visuals": visuals, "hulls": hulls, "mass": mass}
