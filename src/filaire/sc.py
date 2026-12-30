"""The SC connector (IEC 61754-4) with its moving parts articulated: a push-pull plug and an adapter
whose latch arms move.

An SC plug has two housings: the inner one holds the ferrule and is what the cable holds; the outer
one, the grip, slides on it over a short travel. Pushed in by the grip, the inner housing's front
spreads the adapter's two latch arms; their hooks drop into recesses on its sides and hold it against
the ferrule's spring. Pulled by the cable, it stays; pulled by the grip, the grip slides back first,
its small bars lift the hooks by their ears, and the plug comes out. So:

- the plug: the inner housing (body, with the boot), the grip (`Grip`, a prismatic joint along +Z
  between two stops, no spring) and the ferrule (`Ferrule`, a prismatic joint whose linear drive is
  its spring);
- the fixed receptacle: the adapter's walls, the stop and the other ferrule (static), and two latch
  arms (`Latch_R`, `Latch_L`), each a revolute joint about Y at its deep end, held in by a torsion
  spring.

Frames as everywhere in Filaire (connectors.py): the mate frame's origin on the adapter's front face
when the plug is latched, +Z the insertion direction. Lengths in metres.

The ferrule (Ø2.5) and its force when mated (7.8 to 11.8 N) are the standard's (sources.py); the
housings, the grip, the latch arms and their springs are approximate (connectors.py).
"""

from __future__ import annotations

import numpy as np

from . import leadin
from .mesh3d import TriMesh, merge
from .moving import MovingPart, box, cone, cylinder_hull, props, ring, shift

MM = 1e-3
SPRING_FORCE = (7.8, 11.8)  # N, ferrule compression force when mated (IEC 61754-4)
FERRULE_RADIUS = 1.25 * MM
# approximate
SPRING_RATE = 10.0 / MM
FERRULE_TRAVEL = 2.0 * MM
FERRULE_LENGTH = 10.0 * MM
IX = IY = 2.7 * MM  # inner housing: half width and half height
RX = 2.2 * MM  # its half width in the recesses
RECESS = (4.0 * MM, 6.0 * MM)  # the recesses (z, mated); their front wall at 6.0 is the catch
FRONT = 8.0 * MM  # the inner housing's front, chamfered on its sides from 7.0
BACK = -12.0 * MM
BOOT = (3.0 * MM, 1.8 * MM, 40.0 * MM)
GX0, GX1, GY = (
    2.75 * MM,
    3.7 * MM,
    4.5 * MM,
)  # grip: side walls from x 2.75 to 3.7, half height 4.5 (7.4 × 9.0)
GRIP_Z = (-8.0 * MM, 6.5 * MM)  # the grip, pushed forward against its front stop
SLOT = (3.0 * MM, 6.5 * MM, 1.9 * MM)  # the slots in its side walls: z from, to (open in front), half width
BARS = (2.85 * MM, 3.45 * MM, 1.25 * MM, 1.85 * MM)  # the bars across each slot's front: x, |y| ranges
KEY = (1.0 * MM, 0.6 * MM)  # the key on the grip's top: half width, height
GRIP_TRAVEL = 1.8 * MM
UNDERCUT = 0.47  # tan 25°: the catch leans so that a pull on the plug draws the hooks in, not out
ROOT = (4.1 * MM, 12.0 * MM)  # each latch arm's hinge: |x|, z
ARM_RATE = 0.25  # N m/rad, each arm's torsion spring
ARM_RANGE = (0.0, 0.3)  # rad, outward positive: resting against its stop, out past release
OPTICAL_PLANE = 10.0 * MM
STOP = 8.6 * MM  # the stop for the inner housing's front (0.6 past mated)
DEPTH = 14.0 * MM
WALL_X = 5.4 * MM  # the adapter's side walls (room for the arms)
DEVICE = (16.0 * MM, 10.0 * MM)
HOUSING_COLOR, GRIP_COLOR, ADAPTER_COLOR, ARM_COLOR, ZIRCONIA = (
    "#1f4fa8",
    "#2a6ebb",
    "#2a6ebb",
    "#e8e4d8",
    "#f2f0ea",
)
DENSITY = {"housing": 1300.0, "ferrule": 6000.0, "adapter": 1300.0}


def _mirror(pts: np.ndarray) -> np.ndarray:
    p = np.array(pts, float)
    p[:, 0] *= -1
    return p


def _prism(xz: list, y0: float, y1: float) -> np.ndarray:
    """Points of a prism: a polygon in (x, z) extruded along y."""
    return np.array([[x, y, z] for y in (y0, y1) for (x, z) in xz])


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


