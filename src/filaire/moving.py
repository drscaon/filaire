"""Parts that move on a connector: the moving part's description, and the simple meshes and convex
pieces the articulated connectors (fc.py, lc.py) are made of. Lengths in metres."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from .mesh3d import TriMesh, mass_properties, merge


@dataclass
class MovingPart:
    """A part of a connector end that moves on its own joint, in the end's frame at rest."""

    name: str  # prim name: Nut, Ferrule, Latch
    joint: str  # revolute | prismatic, about or along `axis` of the end's frame, through `anchor`
    visuals: list  # [(TriMesh, colour, look)]
    hulls: list
    mass: float
    com: np.ndarray
    inertia: np.ndarray
    limits: tuple | None = None  # (lower, upper): m (prismatic) or rad (revolute), None: free
    stiffness: float = 0.0  # N/m (prismatic) or N m/rad (revolute) towards the rest position
    damping: float = 0.0  # N s/m or N m s/rad
    friction: float = 0.0  # N or N m: dry friction of the joint (a nut on its body)
    attrs: dict = field(default_factory=dict)  # filaire:* attributes of its joint
    axis: str = "Z"  # X, Y or Z of the end's frame
    anchor: tuple = (0.0, 0.0, 0.0)  # a point of the joint's axis, m, in the end's frame


def ring(r0: float, r1: float, z0: float, z1: float, n: int = 48) -> TriMesh:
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


def cone(r0: float, r1: float, z0: float, z1: float, n: int = 48) -> TriMesh:
    """A closed frustum: radius r0 at z0, r1 at z1."""
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    P = np.vstack([np.c_[r * np.cos(th), r * np.sin(th), np.full(n, z)] for r, z in ((r0, z0), (r1, z1))])
    P = np.vstack([P, [[0, 0, z0], [0, 0, z1]]])
    F = []
    for i in range(n):
        j = (i + 1) % n
        F += [[i, j, n + j], [i, n + j, n + i], [2 * n, j, i], [2 * n + 1, n + i, n + j]]
    return TriMesh(P, np.array(F, dtype=np.int64))


def box(x0, x1, y0, y1, z0, z1) -> TriMesh:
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


def pocketed_box(x0, x1, y0, y1, z0, z1, half_width, depth, pz0, pz1) -> list[TriMesh]:
    """A box with a pocket in its top face (+Y), in convex boxes: centred on x = 0, `half_width` to
    each side, `depth` deep, from z = pz0 to pz1. It is the room a latch's tail is pressed into."""
    yp = y1 - depth
    out = [
        box(x0, x1, y0, yp, z0, z1),
        box(x0, -half_width, yp, y1, z0, z1),
        box(half_width, x1, yp, y1, z0, z1),
    ]
    if pz0 > z0:
        out.append(box(-half_width, half_width, yp, y1, z0, pz0))
    if pz1 < z1:
        out.append(box(-half_width, half_width, yp, y1, pz1, z1))
    return out


def cylinder_hull(r: float, z0: float, z1: float, n: int = 16) -> np.ndarray:
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.array([[r * math.cos(t), r * math.sin(t), z] for z in (z0, z1) for t in th])


def sector_hulls(r0: float, r1: float, z0: float, z1: float, n: int = 24, skip=None) -> list:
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


def props(meshes: list, density: float):
    mp = mass_properties(merge(meshes), density)
    return mp["mass"], mp["com"], mp["inertia"]


def shift(inertia: np.ndarray, mass: float, d: np.ndarray) -> np.ndarray:
    """Parallel axis: the inertia about a point at -d from the centre of mass."""
    d = np.asarray(d, float)
    return inertia + mass * (np.dot(d, d) * np.eye(3) - np.outer(d, d))
