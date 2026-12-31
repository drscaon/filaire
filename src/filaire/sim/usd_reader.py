"""Read Filaire's OpenUSD output back into plain data for the simulation checks.

The checks read the files, not the generator's objects, so that what is
tested is what was exported.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics

from ..ground import read_ground

DEG = math.pi / 180


def _rt(prim, cache) -> tuple[np.ndarray, np.ndarray]:
    M = np.asarray(cache.GetLocalToWorldTransform(prim), float)
    return M[:3, :3].T, M[3, :3]  # Gf rows are axes: transpose to columns


def quat_to_matrix(q) -> np.ndarray:
    w, x, y, z = q.GetReal(), *q.GetImaginary()
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    )


@dataclass
class Body:
    name: str
    rotation: np.ndarray  # world, columns = axes
    position: np.ndarray
    mass: float
    com: np.ndarray
    inertia: np.ndarray  # principal moments
    inertia_axes: np.ndarray  # rotation of the principal axes in the body frame
    capsule: tuple | None = None  # (radius, height) along x
    box: tuple | None = None  # (lx, ly, lz)
    hulls: list = field(default_factory=list)  # point arrays in the body frame
    attrs: dict = field(default_factory=dict)
    mate_hulls: list = field(default_factory=list)  # the same hulls in the MateFrame, if the body has one
    moving: list = field(default_factory=list)  # [MovingJoint]: parts on joints of their own (an end's)


@dataclass
class MovingJoint:
    """A part of a connector end on a joint of its own, about or along the end Body's +Z: a coupling
    nut (revolute), a sprung ferrule (prismatic). Its body is placed like the end's Body."""

    body: Body
    kind: str  # revolute | prismatic
    limits: tuple | None  # (lower, upper): m (prismatic) or rad (revolute)
    stiffness: float  # SI: N/m or N m/rad
    damping: float
    attrs: dict = field(default_factory=dict)
    axis: tuple = (0.0, 0.0, 1.0)  # in the end Body's frame
    anchor: tuple = (0.0, 0.0, 0.0)  # a point of the axis, m, in the end Body's frame

    @property
    def friction(self) -> float:
        return float(self.attrs.get("filaire:jointFriction", 0.0))


def _body(prim, cache) -> Body:
    R, t = _rt(prim, cache)
    m = UsdPhysics.MassAPI(prim)
    pa = m.GetPrincipalAxesAttr().Get()
    b = Body(
        name=prim.GetName(),
        rotation=R,
        position=t,
        mass=float(m.GetMassAttr().Get()),
        com=np.asarray(m.GetCenterOfMassAttr().Get(), float),
        inertia=np.asarray(m.GetDiagonalInertiaAttr().Get(), float),
        inertia_axes=quat_to_matrix(pa) if pa is not None else np.eye(3),
    )
    col = prim.GetChild("Collision")
    if col and col.IsA(UsdGeom.Capsule):
        cap = UsdGeom.Capsule(col)
        b.capsule = (float(cap.GetRadiusAttr().Get()), float(cap.GetHeightAttr().Get()))
    elif col and col.IsA(UsdGeom.Cube):
        ops = UsdGeom.Xformable(col).GetOrderedXformOps()
        b.box = tuple(float(v) for v in ops[0].Get())
    elif col:
        for hull in col.GetChildren():
            b.hulls.append(np.asarray(UsdGeom.Mesh(hull).GetPointsAttr().Get(), float))
    mf = prim.GetChild("MateFrame")
    if mf:
        b.attrs = {a.GetName(): a.Get() for a in mf.GetAttributes() if a.GetName().startswith("filaire:")}
        if col and not (col.IsA(UsdGeom.Capsule) or col.IsA(UsdGeom.Cube)):
            b.mate_hulls = [_in_frame(h, mf, cache) for h in col.GetChildren()]
    return b


def _in_frame(mesh, frame, cache) -> np.ndarray:
    """The points of a mesh in the coordinates of a frame (a MateFrame): where the contract places
    two parts that mate, their frames coinciding."""
    P = np.asarray(UsdGeom.Mesh(mesh).GetPointsAttr().Get(), float)
    M = np.asarray(cache.GetLocalToWorldTransform(mesh), float)
    F = np.asarray(cache.GetLocalToWorldTransform(frame), float)
    return (P @ M[:3, :3] + M[3, :3] - F[3, :3]) @ F[:3, :3].T  # Gf rows are the axes


@dataclass
class Joint:
    stiffness: dict  # dof -> SI (rad or m)
    damping: dict
    free_axial: bool
    axial_range: tuple | None = None  # (low, high) m of a free transX, if limited
    frames: tuple = (np.eye(3), np.eye(3))  # localRot0 and 1: the springs are at rest where they coincide

    @property
    def bent_at_rest(self) -> bool:
        return not np.allclose(self.frames[0], self.frames[1], atol=1e-6)


@dataclass
class CableData:
    name: str
    attrs: dict
    segments: list
    joints: list
    ends: dict  # "a"/"b" -> (Body, local pos in end segment, local rotation) or None
    variants: dict
    ground_friction: float = 0.5  # dynamic friction of the file's ground material (ground.py)