def ferrule_protrusion(force: float) -> float:
    return OPTICAL_PLANE + force / SPRING_RATE


def _grip_pieces() -> list:
    z0, z1 = GRIP_Z
    out = [
        box(-GX1, GX1, IY + 0.05 * MM, GY, z0, z1).points,
        box(-GX1, GX1, -GY, -IY - 0.05 * MM, z0, z1).points,
    ]
    out.append(box(-KEY[0], KEY[0], GY, GY + KEY[1], z0, z1).points)  # the key
    for side in (1, -1):
        pieces = [
            box(GX0, GX1, -IY, -SLOT[2], z0, z1).points,
            box(GX0, GX1, SLOT[2], IY, z0, z1).points,
            box(GX0, GX1, -SLOT[2], SLOT[2], z0, SLOT[0]).points,  # behind the slot
            box(BARS[0], BARS[1], -BARS[3], -BARS[2], SLOT[1], SLOT[1] + 0.5 * MM).points,
            box(BARS[0], BARS[1], BARS[2], BARS[3], SLOT[1], SLOT[1] + 0.5 * MM).points,
        ]
        out += pieces if side > 0 else [_mirror(p) for p in pieces]
    return out


def plug(cable_color: str, spring_force: float) -> dict:
    """The SC plug: {"frame": (visuals, hulls, mass, com, inertia), "moving": [grip, ferrule]}."""
    back = box(-IX, IX, -IY, IY, BACK, RECESS[0])
    recess = box(-RX, RX, -IY, IY, *RECESS)
    # the front: a middle piece, and on each side the catch (its back leaning back toward the
    # outside, UNDERCUT: an undercut pocket) and the chamfer that spreads the hooks on the way in
    zc, c = RECESS[1] - (IX - RX) * UNDERCUT, leadin.SIZE
    zl = FRONT - leadin.SLOPE * c
    middle = _mesh_of(
        np.vstack(
            [
                _prism([(-RX, RECESS[1]), (RX, RECESS[1]), (RX, zl), (-RX, zl)], -IY, IY),
                _prism([(RX, FRONT), (-RX, FRONT)], -IY + c, IY - c),  # its top and bottom edges guide too
            ]
        )
    )
    xl = RX + (IX - RX) * c / (FRONT - 7.0 * MM)
    side = np.vstack(
        [
            _prism([(RX, RECESS[1]), (IX, zc), (IX, 7.0 * MM), (xl, zl), (RX, zl)], -IY, IY),
            _prism([(RX, FRONT)], -IY + c, IY - c),
        ]
    )
    sides = [_mesh_of(side), _mesh_of(_mirror(side))]
    front = merge([middle] + sides)
    boot = cone(BOOT[0], BOOT[1], BACK, -BOOT[2])
    boot = TriMesh(boot.points, boot.faces[:, [0, 2, 1]])
    m_h, c_h, i_h = props([back, recess, middle] + sides, DENSITY["housing"])
    m_b, c_b, i_b = props([boot], DENSITY["housing"])
    mass = m_h + m_b
    com = (m_h * c_h + m_b * c_b) / mass
    inertia = shift(i_h, m_h, c_h - com) + shift(i_b, m_b, c_b - com)
    hulls = [
        back.points,
        recess.points,
        middle.points,
        side,
        _mirror(side),
        cylinder_hull(BOOT[0], BACK - 10 * MM, BACK),
        cylinder_hull(BOOT[1] + 0.4 * MM, -BOOT[2], BACK - 10 * MM),
    ]
    frame_vis = [(merge([back, recess, front]), HOUSING_COLOR, "plastic"), (boot, cable_color, "plastic")]

    gp = leadin.guide(_grip_pieces(), GRIP_Z[1], "tip")
    gm = [_mesh_of(p) for p in gp]
    m, c, i_g = props(gm, DENSITY["housing"])
    grip = MovingPart(
        "Grip",
        "prismatic",
        [(merge(gm), GRIP_COLOR, "plastic")],
        gp,
        m,
        c,
        i_g,
        limits=(-GRIP_TRAVEL, 0.0),
        damping=0.2,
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
    return {"frame": (frame_vis, hulls, mass, com, inertia), "moving": [grip, ferrule]}


def _arm_pieces() -> list:
    """The right arm (+x) at rest, in the adapter's frame: the arm along the wall, its hook (the
    catch, whose back face holds the recess's front wall at z = 6.0, and an entry ramp in front of
    it) and two ears beside the hook."""
    rx, rz = ROOT
    xin, zt = RX + 0.05 * MM, RECESS[1]
    pieces = [
        box(rx - 0.35 * MM, rx, -BARS[3], BARS[3], zt, rz).points,  # the arm
        _prism(
            [
                (xin, zt - (xin - RX) * UNDERCUT),
                (xin + 0.6 * MM, zt - (xin + 0.6 * MM - RX) * UNDERCUT),
                (xin + 0.6 * MM, zt - 1.4 * MM),
                (xin, zt - 1.0 * MM),
            ],
            -1.2 * MM,
            1.2 * MM,
        ),  # the catch: its back parallel to the housing's
        _prism(
            [
                (xin, zt - 1.0 * MM),
                (xin + 0.6 * MM, zt - 1.4 * MM),
                (xin + 1.4 * MM, zt - 2.6 * MM),
                (xin + 1.4 * MM, zt - 1.8 * MM),
            ],
            -1.2 * MM,
            1.2 * MM,
        ),
    ]
    ear = [(2.95 * MM, 5.6 * MM), (3.75 * MM, 4.6 * MM), (3.75 * MM, 6.4 * MM)]  # apex inward
    pieces += [_prism(ear, -BARS[3], -1.3 * MM), _prism(ear, 1.3 * MM, BARS[3])]
    return pieces


def adapter(device_color: str = "#2b2d31") -> dict:
    """The SC adapter in a device face, origin on its front face, +Z into it: {"visuals", "hulls",
    "mass", "moving": [Latch_R, Latch_L]}."""
    w = 1.0 * MM
    static = [
        box(-WALL_X, -KEY[0] - 0.05 * MM, GY + 0.05 * MM, GY + w, 0, DEPTH),  # top, with the keyway
        box(KEY[0] + 0.05 * MM, WALL_X, GY + 0.05 * MM, GY + w, 0, DEPTH),
        box(-KEY[0] - 0.05 * MM, KEY[0] + 0.05 * MM, GY + KEY[1] + 0.05 * MM, GY + w, 0, DEPTH),
        box(-WALL_X, WALL_X, -GY - w, -GY - 0.05 * MM, 0, DEPTH),  # bottom
        box(WALL_X, WALL_X + w, -GY - w, GY + w, 0, DEPTH),  # sides
        box(-WALL_X - w, -WALL_X, -GY - w, GY + w, 0, DEPTH),
    ]
    hole = 1.4 * MM
    for x0, x1, y0, y1 in (
        (-IX, IX, hole, IY),
        (-IX, IX, -IY, -hole),
        (-IX, -hole, -hole, hole),
        (hole, IX, -hole, hole),
    ):
        static.append(box(x0, x1, y0, y1, STOP, DEPTH))
    static = leadin.guide([b.points for b in static], 0.0, "mouth")
    static = [_mesh_of(p) for p in leadin.guide(static, STOP, "mouth")]
    side, depth = DEVICE
    device = box(-side / 2, side / 2, -side / 2, side / 2, DEPTH, DEPTH + depth)
    other = ring(0.0, FERRULE_RADIUS, OPTICAL_PLANE, OPTICAL_PLANE + 3.0 * MM)
    hulls = [b.points for b in static] + [
        device.points,
        cylinder_hull(FERRULE_RADIUS, OPTICAL_PLANE, OPTICAL_PLANE + 3.0 * MM, 24),
    ]
    body = merge(static)
    visuals = [
        (body, ADAPTER_COLOR, "plastic"),
        (device, device_color, "plastic"),
        (other, ZIRCONIA, "plastic"),
    ]
    moving = []
    for name, sgn in (("Latch_R", 1), ("Latch_L", -1)):
        pieces = _arm_pieces() if sgn > 0 else [_mirror(p) for p in _arm_pieces()]
        meshes = [_mesh_of(p) for p in pieces]
        m, c, i_a = props(meshes, DENSITY["adapter"])
        # outward is a turn about -Y for the right arm, +Y for the left one: the range is mirrored
        lo, hi = ARM_RANGE
        moving.append(
            MovingPart(
                name,
                "revolute",
                [(merge(meshes), ARM_COLOR, "plastic")],
                pieces,
                m,
                c,
                i_a,
                limits=(-hi, -lo) if sgn > 0 else (lo, hi),
                stiffness=ARM_RATE,
                damping=1e-4,
                attrs={"filaire:latchRate": ARM_RATE},
                axis="Y",
                anchor=(sgn * ROOT[0], 0.0, ROOT[1]),
            )
        )
    return {
        "visuals": visuals,
        "hulls": hulls,
        "mass": props([body], DENSITY["adapter"])[0],
        "moving": moving,
    }
