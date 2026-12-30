"""Lead-ins: the bevelled edges that guide a plug into its receptacle.

A connector's front edges are never sharp. The plug's tip, the mouth it goes into, the tongue and
the pins inside are bevelled, so a hand, or a robot, may be a few tenths of a millimetre or a degree
off: the plug finds its way in. With square edges it stops on the receptacle's face, 0.05 mm off.

A front face is a plane region (the plug's section at its tip, the receptacle's solid at its mouth).
Each of its pieces is bevelled along the rings that guide: all of a plug's, a tongue's or a pin's; of
a receptacle's wall, those around its cavities and not the outline of the device. The bevel only
takes matter away: what fitted still fits, and what did not still stops, a little deeper.

SIZE and SLOPE are estimates (sources.py, `lead_in`). A thin or short part takes less: SHARE of what
would leave it an edge. The slope is also what PhysX needs: it keeps a contact for a tenth of a
millimetre after the parts have moved on, and at 45 degrees that held a plug at the end of the bevel.

Lengths in the unit of the regions; Filaire builds its parts in metres.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import shapely
from scipy.spatial import ConvexHull
from shapely.geometry import Polygon

from . import geometry2d as g2
from .mesh3d import TriMesh

SIZE = 0.5e-3  # m, how wide at most
SLOPE = 2.0  # how much deeper than wide: 27 degrees from the axis
SHARE = 0.7  # of the bevel that would sharpen the thinnest wall
SHARP = 0.85  # the cosine of the turn, 32 degrees, from which a corner is one: less is a curve
_NM = 1e-9  # two points closer than that are one


@dataclass(frozen=True, eq=False)
class Lead:
    """The lead-in of one piece of a front face."""

    face: Polygon  # the piece, up to its edges
    flat: Polygon  # what the bevel leaves of it in the front plane
    size: float
    edges: tuple  # of the outlines that are bevelled: starts, directions, lengths, edges before and after
    cuts: tuple  # where its convex pieces must end, from its sharp inner corners

    def drop(self, points) -> np.ndarray:
        """How far behind the front plane the bevelled face is at these points (n, 2)."""
        h = np.maximum(self.size - _away(np.asarray(points, float), *self.edges), 0.0)
        return SLOPE * np.where(h < _NM, 0.0, h)


def _edges(rings) -> tuple:
    starts, along, before, after, n = [], [], [], [], 0
    for ring in rings:
        corners = np.asarray(ring.coords)[:-1]
        k = np.arange(len(corners))
        starts.append(corners)
        along.append(np.roll(corners, -1, axis=0) - corners)
        before.append(n + np.roll(k, 1))
        after.append(n + np.roll(k, -1))
        n += len(corners)
    along = np.vstack(along)
    length = np.linalg.norm(along, axis=1)
    return np.vstack(starts), along / length[:, None], length, np.concatenate(before), np.concatenate(after)


def _away(points, starts, along, length, before, after) -> np.ndarray:
    """How far points are from the outlines, their edges prolonged at a corner: the plane of a bevel
    goes straight on to meet its neighbour's."""
    rel = points[:, None] - starts[None]
    t = (rel * along).sum(axis=2)
    line = np.abs(rel[..., 0] * along[:, 1] - rel[..., 1] * along[:, 0])  # to each edge's line
    k = np.hypot(line, t - np.clip(t, 0.0, length)).argmin(axis=1)
    p = np.arange(len(points))
    other = np.where(t[p, k] <= 0.0, before[k], np.where(t[p, k] >= length[k], after[k], k))
    return np.maximum(line[p, k], line[p, other])


def _flat(face: Polygon, rim: bool, size: float):
    """The face less a strip `size` wide along its rings; `rim`: along the outer one too."""
    inside = Polygon(face.exterior)
    if rim:
        inside = inside.buffer(-size, join_style="mitre")
    for ring in face.interiors:
        inside = inside.difference(Polygon(ring).buffer(size, join_style="mitre"))
    return inside


def _whole(face: Polygon, rim: bool, size: float) -> bool:
    """Whether the strip leaves enough of the face: one piece around the same holes, or for a
    receptacle's wall half of its outline (where a keyway thins it, its front is a little lower)."""
    flat = _flat(face, rim, size)
    if not rim:
        return flat.buffer(_NM).intersection(face.exterior).length > face.exterior.length / 2
    flat = g2.polygons(flat)
    return len(flat) == 1 and len(flat[0].interiors) == len(face.interiors)


