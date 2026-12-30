"""Metric threads (ISO 68-1 basic profile) for threaded connectors, in NumPy, without a CAD kernel.

The same geometry as Quincaillerie's threads (primvaria suite), reduced to what a connector needs:
an external thread on a tube (an FC adapter's barrel) and an internal thread in a round nut (an FC
plug's coupling nut). Lengths in metres; right-hand threads: a point of the helix rises
z = P theta / (2 pi). The visual meshes carry the real profile; the collision geometry is a set of
convex pieces (`segments`), one per 10 degrees of helix, which is what lets a nut screw on in
engines that only collide convex shapes.

Fit: the clearance is radial, per side and per part, drawn in the band of the usual commercial fit,
a 6g external thread in a 6H internal one (ISO 965-1). Its limits come from the public formulas of
that standard (also printed in engineering handbooks), computed here rather than copied from its
tables.
"""

from __future__ import annotations

import math

import numpy as np

from .mesh3d import TriMesh

# The collision pieces need some room to slide: no part is generated tighter than this (m on the
# radius, per part). A real 6H nut may have no play of its own at all.
SIM_FLOOR = 0.015e-3
DIAMETER_STEPS = ((0.99, 1.4), (1.4, 2.8), (2.8, 5.6), (5.6, 11.2), (11.2, 22.4), (22.4, 45.0))


def iso_profile(d: float, P: float) -> dict:
    """Basic ISO 68-1 dimensions of an M d x P thread (m)."""
    return dict(
        d=d,
        P=P,
        H=math.sqrt(3) / 2 * P,
        d2=d - 0.649519 * P,  # pitch diameter
        d1=d - 1.082532 * P,  # basic minor diameter (internal thread)
        d3=d - 1.226869 * P,  # minor diameter of the external thread (ISO 965, rounded root)
    )


def _step_mean(d_mm: float) -> float:
    for lo, hi in DIAMETER_STEPS:
        if lo < d_mm <= hi:
            return math.sqrt(lo * hi)
    raise ValueError(f"no tolerance step for a diameter of {d_mm} mm")


def clearance_range(kind: str, P: float, d: float) -> tuple[float, float]:
    """Radial clearance per side (m) of a part in its fit class: 6g for an external thread
    ('external'), 6H for an internal one ('internal'). ISO 965-1: position g sits (15 + 11 P) um
    below the basic profile on the diameter, H on it; grade 6 pitch-diameter band
    Td2 = 90 P^0.4 d^0.1 um (external), TD2 = 1.32 Td2 (internal), d the geometric mean of the
    diameter step, P and d in mm. A pitch diameter off by x moves each flank by x / 2 on the radius."""
    p_mm, d_mm = P * 1e3, d * 1e3
    td2 = 90.0 * p_mm**0.4 * _step_mean(d_mm) ** 0.1
    if kind == "external":
        lo, hi = (15.0 + 11.0 * p_mm) / 2, (15.0 + 11.0 * p_mm + td2) / 2
    elif kind == "internal":
        lo, hi = 0.0, 1.32 * td2 / 2
    else:
        raise ValueError(f"unknown thread kind {kind!r}")
    return max(lo * 1e-6, SIM_FLOOR), max(hi * 1e-6, SIM_FLOOR)


def draw_clearance(kind: str, P: float, d: float, u: float) -> float:
    """A clearance in the fit class band, u in [0, 1]."""
    lo, hi = clearance_range(kind, P, d)
    return lo + u * (hi - lo)


def _flank(depth: float) -> float:
    return depth * math.tan(math.radians(30))  # axial run of a flank (60 degree thread)


def ext_radius(u, prof: dict, clearance: float):
    """Radius of the external thread surface at axial phase u (crest centred at u = 0)."""
    P = prof["P"]
    R, r = prof["d"] / 2 - clearance, prof["d3"] / 2 - clearance
    fl, crest = _flank(R - r), P / 8
    s = (np.asarray(u) % 1.0) * P
    a = np.abs(np.where(s > P / 2, s - P, s))
    return np.where(a <= crest / 2, R, np.where(a <= crest / 2 + fl, R - (a - crest / 2) / fl * (R - r), r))


def int_radius(u, prof: dict, clearance: float):
    """Radius of the internal thread surface at axial phase u (groove centred at u = 0)."""
    P = prof["P"]
    R, r = prof["d"] / 2 + clearance, prof["d1"] / 2 + clearance
    fl, root = _flank(R - r), P / 8
    s = (np.asarray(u) % 1.0) * P
    a = np.abs(np.where(s > P / 2, s - P, s))
    return np.where(a <= root / 2, R, np.where(a <= root / 2 + fl, R - (a - root / 2) / fl * (R - r), r))


def _grid(z0: float, z1: float, P: float, nt: int, per_pitch: int):
    nz = int(math.ceil((z1 - z0) / P * per_pitch)) + 1
    th = np.linspace(0, 2 * np.pi, nt, endpoint=False)
    T, Z = np.meshgrid(th, np.linspace(z0, z1, nz), indexing="ij")
    return th, T, Z, nz


def _ring_faces(nt: int, nz: int, inward: bool, offset: int = 0) -> list:
    F = []
    for i in range(nt):
        j = (i + 1) % nt
        for k in range(nz - 1):
            a, b, c, d = (offset + x for x in (i * nz + k, j * nz + k, j * nz + k + 1, i * nz + k + 1))
            F += [[a, c, b], [a, d, c]] if inward else [[a, b, c], [a, c, d]]
    return F