def _joint(prim) -> Joint:
    k, c = {}, {}
    for dof in ("rotX", "rotY", "rotZ", "transX"):
        d = UsdPhysics.DriveAPI.Get(prim, dof)
        if d and d.GetStiffnessAttr().HasValue():
            f = 1 / DEG if dof.startswith("rot") else 1.0  # per degree -> per radian
            k[dof] = float(d.GetStiffnessAttr().Get()) * f
            c[dof] = float(d.GetDampingAttr().Get()) * f
    rng = None
    lim = UsdPhysics.LimitAPI.Get(prim, "transX")
    if "transX" in k and lim and lim.GetLowAttr().HasAuthoredValue():
        rng = (float(lim.GetLowAttr().Get()), float(lim.GetHighAttr().Get()))
    j = UsdPhysics.Joint(prim)
    frames = tuple(quat_to_matrix(q.Get()) for q in (j.GetLocalRot0Attr(), j.GetLocalRot1Attr()))
    return Joint(k, c, "transX" in k, rng, frames)


def read_cable(stage: Usd.Stage, path: str, variants: dict | None = None) -> CableData:
    prim = stage.GetPrimAtPath(path)
    vsets = prim.GetVariantSets()
    for side, v in (variants or {}).items():
        vsets.GetVariantSet(f"end_{side}").SetVariantSelection(v)
    cache = UsdGeom.XformCache()
    attrs = {a.GetName(): a.Get() for a in prim.GetAttributes() if a.GetName().startswith("filaire:")}
    segs = [_body(p, cache) for p in prim.GetChild("Segments").GetChildren()]
    joints = [_joint(p) for p in prim.GetChild("Joints").GetChildren()]
    ends = {}
    for side in ("a", "b"):
        body = prim.GetPrimAtPath(f"End_{side.upper()}/Body")
        if not body:
            ends[side] = None
            continue
        attach = UsdPhysics.FixedJoint(prim.GetPrimAtPath(f"End_{side.upper()}/Attach"))
        lp = np.asarray(attach.GetLocalPos0Attr().Get(), float)
        lr = quat_to_matrix(attach.GetLocalRot0Attr().Get())
        b = _body(body, cache)
        b.moving = _moving(prim.GetPrimAtPath(f"End_{side.upper()}"), body, cache)
        ends[side] = (b, lp, lr)
    sel = {s: vsets.GetVariantSet(f"end_{s}").GetVariantSelection() for s in ("a", "b")}
    g = read_ground(stage)
    mu = g["dynamic_friction"] if g else 0.5
    return CableData(prim.GetName(), attrs, segs, joints, ends, sel, mu)


def _moving(end_prim, body_prim, cache) -> list:
    """The moving parts of an end: each joint under it whose first body is the end's Body."""
    out = []
    for jp in end_prim.GetChildren():
        if jp.IsA(UsdPhysics.RevoluteJoint):
            kind, j = "revolute", UsdPhysics.RevoluteJoint(jp)
        elif jp.IsA(UsdPhysics.PrismaticJoint):
            kind, j = "prismatic", UsdPhysics.PrismaticJoint(jp)
        else:
            continue
        if [str(x) for x in j.GetBody0Rel().GetTargets()] != [str(body_prim.GetPath())]:
            continue
        part = end_prim.GetStage().GetPrimAtPath(j.GetBody1Rel().GetTargets()[0])
        lo, hi = j.GetLowerLimitAttr().Get(), j.GetUpperLimitAttr().Get()
        limits = None if lo is None or hi is None or not math.isfinite(lo) else (float(lo), float(hi))
        if limits is not None and kind == "revolute":  # UsdPhysics: degrees
            limits = (limits[0] * DEG, limits[1] * DEG)
        axis = {"X": (1.0, 0.0, 0.0), "Y": (0.0, 1.0, 0.0), "Z": (0.0, 0.0, 1.0)}[str(j.GetAxisAttr().Get())]
        anchor = tuple(float(v) for v in j.GetLocalPos0Attr().Get())
        attrs = {a.GetName(): a.Get() for a in jp.GetAttributes() if a.GetName().startswith("filaire:")}
        b = _body(part, cache)
        b.mate_hulls = [
            _in_frame(h, body_prim.GetChild("MateFrame"), cache)
            for h in part.GetChild("Collision").GetChildren()
        ]
        out.append(
            MovingJoint(
                b,
                kind,
                limits,
                float(attrs.get("filaire:jointStiffness", 0.0)),
                float(attrs.get("filaire:jointDamping", 0.0)),
                attrs,
                axis,
                anchor,
            )
        )
    return out


def cable_paths(stage: Usd.Stage) -> list[str]:
    return [str(p.GetPath()) for p in stage.GetPrimAtPath("/World/Cables").GetChildren()]


def end_options(stage: Usd.Stage, path: str, side: str) -> list[str]:
    return list(stage.GetPrimAtPath(path).GetVariantSets().GetVariantSet(f"end_{side}").GetVariantNames())


def read_sockets(path: str | Path) -> dict:
    stage = Usd.Stage.Open(str(path))
    cache = UsdGeom.XformCache()
    out = {}
    for prim in stage.GetPrimAtPath("/World/Sockets").GetChildren():
        R, t = _rt(prim, cache)
        mf = prim.GetChild("MateFrame")
        hulls = [
            _in_frame(h, mf, cache) for h in prim.GetChild("Collision").GetChildren()
        ]  # in the MateFrame
        attrs = {  # the receptacle's own (its mass, its mating forces), then its mate frame's
            a.GetName(): a.Get()
            for p in (prim, mf)
            for a in p.GetAttributes()
            if a.GetName().startswith("filaire:")
        }
        out[prim.GetName()] = {
            "rotation": R,
            "position": t,
            "hulls": hulls,
            "attrs": attrs,
            "moving": _moving(prim, prim, cache),  # its own moving parts (an SC adapter's latch arms)
        }
    return out