def _size(face: Polygon, rim: bool, length: float) -> float:
    most = min(SIZE / SHARE, length / SLOPE)
    if _whole(face, rim, most):
        return SHARE * most
    low, high = 0.0, most
    for _ in range(20):
        middle = (low + high) / 2
        low, high = (middle, high) if _whole(face, rim, middle) else (low, middle)
    return SHARE * low


def leads(region, length: float, outline=None) -> tuple[Lead, ...]:
    """The lead-ins of the front face of a part `length` long, one per piece. `outline`: a
    receptacle's, whose own edge does not guide (its corners stay square)."""
    out = []
    for face in g2.polygons(region):
        rim = outline is None or face.exterior.distance(outline.exterior) > _NM
        if not rim and not face.interiors:
            continue
        size = _size(face, rim, length)
        rings = [*([face.exterior] if rim else []), *face.interiors]
        out.append(Lead(face, _flat(face, rim, size), size, _edges(rings), tuple(_cuts(face, rim))))
    return tuple(out)


def _cuts(face: Polygon, rim: bool) -> list:
    """Lines from a face's sharp inner corners, along their bisectors, to its other side. Cut there,
    the convex pieces have one bevel each; a piece across a corner would fill it."""
    out = []
    for ring in [*([face.exterior] if rim else []), *face.interiors]:
        corners = np.asarray(ring.coords)[:-1]  # the face on the left
        way = np.roll(corners, -1, axis=0) - corners
        way /= np.linalg.norm(way, axis=1)[:, None]
        for corner, u, w in zip(corners, np.roll(way, 1, axis=0), way, strict=True):
            if u[0] * w[1] - u[1] * w[0] >= 0 or u @ w > SHARP:
                continue
            towards = (u - w) / np.linalg.norm(u - w)
            far = shapely.LineString([corner, corner + towards * 2 * shapely.length(face.exterior)])
            inside = [g for g in shapely.get_parts(far.intersection(face)) if g.length > _NM]
            reach = min(inside, key=lambda g: g.distance(shapely.Point(corner))).length
            # a little longer at both ends, for the cut to go through
            ends = corner - 100 * _NM * towards, corner + (reach + 100 * _NM) * towards
            out.append(shapely.LineString(ends))
    return out


def _cut(piece: Polygon, cuts) -> list[Polygon]:
    lines = [c for c in cuts if c.intersects(piece)]
    if not lines:
        return [piece]
    faces = shapely.get_parts(shapely.polygonize([shapely.union_all([piece.boundary, *lines])]))
    inside = [f for f in faces if f.area > 1e-14 and piece.distance(f.representative_point()) < _NM]
    return g2.polygons(shapely.MultiPolygon(inside))


def split(region, found) -> list[Polygon]:
    """The convex pieces of a front face, each with a bevel of its own."""
    out = []
    for piece in g2.polygons(region):
        lead = _lead_of(piece, found)
        out += [q for f in _cut(piece, lead.cuts if lead else ()) for q in g2.convex_parts(f)]
    return out


def _lead_of(piece: Polygon, found) -> Lead | None:
    """The lead-in of the face a piece belongs to."""
    inside = piece.representative_point()
    return next((lead for lead in found if lead.face.distance(inside) < _NM), None)


def prism(piece: Polygon, back: float, front: float, found) -> np.ndarray:
    """The corners of a convex piece of a front face, extruded from `back` to `front` and bevelled."""
    corners = np.asarray(piece.exterior.coords)[:-1]
    lead = _lead_of(piece, found)
    if lead is None:
        flat, drop = np.zeros((0, 2)), np.zeros(len(corners))
    else:
        left = [np.asarray(p.exterior.coords)[:-1] for p in g2.polygons(piece.intersection(lead.flat))]
        flat, drop = np.vstack([np.zeros((0, 2)), *left]), lead.drop(corners)
    behind = np.sign(back - front)
    points = np.vstack(
        [
            np.c_[corners, np.full(len(corners), back)],
            np.c_[corners, front + behind * drop],
            np.c_[flat, np.full(len(flat), front)],
        ]
    )
    points = points[np.sort(np.unique(np.round(points / _NM), axis=0, return_index=True)[1])]
    return points[np.sort(ConvexHull(points).vertices)]


