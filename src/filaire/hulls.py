"""Convex hull colliders as PhysX keeps them: in millimetres, with at most 64 vertices.

PhysX is the engine of Isaac Sim and of Isaac Lab's PhysX backend. It computes a hull from a mesh's own
points and puts the mesh's scale on it afterwards. To a small part written in metres it does three things
(read in the source of the SDK and of NVIDIA's importer, github.com/NVIDIA-Omniverse/PhysX, and measured
in the SDK: docs/trials/physx-sdk-cpu.md in the primvaria repository):

* a point that stands out of the hull by less than 0.0007 of its unit is dropped, and a wall thinner than
  that is thickened to it (`PxCookingParams::planeTolerance`). In metres that is 0.7 mm: more than an M8
  thread is deep;
* a hull whose three extents are at most half of 0.001 of its unit is replaced by a cube of 0.001: in
  metres, a grain of sand becomes a cube of 1 mm;
* a hull of more than 64 vertices is replaced by a shape around it: a round peg no longer enters its hole.
  On a GPU, so is one with a face of more than 32 vertices.

So a PhysX layer gives a hull its points in millimetres, under a scale of 0.001: the same shape in the
world. From one with too many vertices it keeps 64 of them, chosen to change the shape least: the hull is
then a little smaller, never larger.

The same file in Granulaire, Filaire and Quincaillerie.
"""

from __future__ import annotations

import numpy as np
from pxr import Gf, Usd, UsdGeom, UsdPhysics, Vt
from scipy.spatial import ConvexHull

MILLIMETRE = 0.001  # the scale the points are written under
DIGITS = 5  # of a millimetre: 0.01 µm
VERTICES = 64  # the most PhysX keeps in a hull
FACE_VERTICES = 32  # and in one of its faces, on a GPU


def is_hull(prim) -> bool:
    return (
        prim.IsA(UsdGeom.Mesh)
        and prim.HasAPI(UsdPhysics.CollisionAPI)
        and UsdPhysics.MeshCollisionAPI(prim).GetApproximationAttr().Get() == UsdPhysics.Tokens.convexHull
    )


def _fits(points) -> bool:
    """Whether PhysX keeps the hull of these points: 64 vertices, 32 in a face."""
    if len(points) <= FACE_VERTICES:
        return True
    hull = ConvexHull(points)
    faces: dict[tuple, set] = {}
    for plane, corners in zip(hull.equations, hull.simplices, strict=True):
        faces.setdefault(tuple(np.round(plane, 5) + 0.0), set()).update(corners)
    return len(hull.vertices) <= VERTICES and max(map(len, faces.values())) <= FACE_VERTICES


def _nearest(points, count: int):
    """`count` of the points, whose hull is close to the hull of all: each time the farthest outside."""
    kept = [int(np.argmax(np.linalg.norm(points - points.mean(0), axis=1)))]
    while len(kept) < 4:  # a first tetrahedron, as large as it comes
        a = points[kept]
        if len(kept) == 1:
            away = np.linalg.norm(points - a[0], axis=1)
        elif len(kept) == 2:
            away = np.linalg.norm(np.cross(points - a[0], a[1] - a[0]), axis=1)
        else:
            away = np.abs((points - a[0]) @ np.cross(a[1] - a[0], a[2] - a[0]))
        kept.append(int(np.argmax(away)))
    while len(kept) < count:
        planes = ConvexHull(points[kept]).equations
        away = (points @ planes[:, :3].T + planes[:, 3]).max(1)
        kept.append(int(np.argmax(away)))
        if away[kept[-1]] < 1e-6 * np.ptp(points):
            return points[kept[:-1]]
    return points[kept]


def _faces(points) -> list[int]:
    """The triangles of a hull, their corners counterclockwise from outside."""
    hull, out = ConvexHull(points), []
    for (a, b, c), plane in zip(hull.simplices, hull.equations, strict=True):
        turn = np.cross(points[b] - points[a], points[c] - points[a]) @ plane[:3]
        out += [int(a), int(b), int(c)] if turn > 0 else [int(a), int(c), int(b)]
    return out


def write(prim) -> None:
    """Give a hull collider the points PhysX keeps, at the current edit target."""
    mesh = UsdGeom.Mesh(prim)
    points = np.round(np.asarray(mesh.GetPointsAttr().Get(), float) / MILLIMETRE, DIGITS)
    if not _fits(points):
        count, corners = VERTICES, points[ConvexHull(points).vertices]
        points = _nearest(corners, count)
        while not _fits(points):
            count -= 2
            points = _nearest(corners, count)
        faces = _faces(points)
        mesh.GetFaceVertexIndicesAttr().Set(Vt.IntArray(faces))
        mesh.GetFaceVertexCountsAttr().Set(Vt.IntArray([3] * (len(faces) // 3)))
    points = points.astype(np.float32)
    mesh.GetPointsAttr().Set(Vt.Vec3fArray.FromNumpy(points))
    mesh.GetExtentAttr().Set(Vt.Vec3fArray.FromNumpy(np.array([points.min(0), points.max(0)])))
    mesh.AddScaleOp().Set(Gf.Vec3f(MILLIMETRE))


def problem(prim) -> str | None:
    """What is wrong with a hull collider of a PhysX layer, or None: its points must be the file's (some of
    them where PhysX keeps no more) in millimetres, under the scale that brings them back."""
    specs = prim.GetAttribute("points").GetPropertyStack(Usd.TimeCode.Default())
    ours, files = (np.asarray(s.default, float) for s in (specs[0], specs[-1]))
    order = prim.GetAttribute("xformOpOrder").Get() or []
    scale = prim.GetAttribute("xformOp:scale")
    if len(specs) < 2 or not scale or scale.Get() != Gf.Vec3f(MILLIMETRE) or order[-1] != "xformOp:scale":
        return "its hull is not in millimetres under a scale of 0.001"
    if not _fits(ours):
        return f"its hull has more than {VERTICES} vertices, or a face more than {FACE_VERTICES}"
    ours, files = np.round(ours, 3), np.round(files / MILLIMETRE, 3)
    if len(ours) == len(files):
        same = bool(np.allclose(ours, files, rtol=0, atol=2e-3))
    else:
        distance = np.linalg.norm(files[None] - ours[:, None], axis=2).min(1)
        same = bool(distance.max() <= 2e-3)
    return None if same else "its hull is not the file's"