def threaded_tube(
    prof: dict, z0: float, z1: float, bore: float, clearance: float, nt: int = 72, lead: tuple = (0.0, 1.0)
) -> TriMesh:
    """Closed mesh of a tube with an external thread from z0 to z1 and a plain bore (radius, m), its
    edge at z0 bevelled by `lead` (m: width, depth)."""
    th, T, Z, nz = _grid(z0, z1, prof["P"], nt, 24)
    R = ext_radius((Z - z0) / prof["P"] - T / (2 * np.pi), prof, clearance)
    # the thread runs out to the minor diameter over one pitch at both ends
    run = np.clip(np.minimum(Z - z0, z1 - Z) / prof["P"], 0, 1)
    R = np.minimum(R, prof["d3"] / 2 - clearance + (prof["d"] - prof["d3"]) / 2 * run)
    outer = np.stack([R * np.cos(T), R * np.sin(T), Z], -1).reshape(-1, 3)
    B = bore + np.clip(lead[0] * (1 - (Z - z0) / lead[1]), 0.0, None)
    inner = np.stack([B * np.cos(T), B * np.sin(T), Z], -1).reshape(-1, 3)
    n = len(outer)
    F = _ring_faces(nt, nz, False) + _ring_faces(nt, nz, True, n)
    for i in range(nt):
        j = (i + 1) % nt
        b0, b1, t0, t1 = i * nz, j * nz, i * nz + nz - 1, j * nz + nz - 1
        F += [[b0, n + b1, b1], [b0, n + b0, n + b1]]  # bottom ring
        F += [[t0, t1, n + t1], [t0, n + t1, n + t0]]  # top ring
    return TriMesh(np.vstack([outer, inner]), np.array(F, dtype=np.int64))


def round_nut(
    prof: dict, z0: float, z1: float, outer: float, clearance: float, nt: int = 72, knurl: int = 0
) -> TriMesh:
    """Closed mesh of a round nut (outer radius, m) with an internal thread from z0 to z1; knurl:
    the number of straight ridges cut in its outside (0 for a plain cylinder)."""
    th, T, Z, nz = _grid(z0, z1, prof["P"], nt, 24)
    Ri = int_radius((Z - z0) / prof["P"] - T / (2 * np.pi), prof, clearance)
    inner = np.stack([Ri * np.cos(T), Ri * np.sin(T), Z], -1).reshape(-1, 3)
    Ro = outer - (0.12e-3 * (np.cos(knurl * th) < 0) if knurl else 0.0)
    Ro = np.broadcast_to(np.asarray(Ro, float), th.shape)
    outer_pts = np.stack(
        [np.repeat((Ro * np.cos(th))[:, None], nz, 1), np.repeat((Ro * np.sin(th))[:, None], nz, 1), Z], -1
    ).reshape(-1, 3)
    n = len(inner)
    F = _ring_faces(nt, nz, True) + _ring_faces(nt, nz, False, n)
    for i in range(nt):
        j = (i + 1) % nt
        b0, b1, t0, t1 = i * nz, j * nz, i * nz + nz - 1, j * nz + nz - 1
        F += [[b0, b1, n + b1], [b0, n + b1, n + b0]]
        F += [[t0, n + t1, t1], [t0, n + t0, n + t1]]
    return TriMesh(np.vstack([inner, outer_pts]), np.array(F, dtype=np.int64))


def segments(
    prof: dict,
    z0: float,
    z1: float,
    clearance: float,
    kind: str,
    seg_deg: float = 10.0,
    outer: float | None = None,
) -> list:
    """Convex pieces approximating a thread between z0 and z1, for engines that collide convex shapes.

    kind 'external': the helical ridges only (the core is the caller's); kind 'internal': the inward
    ridges and the ring sectors around them up to the outer radius (m). Each piece is a point array
    whose convex hull is the piece; pieces that would leave [z0, z1] are dropped, not clipped
    (clipping a slanted flank fattens the hull into the mating thread)."""
    P = prof["P"]
    nseg = int(round(360 / seg_deg))
    dth = 2 * np.pi / nseg
    if kind == "external":
        R, r = prof["d"] / 2 - clearance, prof["d3"] / 2 - clearance
        fl, crest = _flank(R - r), P / 8
        sec = [(r - 0.2e-3, -(crest / 2 + fl)), (r - 0.2e-3, crest / 2 + fl), (R, crest / 2), (R, -crest / 2)]
        off = 0.0
    elif kind == "internal":
        R, r = prof["d"] / 2 + clearance, prof["d1"] / 2 + clearance
        fl, root = _flank(R - r), P / 8
        half = P / 2 - root / 2 - fl  # half the crest flat of the internal ridge
        sec = [(R + 0.2e-3, -(half + fl)), (R + 0.2e-3, half + fl), (r, half), (r, -half)]
        off = P / 2
    else:
        raise ValueError(f"unknown thread kind {kind!r}")
    pieces = []
    for n in range(int(math.floor((z0 - P) / P)) - 1, int(math.ceil(z1 / P)) + 1):
        for s in range(nseg):
            pts = []
            for t in np.linspace(s * dth, (s + 1) * dth, 3):
                zc = P * t / (2 * np.pi) + n * P + off + z0
                pts += [[rr * math.cos(t), rr * math.sin(t), zc + dz] for rr, dz in sec]
            pts = np.array(pts)
            if pts[:, 2].min() >= z0 and pts[:, 2].max() <= z1:
                pieces.append(pts)
    if kind == "internal":
        Rin = prof["d"] / 2 + clearance
        for s in range(nseg):
            ta, tb = s * dth, (s + 1) * dth
            pieces.append(
                np.array(
                    [
                        [rr * math.cos(t), rr * math.sin(t), z]
                        for t in (ta, tb)
                        for rr in (Rin, outer)
                        for z in (z0, z1)
                    ]
                )
            )
    return pieces