def mesh(region, back: float, front: float, found) -> TriMesh:
    """The closed mesh of a front face, or of a part of one, extruded from `back` to `front` and bevelled."""
    points: list = []
    faces: list = []

    def face(*corners) -> None:
        faces.append(tuple(range(len(points), len(points) + 3)))
        points.extend(corners if front > back else (corners[0], corners[2], corners[1]))

    behind = np.sign(back - front)
    for piece in g2.polygons(region):
        lead = _lead_of(piece, found)
        halves = [piece] if lead is None else [piece.difference(lead.flat), piece.intersection(lead.flat)]
        edges: dict = {}
        for sloped, half in zip((lead is not None, False), halves, strict=False):
            corners = [t for polygon in g2.polygons(half) for t in g2.triangles(polygon)]
            if not corners:
                continue
            corners = np.asarray(corners)  # (triangles, 3, 2)
            drop = lead.drop(corners.reshape(-1, 2)) if sloped else np.zeros(3 * len(corners))
            tops = np.dstack([corners, front + behind * drop.reshape(-1, 3)])
            lows = np.dstack([corners, np.full(corners.shape[:2], back)])
            keys = np.round(corners / _NM).astype(np.int64)
            for top, low, key in zip(tops, lows, keys.tolist(), strict=True):
                face(*top)
                face(low[0], low[2], low[1])
                key = [tuple(k) for k in key]
                for i, j in ((0, 1), (1, 2), (2, 0)):
                    edges[key[i], key[j]] = (low[i], low[j], top[i], top[j])
        for (a, b), (p, q, r, s) in edges.items():
            if (b, a) not in edges:  # an edge of the piece: its wall
                face(p, q, s)
                face(p, s, r)
    return TriMesh(np.asarray(points, float).reshape(-1, 3), np.asarray(faces, np.int64).reshape(-1, 3))


def _fronts(pieces: list, front: float, side: str) -> dict:
    """{index: (front face, back)} of the pieces that end at `front`."""
    out = {}
    for i, points in enumerate(pieces):
        points = np.asarray(points, float)
        low, high = points[:, 2].min(), points[:, 2].max()
        at, back = (high, low) if side == "tip" else (low, high)
        if abs(at - front) < _NM:
            face = points[np.abs(points[:, 2] - front) < _NM][:, :2]
            out[i] = shapely.MultiPoint(face).convex_hull, float(back)
    return out


def of(pieces: list, front: float, side: str) -> tuple[Lead, ...]:
    """The lead-ins of convex pieces extruded along z, on the front face they share at `front`.

    `side`: "tip", what enters (its front is towards +Z); "mouth", the wall around a cavity, whose
    outline does not guide; "tongue", what stands inside a cavity (their fronts are towards -Z)."""
    fronts = _fronts(pieces, front, side).values()
    region = shapely.union_all([face for face, _ in fronts], grid_size=_NM)
    length = min(abs(front - back) for _, back in fronts)
    outline = Polygon(max(g2.polygons(region), key=lambda p: p.area).exterior) if side == "mouth" else None
    return leads(region, length, outline)


def guide(pieces: list, front: float, side: str) -> list:
    """The pieces with that front face bevelled (`of`), the others as they are."""
    found, fronts = of(pieces, front, side), _fronts(pieces, front, side)
    cuts = [c for lead in found for c in lead.cuts]
    out = []
    for i, points in enumerate(pieces):
        if i not in fronts:
            out.append(np.asarray(points, float))
            continue
        face, back = fronts[i]
        out += [prism(f, back, front, found) for f in _cut(g2.orient(face, 1.0), cuts)]
    return out


def peg(radius: float, back: float, front: float, corners: int) -> tuple[TriMesh, np.ndarray]:
    """A round pin with its front edge bevelled, a ferrule: its mesh, and its hull of `corners` sides."""
    size = min(SIZE, 0.4 * radius)

    def around(n: int) -> tuple:
        circle = np.exp(2j * np.pi * np.arange(n) / n)
        circle = np.c_[circle.real, circle.imag]
        behind = np.sign(back - front)
        rings = ((radius, back), (radius, front + behind * SLOPE * size), (radius - size, front))
        return [np.c_[r * circle, np.full(n, z)] for r, z in rings]

    n = 48
    points = np.vstack([*around(n), [[0, 0, back], [0, 0, front]]])
    faces = []
    for i in range(n):
        j = (i + 1) % n
        for low in (0, n):
            faces += [(low + i, low + j, low + n + j), (low + i, low + n + j, low + n + i)]
        faces += [(3 * n, j, i), (3 * n + 1, 2 * n + i, 2 * n + j)]
    faces = np.asarray(faces, np.int64)
    return TriMesh(points, faces if front > back else faces[:, ::-1]), np.vstack(around(corners))
