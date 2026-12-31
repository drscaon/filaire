"""OpenUSD export.

Cable stage (Z up, metres, kilograms), `/World` the default prim:

    /World
      /PhysicsScene                   gravity 9.81 m/s² along -Z (ground.py, shared by Primvaria)
      /Cables/<cable>                 Xform, PhysicsArticulationRootAPI, filaire:* attributes,
                                      variant sets "end_a" and "end_b"
        /Looks/<colour>               its UsdPreviewSurface materials, and
        /PhysicsMaterials/<name>      its UsdPhysics materials (friction, restitution): inside the
                                      cable, so a cable referenced alone keeps them (contract, section 4)
        /Segments/seg_000 …           rigid bodies (RigidBodyAPI, MassAPI)
          /Visual                     ONE mesh: the piece of tube this segment carries
          /Collision                  Capsule along x (round cables) or Cube (flat, figure-8), guide
        /Joints/joint_000 …           PhysicsJoint between neighbouring segments: translations
                                      locked, rotX/rotY/rotZ drives (twist, bending)
        /End_A, /End_B                filled by the selected variant:
          /Body                       rigid body of the connector or stripped end
            /Visual                   ONE mesh, a GeomSubset per material (shell, body, cores…)
            /Collision/hull_00 …      convex parts (MeshCollisionAPI convexHull, purpose guide)
            /MateFrame                origin on the mating plane, +Z = insertion direction
          /Attach                     PhysicsFixedJoint to the end segment
      /Ground                         the shared ground: a box, its top face at z = 0
      /GroundMaterial                 its physics material

One visual mesh per rigid body, as in Quincaillerie: every DCC imports one
object per body, so a rigid body set on it (by hand, or by the Blender add-on)
moves the whole part. Nothing here is specific to an engine: what only
PhysX reads (solver iterations, contact offsets) is a layer over the file,
`<file>_physx.usda` (physx.py).

Angular drives use UsdPhysics units: stiffness per degree, damping per
degree per second. The same values in SI units (per radian) and the rod's
stiffness (E·I, G·J) are kept as `filaire:*` attributes, engine-neutral.

Without physics (`physics=False`, `--no-physics`), the same layout carries
visuals only: each cable is one mesh (`/World/Cables/<cable>/Visual`), each
end a Body Xform with its Visual and MateFrame, and there are no rigid
bodies, colliders, joints, physics materials, physics scene or ground.

Socket stage (`sockets.usdc`): one fixed receptacle block per connector
family under /World/Sockets, static colliders standing on the ground with the
insertion axis horizontal, each with its MateFrame.
"""

from __future__ import annotations

import math
from dataclasses import asdict
from pathlib import Path

import numpy as np
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdShade, Vt
from scipy.spatial import ConvexHull

from . import articulated
from .cable import DAMPING_TIME, Cable, End, cable_color_rgb
from .catalog import CONNECTOR_FRICTION, CONNECTOR_RESTITUTION, JACKETS, PRESETS
from .connectors import (
    CONNECTORS,
    MM,
    keying_of,
    part_mesh,
    receptacle_looks,
    receptacle_parts,
    with_opening,
)
from .contract import (
    set_group,
    write_identity,
    write_labels,
    write_material_label,
    write_measured,
    write_variation,
)
from .ground import ground, physics_scene
from .mesh3d import TriMesh, mass_properties, merge, principal_inertia, split_normals, weld

_F = Sdf.ValueTypeNames
DEG = math.pi / 180
CREASE = 35.0  # degrees: sharper edges between faces keep their own normals


def _attr(prim, name, type_name, value):
    prim.CreateAttribute(name, type_name, custom=True).Set(value)


def _mating_attrs(prim, spec, extraction: float | None) -> None:
    """A fixed receptacle's mating forces (N): the published limits that exist, and the extraction
    force drawn for it (filaire:extractionForce), which an engine can give the plug's slide out of it
    as a joint friction (docs/physics.md)."""
    m = spec.mating
    if m is None:
        return
    for name, value in (
        ("insertionForceMin", m.insertion[0]),
        ("insertionForceMax", m.insertion[1]),
        ("extractionForceMin", m.extraction[0]),
        ("extractionForceMax", m.extraction[1]),
        ("latchedExtractionForceMin", m.latched_min),
        ("extractionForce", extraction),
    ):
        if value is not None:
            _attr(prim, f"filaire:{name}", _F.Float, float(value))


def _srgb_to_linear(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _quat(R: np.ndarray) -> Gf.Quatf:
    m = Gf.Matrix3d(*np.asarray(R, float).T.flatten().tolist())  # Gf is row-vector: rows = axes
    q = m.ExtractRotation().GetQuat()
    return Gf.Quatf(q)


def _xform(prim_xf: UsdGeom.Xformable, R: np.ndarray, t) -> None:
    prim_xf.AddTranslateOp().Set(Gf.Vec3d(*map(float, t)))
    prim_xf.AddOrientOp().Set(_quat(R))


class _Looks:
    """The render materials of one asset, in its own Looks scope, made once each and outside any
    variant: an end's variant uses the cable's colours."""

    def __init__(self, stage, root: str):
        self.stage, self.root = stage, root
        self.cache: dict = {}
        with Usd.EditContext(stage, stage.GetRootLayer()):
            UsdGeom.Scope.Define(stage, f"{root}/Looks")

    def get(
        self, color: str, roughness: float = 0.5, metallic: float = 0.0, opacity: float = 1.0
    ) -> UsdShade.Material:
        key = (color, round(roughness, 2), round(metallic, 2), round(opacity, 2))
        if key in self.cache:
            return self.cache[key]
        name = f"m_{color.lstrip('#')}_{int(roughness * 100)}_{int(metallic * 100)}"
        if opacity < 1.0:
            name += f"_clear{int(opacity * 100)}"
        path = f"{self.root}/Looks/{name}"
        with Usd.EditContext(self.stage, self.stage.GetRootLayer()):
            mat = UsdShade.Material.Define(self.stage, path)
            sh = UsdShade.Shader.Define(self.stage, f"{path}/Surface")
            sh.CreateIdAttr("UsdPreviewSurface")
            rgb = _srgb_to_linear(cable_color_rgb(color))
            sh.CreateInput("diffuseColor", _F.Color3f).Set(Gf.Vec3f(*map(float, rgb)))
            sh.CreateInput("roughness", _F.Float).Set(float(roughness))
            sh.CreateInput("metallic", _F.Float).Set(float(metallic))
            if opacity < 1.0:  # clear plastic
                sh.CreateInput("opacity", _F.Float).Set(float(opacity))
                sh.CreateInput("ior", _F.Float).Set(1.58)
            mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(), "surface")
            write_material_label(mat, look_label(metallic, opacity))
        self.cache[key] = mat
        return mat


def look_label(metallic: float, opacity: float = 1.0) -> str:
    """The material label of a look: what a connector or cable part of that look is made of."""
    if metallic >= 0.5:
        return "metal"
    return "clear_plastic" if opacity < 1.0 else "plastic"


def _physics_material(
    stage, root: str, name: str, friction: float, restitution: float, label: str = "plastic"
) -> UsdShade.Material:
    """A physics material of the asset at ``root``, in its own PhysicsMaterials scope; ``label``:
    its material label (the jacket's compound, or plastic for the connectors)."""
    UsdGeom.Scope.Define(stage, f"{root}/PhysicsMaterials")
    path = f"{root}/PhysicsMaterials/{name}"
    mat = UsdShade.Material.Define(stage, path)
    api = UsdPhysics.MaterialAPI.Apply(mat.GetPrim())
    api.CreateStaticFrictionAttr(float(friction))
    api.CreateDynamicFrictionAttr(float(friction))
    api.CreateRestitutionAttr(float(restitution))
    write_material_label(mat, label)
    return mat


def _bind(prim, material, physics: bool = False) -> None:
    UsdShade.MaterialBindingAPI.Apply(prim)
    api = UsdShade.MaterialBindingAPI(prim)
    if physics:
        api.Bind(material, UsdShade.Tokens.weakerThanDescendants, "physics")
    else:
        api.Bind(material)


def _geometry(m: UsdGeom.Mesh, mesh: TriMesh, normals: bool) -> None:
    pts = mesh.points.astype(np.float32)
    m.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(pts))
    m.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(mesh.faces), 3, np.int32)))
    m.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(mesh.faces.astype(np.int32).ravel()))
    m.CreateExtentAttr([Gf.Vec3f(*map(float, pts.min(0))), Gf.Vec3f(*map(float, pts.max(0)))])
    m.CreateSubdivisionSchemeAttr(UsdGeom.Tokens.none)
    if normals:
        n = split_normals(mesh.points, mesh.faces, CREASE).astype(np.float32)
        m.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(n))
        m.SetNormalsInterpolation(UsdGeom.Tokens.faceVarying)


def _linear(color: str) -> Gf.Vec3f:
    return Gf.Vec3f(*map(float, _srgb_to_linear(cable_color_rgb(color))))


def _mesh(stage, path: str, mesh: TriMesh, color: str | None = None, normals: bool = False) -> UsdGeom.Mesh:
    m = UsdGeom.Mesh.Define(stage, path)
    _geometry(m, weld(mesh) if normals else mesh, normals)
    if color:
        m.CreateDisplayColorAttr([_linear(color)])
    return m


def _visual(stage, looks, path: str, parts: list) -> UsdGeom.Mesh:
    """ONE mesh for all the visual parts of a body: [(TriMesh, colour, roughness, metallic), …].

    Each material gets a GeomSubset (family materialBind, partition) bound to its material, and
    displayColor is set per face, so viewers without materials show the colours too.
    """
    meshes = [weld(t[0]) for t in parts]
    mesh = merge(meshes)
    m = UsdGeom.Mesh.Define(stage, path)
    _geometry(m, mesh, normals=False)
    normals = np.vstack([split_normals(x.points, x.faces, CREASE) for x in meshes if len(x.faces)])
    m.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(normals.astype(np.float32)))
    m.SetNormalsInterpolation(UsdGeom.Tokens.faceVarying)
    keys = []
    for x, part in zip(meshes, parts, strict=True):
        _t, color, rough, metal = part[:4]
        opacity = part[4] if len(part) > 4 else 1.0
        keys += [(color, round(rough, 2), round(metal, 2), round(opacity, 2))] * len(x.faces)
    pv = UsdGeom.PrimvarsAPI(m).CreatePrimvar("displayColor", _F.Color3fArray, UsdGeom.Tokens.uniform)
    pv.Set([_linear(k[0]) for k in keys])
    distinct = list(dict.fromkeys(keys))
    bapi = UsdShade.MaterialBindingAPI.Apply(m.GetPrim())
    if len(distinct) == 1:
        bapi.Bind(looks.get(*distinct[0]))
        return m
    idx = np.array([distinct.index(k) for k in keys])
    for i, (color, rough, metal, opacity) in enumerate(distinct):
        faces = np.nonzero(idx == i)[0]
        name = f"m_{color.lstrip('#')}_{int(rough * 100)}_{int(metal * 100)}" + (
            f"_clear{int(opacity * 100)}" if opacity < 1 else ""
        )
        sub = bapi.CreateMaterialBindSubset(name, Vt.IntArray(faces.tolist()), UsdGeom.Tokens.face)
        UsdShade.MaterialBindingAPI.Apply(sub.GetPrim()).Bind(looks.get(color, rough, metal, opacity))
    bapi.SetMaterialBindSubsetsFamilyType(UsdGeom.Tokens.partition)
    return m


def _collider(prim, physics_mat) -> None:
    UsdPhysics.CollisionAPI.Apply(prim)
    _bind(prim, physics_mat, physics=True)


def _hull_mesh(points: np.ndarray) -> TriMesh:
    h = ConvexHull(points)
    faces = h.simplices.copy()
    # orient outwards
    c = points[h.vertices].mean(0)
    for f in faces:
        a, b, d = points[f]
        if np.dot(np.cross(b - a, d - a), a - c) < 0:
            f[1], f[2] = f[2], f[1]
    return TriMesh(points, faces)


def _collision_hulls(stage, path: str, hulls: list, physics_mat) -> None:
    UsdGeom.Scope.Define(stage, path)
    for k, pts in enumerate(hulls):
        m = _mesh(stage, f"{path}/hull_{k:02d}", _hull_mesh(np.asarray(pts, float)))
        m.CreatePurposeAttr(UsdGeom.Tokens.guide)
        _collider(m.GetPrim(), physics_mat)
        UsdPhysics.MeshCollisionAPI.Apply(m.GetPrim()).CreateApproximationAttr(UsdPhysics.Tokens.convexHull)


def _mass(prim, mass: float, com, inertia: np.ndarray) -> None:
    api = UsdPhysics.MassAPI.Apply(prim)
    api.CreateMassAttr(float(mass))
    api.CreateCenterOfMassAttr(Gf.Vec3f(*map(float, com)))
    moments, axes = principal_inertia(inertia)
    api.CreateDiagonalInertiaAttr(Gf.Vec3f(*map(float, moments)))
    api.CreatePrincipalAxesAttr(_quat(axes))


def _mate_frame(stage, path: str, spec, role: str, mount: str) -> None:
    """The mate frame of a plug or a receptacle; spec: its own (a receptacle's drawn opening)."""
    mf = UsdGeom.Xform.Define(stage, path)
    p = mf.GetPrim()
    _attr(p, "filaire:connector", _F.String, spec.key)
    _attr(p, "filaire:connectorLabel", _F.String, spec.label)
    _attr(p, "filaire:role", _F.Token, role)  # plug | receptacle
    _attr(p, "filaire:mount", _F.Token, mount)  # cable | panel
    _attr(p, "filaire:contactGender", _F.Token, spec.gender if role == "plug" else _other(spec.gender))
    _attr(p, "filaire:insertionDepth", _F.Float, float(spec.depth * MM))
    _attr(p, "filaire:clearance", _F.Float, float(spec.clearance * MM))
    cx, cy = spec.outer_clearance  # around the outline, across its width and its height
    _attr(p, "filaire:clearanceWidth", _F.Float, float(cx * MM))
    _attr(p, "filaire:clearanceHeight", _F.Float, float(cy * MM))
    _attr(p, "filaire:keying", _F.Token, spec.keying)
    if spec.twist:  # bayonet: turned by this angle (degrees, about +z of the mate frame) to lock
        _attr(p, "filaire:lockTwist", _F.Float, float(spec.twist))
    _attr(p, "filaire:standard", _F.String, spec.standard)
    name = spec.plug_name if role == "plug" else (spec.inline_name if mount == "cable" else spec.panel_name)
    _attr(p, "filaire:name", _F.String, name)


def _other(gender: str) -> str:
    return {"male": "female", "female": "male"}.get(gender, gender)


LOOKS = {  # look -> (roughness, metallic, opacity)
    "metal": (0.3, 0.9, 1.0),
    "copper": (0.3, 0.9, 1.0),
    "plastic": (0.45, 0.0, 1.0),
    "core": (0.45, 0.0, 1.0),
    "clear": (0.12, 0.0, 0.45),
}


def _end_parts(end: End) -> list:
    return [(mesh, color, *LOOKS.get(kind, LOOKS["plastic"])) for mesh, color, kind in end.visuals]


def _end_variant(
    stage, looks, cable_path: str, side: str, end: End, last_seg, seg_path: str, mats, physics: bool = True
) -> None:
    base = f"{cable_path}/End_{side.upper()}"
    UsdGeom.Xform.Define(stage, base)
    _attr(stage.GetPrimAtPath(base), "filaire:end", _F.String, end.variant)
    if end.role == "cut":
        return
    body = UsdGeom.Xform.Define(stage, f"{base}/Body")
    _xform(body, end.rotation, end.origin)
    bp = body.GetPrim()
    _visual(stage, looks, f"{base}/Body/Visual", _end_parts(end))
    if end.connector:
        role = "plug" if end.role == "plug" else "receptacle"
        spec = with_opening(CONNECTORS[end.connector], end.opening)
        _mate_frame(stage, f"{base}/Body/MateFrame", spec, role, "cable")
    if not physics:
        for part in end.moving:  # visuals only, placed like the Body
            x = UsdGeom.Xform.Define(stage, f"{base}/{part.name}")
            _xform(x, end.rotation, end.origin)
            _visual(
                stage,
                looks,
                f"{base}/{part.name}/Visual",
                [(m, c, *LOOKS.get(k, LOOKS["plastic"])) for m, c, k in part.visuals],
            )
        return
    UsdPhysics.RigidBodyAPI.Apply(bp)
    _mass(bp, end.mass, end.com, end.inertia)
    _collision_hulls(stage, f"{base}/Body/Collision", end.hulls, mats["connector"])
    j = UsdPhysics.FixedJoint.Define(stage, f"{base}/Attach")
    j.CreateBody0Rel().SetTargets([Sdf.Path(seg_path)])
    j.CreateBody1Rel().SetTargets([bp.GetPath()])
    Rs, cs = last_seg.rotation, last_seg.center
    j.CreateLocalPos0Attr(Gf.Vec3f(*map(float, Rs.T @ (end.origin - cs))))
    j.CreateLocalRot0Attr(_quat(Rs.T @ end.rotation))
    j.CreateLocalPos1Attr(Gf.Vec3f(0, 0, 0))
    j.CreateLocalRot1Attr(Gf.Quatf(1, 0, 0, 0))
    for part in end.moving:
        _moving_part(stage, looks, base, bp.GetPath(), end.rotation, end.origin, part, mats["connector"])


def _moving_part(stage, looks, base: str, body_path, rotation, origin, part, physics_mat) -> None:
    """A moving part of an end (moving.MovingPart): a rigid body beside the end's Body, placed like it,
    on a revolute or prismatic joint about or along one axis of the Body's frame (+Z: its mate
    frame's axis; X: a latch's hinge), through the part's anchor. A revolute joint's limits are
    written in degrees, as UsdPhysics asks. A fixed receptacle's moving part (an SC adapter's latch
    arm) is jointed the same way to the receptacle itself, a static prim (body0 not a rigid body)."""
    path = f"{base}/{part.name}"
    x = UsdGeom.Xform.Define(stage, path)
    _xform(x, rotation, origin)
    _visual(
        stage, looks, f"{path}/Visual", [(m, c, *LOOKS.get(k, LOOKS["plastic"])) for m, c, k in part.visuals]
    )
    p = x.GetPrim()
    UsdPhysics.RigidBodyAPI.Apply(p)
    _mass(p, part.mass, part.com, part.inertia)
    _collision_hulls(stage, f"{path}/Collision", part.hulls, physics_mat)
    jpath = f"{base}/{part.name}Joint"
    if part.joint == "revolute":
        j = UsdPhysics.RevoluteJoint.Define(stage, jpath)
        drive = UsdPhysics.DriveAPI.Apply(j.GetPrim(), "angular")
        drive.CreateStiffnessAttr(float(part.stiffness * DEG))  # per degree
        drive.CreateDampingAttr(float(part.damping * DEG))
    elif part.joint == "prismatic":
        j = UsdPhysics.PrismaticJoint.Define(stage, jpath)
        drive = UsdPhysics.DriveAPI.Apply(j.GetPrim(), "linear")
        drive.CreateStiffnessAttr(float(part.stiffness))
        drive.CreateDampingAttr(float(part.damping))
    else:
        raise ValueError(f"unknown joint {part.joint!r}")
    drive.CreateTypeAttr(UsdPhysics.Tokens.force)
    drive.CreateTargetPositionAttr(0.0)  # the rest position: the spring's, for a sprung part
    j.CreateAxisAttr(
        {"X": UsdPhysics.Tokens.x, "Y": UsdPhysics.Tokens.y, "Z": UsdPhysics.Tokens.z}[part.axis]
    )
    if part.limits is not None:
        scale = 1 / DEG if part.joint == "revolute" else 1.0
        j.CreateLowerLimitAttr(float(part.limits[0] * scale))
        j.CreateUpperLimitAttr(float(part.limits[1] * scale))
    j.CreateBody0Rel().SetTargets([body_path])
    j.CreateBody1Rel().SetTargets([p.GetPath()])
    for k in ("LocalPos0", "LocalPos1"):  # the part is placed like the Body: the same anchor in both
        getattr(j, f"Create{k}Attr")(Gf.Vec3f(*map(float, part.anchor)))
    for k in ("LocalRot0", "LocalRot1"):
        getattr(j, f"Create{k}Attr")(Gf.Quatf(1, 0, 0, 0))
    jp = j.GetPrim()
    _attr(jp, "filaire:jointStiffness", _F.Float, float(part.stiffness))  # SI: N/m or N m/rad
    _attr(jp, "filaire:jointDamping", _F.Float, float(part.damping))
    if part.friction:
        _attr(jp, "filaire:jointFriction", _F.Float, float(part.friction))  # N or N m, dry
    for name, value in part.attrs.items():
        _attr(jp, name, _F.Float, float(value))


def _segment(stage, looks, path: str, cable: Cable, seg, mats) -> None:
    x = UsdGeom.Xform.Define(stage, path)
    _xform(x, seg.rotation, seg.center)
    p = x.GetPrim()
    if len(seg.visual.faces):
        _visual(
            stage,
            looks,
            f"{path}/Visual",
            [(m, c, JACKETS[cable.jacket]["roughness"], 0.0) for m, c in cable.jacket_pieces(seg.visual)],
        )
    UsdPhysics.RigidBodyAPI.Apply(p)
    L = seg.length
    m = cable.segment_density(seg) * cable.segment_length  # the arc it stands for: total mass kept
    if cable.coil:
        r2 = (cable.coil["wire"] / 2 if seg.lead else cable.coil["diameter"] / 2) ** 2
        inertia = np.diag([m * r2, m * (r2 / 2 + L * L / 12), m * (r2 / 2 + L * L / 12)])
    else:
        sec = cable.section
        A = sec["area"]
        inertia = np.diag(
            [
                m * (sec["Iy"] + sec["Iz"]) / A,
                m * (sec["Iy"] / A + L * L / 12),
                m * (sec["Iz"] / A + L * L / 12),
            ]
        )
    _mass(p, m, (0, 0, 0), inertia)
    if cable.coil or cable.profile[0] == "round":
        r = cable.segment_radius(seg)
        col = UsdGeom.Capsule.Define(stage, f"{path}/Collision")
        col.CreateAxisAttr(UsdGeom.Tokens.x)
        col.CreateRadiusAttr(float(r))
        col.CreateHeightAttr(float(L))
    else:
        col = UsdGeom.Cube.Define(stage, f"{path}/Collision")
        col.CreateSizeAttr(1.0)
        col.AddScaleOp().Set(
            Gf.Vec3f(float(L), float(cable.section["width"]), float(cable.section["height"]))
        )
    col.CreatePurposeAttr(UsdGeom.Tokens.guide)
    _collider(col.GetPrim(), mats["jacket"])


def _joint(stage, path: str, s0: str, s1: str, L0: float, L1: float, cable: Cable, i: int) -> None:
    j = UsdPhysics.Joint.Define(stage, path)
    j.CreateBody0Rel().SetTargets([Sdf.Path(s0)])
    j.CreateBody1Rel().SetTargets([Sdf.Path(s1)])
    j.CreateLocalPos0Attr(Gf.Vec3f(float(L0 / 2), 0, 0))
    j.CreateLocalPos1Attr(Gf.Vec3f(float(-L1 / 2), 0, 0))
    rot0, rot1 = cable.rest_frames(i)  # the springs are at rest where the two frames coincide
    j.CreateLocalRot0Attr(_quat(rot0))
    j.CreateLocalRot1Attr(_quat(rot1))
    p = j.GetPrim()
    k = cable.joint_stiffness_at(i)
    free_axial = "axial" in k
    for dof in ("transX", "transY", "transZ"):
        if dof == "transX" and free_axial:
            lim = UsdPhysics.LimitAPI.Apply(p, dof)  # a coil: no compression, stretch up to straight wire
            lo, hi = cable.axial_range()
            lim.CreateLowAttr(float(lo))
            lim.CreateHighAttr(float(hi))
            continue
        lim = UsdPhysics.LimitAPI.Apply(p, dof)
        lim.CreateLowAttr(1.0)  # low > high: locked
        lim.CreateHighAttr(-1.0)
    for dof, key in (("rotX", "twist"), ("rotY", "bend_y"), ("rotZ", "bend_z")):
        d = UsdPhysics.DriveAPI.Apply(p, dof)
        d.CreateTypeAttr("force")
        d.CreateTargetPositionAttr(0.0)
        d.CreateTargetVelocityAttr(0.0)
        d.CreateStiffnessAttr(float(k[key] * DEG))
        d.CreateDampingAttr(float(k[key] * DAMPING_TIME * DEG))
    if free_axial:
        d = UsdPhysics.DriveAPI.Apply(p, "transX")
        d.CreateTypeAttr("force")
        d.CreateTargetPositionAttr(0.0)
        d.CreateStiffnessAttr(float(k["axial"]))
        d.CreateDampingAttr(float(k["axial"] * DAMPING_TIME))


def _cable_attrs(prim, c: Cable) -> None:
    k = c.joint_stiffness
    _attr(prim, "filaire:layout", _F.Token, c.layout)
    _attr(prim, "filaire:length", _F.Float, float(c.length))
    _attr(prim, "filaire:nominalLength", _F.Float, float(c.nominal_length))
    _attr(prim, "filaire:profile", _F.String, " ".join(str(v) for v in c.profile))
    _attr(prim, "filaire:width", _F.Float, float(c.section["width"]))
    _attr(prim, "filaire:height", _F.Float, float(c.section["height"]))
    _attr(prim, "filaire:jacket", _F.String, c.jacket)
    _attr(prim, "filaire:color", _F.String, c.color)
    _attr(prim, "filaire:youngsModulus", _F.Float, float(c.youngs_modulus))
    _attr(prim, "filaire:shearModulus", _F.Float, float(c.shear_modulus))
    _attr(prim, "filaire:linearDensity", _F.Float, float(c.linear_density))
    _attr(prim, "filaire:bendingStiffness", _F.Float2, Gf.Vec2f(*map(float, c.bending_stiffness)))
    _attr(prim, "filaire:torsionalStiffness", _F.Float, float(c.torsional_stiffness))
    _attr(prim, "filaire:segmentLength", _F.Float, float(c.segment_length))
    _attr(prim, "filaire:segmentCount", _F.Int, len(c.segments))
    _attr(prim, "filaire:jointStiffness", _F.Float3, Gf.Vec3f(k["twist"], k["bend_y"], k["bend_z"]))
    _attr(prim, "filaire:dampingTime", _F.Float, float(DAMPING_TIME))
    _attr(prim, "filaire:restShape", _F.Token, c.rest_shape)
    _attr(prim, "filaire:friction", _F.Float, float(JACKETS[c.jacket]["friction"]))
    if c.coil:
        _attr(prim, "filaire:axialStiffness", _F.Float, float(c.axial_stiffness))
        _attr(prim, "filaire:jointAxialStiffness", _F.Float, float(k["axial"]))
        _attr(prim, "filaire:coil:diameter", _F.Float, float(c.coil["diameter"]))
        _attr(prim, "filaire:coil:pitch", _F.Float, float(c.coil["pitch"]))
        _attr(prim, "filaire:coil:turns", _F.Float, float(c.coil["turns"]))
        _attr(prim, "filaire:coil:wireLength", _F.Float, float(c.coil["wire_length"]))
        _attr(prim, "filaire:coil:wireDiameter", _F.Float, float(c.coil["wire"]))
        _attr(prim, "filaire:coil:coiledLength", _F.Float, float(c.coil["coiled_length"]))
        _attr(prim, "filaire:coil:leads", _F.Float2, Gf.Vec2f(*map(float, c.coil["leads"])))


def _new_stage(path: Path, physics: bool = True):
    if path.exists():
        path.unlink()
    layer = Sdf.Layer.Find(str(path.resolve()))
    if layer is not None:  # still open in this process (a previous export): start from an empty layer
        layer.Clear()
        stage = Usd.Stage.Open(layer)
    else:
        stage = Usd.Stage.CreateNew(str(path))
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdPhysics.SetStageKilogramsPerUnit(stage, 1.0)
    world = UsdGeom.Xform.Define(stage, "/World")
    stage.SetDefaultPrim(world.GetPrim())
    set_group(world.GetPrim(), assembly=True)
    world.GetPrim().SetCustomDataByKey("filaire:physics", bool(physics))
    if physics:
        physics_scene(stage)
    return stage, world


def _cable_visual(stage, looks, cp: str, c: Cable) -> None:
    """Visual-only cable: every segment's piece of tube in one mesh, in the cable's frame."""
    by_color: dict = {}
    for seg in c.segments:
        for m, color in c.jacket_pieces(seg.visual):
            by_color.setdefault(color, []).append(m.transformed(seg.rotation, seg.center))
    rough = JACKETS[c.jacket]["roughness"]
    _visual(stage, looks, f"{cp}/Visual", [(merge(ms), color, rough, 0.0) for color, ms in by_color.items()])


def drawn_values(c: Cable) -> dict:
    """What was drawn for a cable (written as primvaria:variation:*): its length, its layout,
    its ends, its colour, its stiffness, its density and the opening of a receptacle on it."""
    values = {
        "nominal_length_m": float(c.nominal_length),
        "length_m": float(c.length),
        "layout": c.layout,
        "end_a": c.selected["a"],
        "end_b": c.selected["b"],
        "color": c.color,
        "youngs_modulus_pa": float(c.youngs_modulus),
        "linear_density_kg_per_m": float(c.linear_density),
    }
    if c.coil:  # coiled cords: what was drawn is the coil's length and the wire's density (the
        # cable's axis, leads included, and its density per metre of axis are measured), and the
        # straight lead between each plug and the coil, as built (whole segments)
        values["length_m"] = float(c.coil["coiled_length"])
        values["linear_density_kg_per_m"] = float(c.coil["wire_density"])
        values["coil_leads_m"] = [float(x) for x in c.coil["leads"]]
    for end, (w, h) in sorted(c.openings.items()):  # a receptacle on the cable: its drawn opening
        values[f"end_{end}_opening_m"] = [float(w * MM), float(h * MM)]
    for end, drawn in sorted(c.articulations.items()):  # an articulated plug: its spring, its thread
        values[f"end_{end}_spring_force_n"] = float(drawn["spring_force"])
        if "nut_clearance" in drawn:
            values[f"end_{end}_thread_clearance_m"] = float(drawn["nut_clearance"])
    return values


def measured_values(c: Cable) -> dict:
    """What was measured on a generated cable: its masses, the stiffness of its cross-section and
    its discretisation."""
    values = {
        "cable_mass_kg": float(c.mass),
        "end_a_mass_kg": float(c.end_mass("a")),
        "end_b_mass_kg": float(c.end_mass("b")),
        "bending_stiffness_y_nm2": float(c.bending_stiffness[0]),
        "bending_stiffness_z_nm2": float(c.bending_stiffness[1]),
        "torsional_stiffness_nm2": float(c.torsional_stiffness),
        "axial_stiffness_n_per_m": float(c.axial_stiffness) if c.axial_stiffness else None,
        "segments": len(c.segments),
        "segment_length_m": float(c.segment_length),
        "joint_bend_y_nm_per_rad": float(c.joint_stiffness["bend_y"]),
    }
    if c.coil:
        values["coil_turns"] = float(c.coil["turns"])
        values["wire_length_m"] = float(c.coil["wire_length"])
        values["axis_length_m"] = float(c.length)  # the coil and its two straight leads
        values["axis_linear_density_kg_per_m"] = float(c.linear_density)
    return values


def export_cables(path: str | Path, scene, physics: bool = True) -> Path:
    path = Path(path)
    stage, world = _new_stage(path, physics)
    jacket_key = PRESETS[scene.preset_key]["jacket"]
    jacket = JACKETS[jacket_key]
    set_group(UsdGeom.Scope.Define(stage, "/World/Cables").GetPrim())
    aspects = [name for name, on in asdict(scene.variations).items() if on]
    xs, ys = [], []
    for c in scene.cables:
        cp = f"/World/Cables/{c.name}"
        cx = UsdGeom.Xform.Define(stage, cp)
        cx.AddTranslateOp().Set(Gf.Vec3d(*c.position))
        prim = cx.GetPrim()
        looks, mats = _Looks(stage, cp), None
        if physics:
            mats = {
                "jacket": _physics_material(
                    stage, cp, "jacket", jacket["friction"], jacket["restitution"], jacket_key
                ),
                "connector": _physics_material(
                    stage, cp, "connector", CONNECTOR_FRICTION, CONNECTOR_RESTITUTION
                ),
            }
        write_identity(prim, name=c.name, preset=c.preset_key, seed=scene.seed, identifier=f"./{path.name}")
        write_labels(prim, ("cable", c.preset_key))
        # the clearance is an aspect of a cable only when it carries a receptacle with a drawn opening
        # and, for an articulated plug (FC), its thread clearance and its spring force
        own = [
            a
            for a in aspects
            if (a not in ("clearance", "mating"))
            or (a == "clearance" and (c.openings or c.articulations))
            or (a == "mating" and c.articulations)
        ]
        write_variation(prim, own, drawn_values(c))
        write_measured(prim, measured_values(c))
        _cable_attrs(prim, c)
        segs = [f"{cp}/Segments/seg_{i:03d}" for i in range(len(c.segments))]
        if physics:
            UsdPhysics.ArticulationRootAPI.Apply(prim)
            UsdGeom.Scope.Define(stage, f"{cp}/Segments")
            UsdGeom.Scope.Define(stage, f"{cp}/Joints")
            for sp, seg in zip(segs, c.segments, strict=True):
                _segment(stage, looks, sp, c, seg, mats)
            for i in range(len(segs) - 1):
                L0, L1 = c.segments[i].length, c.segments[i + 1].length
                _joint(stage, f"{cp}/Joints/joint_{i:03d}", segs[i], segs[i + 1], L0, L1, c, i)
        else:
            _cable_visual(stage, looks, cp, c)
        for side, seg_idx in (("a", 0), ("b", -1)):
            vset = prim.GetVariantSets().AddVariantSet(f"end_{side}")
            for variant, end in c.ends[side].items():
                vset.AddVariant(variant)
                vset.SetVariantSelection(variant)
                with vset.GetVariantEditContext():
                    _end_variant(
                        stage, looks, cp, side, end, c.segments[seg_idx], segs[seg_idx], mats, physics
                    )
            vset.SetVariantSelection(c.selected[side])
        for s in c.segments:
            xs.append(s.center[0] + c.position[0])
            ys.append(s.center[1] + c.position[1])
    if physics:
        ground(stage, (min(xs), min(ys)), (max(xs), max(ys)))
    stage.GetRootLayer().Save()
    return path


def socket_layout(keys: list[str], openings: dict | None = None) -> list[tuple[str, np.ndarray, np.ndarray]]:
    """(key, rotation, origin) of each fixed receptacle, standing in a row, insertion along +y."""
    out, x = [], 0.0
    R = np.c_[[-1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 1.0, 0.0]]  # X = -x, Y = up, Z = +y
    for key in keys:
        spec = with_opening(CONNECTORS[key], (openings or {}).get(key))
        if spec.articulated in articulated.SOCKETS:
            lo, hi = merge([v[0] for v in articulated.socket(spec.articulated)["visuals"]]).bounds
        else:
            lo, hi = part_mesh(receptacle_parts(spec, "panel")).bounds
        w = hi[0] - lo[0]
        x += w / 2
        out.append((key, R, np.array([x, 0.0, -lo[1] + 0.0005])))
        x += w / 2 + 0.03
    return out


def _articulated_socket(
    stage, sp, key, spec, R, origin, path, seed, clearance, clearance_drawn, physics
) -> None:
    """The fixed receptacle of an articulated family (articulated.socket): an FC adapter with its
    thread clearance drawn or the middle one, an LC adapter, an SC adapter with its latch arms."""
    drawn = clearance is not None and clearance_drawn
    a = articulated.socket(spec.articulated, clearance)
    x = UsdGeom.Xform.Define(stage, sp)
    write_identity(x.GetPrim(), name=key, preset=key, seed=seed if drawn else 0, identifier=f"./{path.name}")
    write_labels(x.GetPrim(), ("socket", key))
    if drawn:
        write_variation(x.GetPrim(), ("clearance",), {"thread_clearance_m": float(clearance)})
    else:
        write_variation(x.GetPrim(), (), {})
    _xform(x, R, origin)
    looks = _Looks(stage, sp)
    _visual(stage, looks, f"{sp}/Visual", [(m, c, *LOOKS[k]) for m, c, k in a["visuals"]])
    if physics:
        mat = _physics_material(stage, sp, "connector", CONNECTOR_FRICTION, CONNECTOR_RESTITUTION)
        _collision_hulls(stage, f"{sp}/Collision", a["hulls"], mat)
        for part in a["moving"]:  # the SC adapter's latch arms, jointed to the receptacle
            _moving_part(stage, looks, sp, x.GetPrim().GetPath(), np.eye(3), np.zeros(3), part, mat)
    else:
        for part in a["moving"]:  # visuals only, placed like the receptacle (an Xform, not a typeless prim)
            UsdGeom.Xform.Define(stage, f"{sp}/{part.name}")
            _visual(stage, looks, f"{sp}/{part.name}/Visual", [(m, c, *LOOKS[k]) for m, c, k in part.visuals])
    _attr(x.GetPrim(), "filaire:mass", _F.Float, float(a["mass"]))
    _attr(x.GetPrim(), "filaire:geometricKeying", _F.Token, keying_of(spec))
    _attr(x.GetPrim(), "filaire:articulated", _F.Token, spec.articulated)
    _mating_attrs(x.GetPrim(), spec, None)  # the published mating forces, as for any receptacle (RJ45)
    for name, value in a["attrs"].items():
        _attr(x.GetPrim(), name, _F.Float, value)
    _mate_frame(stage, f"{sp}/MateFrame", spec, "receptacle", "panel")


def export_sockets(
    path: str | Path,
    keys: list[str],
    physics: bool = True,
    seed: int = 0,
    openings: dict | None = None,
    extractions: dict | None = None,
    mating_drawn: bool = True,
    threads_drawn: dict | None = None,
    clearance_drawn: bool = True,
) -> Path:
    """Fixed receptacles (device ports, inlets, wall sockets) of the given connector families.

    openings: {key: (width, height) mm}, the opening drawn for a receptacle (generator.socket_openings);
    a family not in it keeps its nominal opening. extractions: {key: N}, the extraction force drawn
    for a receptacle (generator.socket_extractions), recorded as drawn when mating_drawn (else the
    middle of its limits, written as filaire:extractionForce only). threads_drawn: {key: m}, the
    thread clearance drawn for an articulated receptacle (generator.socket_threads), recorded as
    drawn when clearance_drawn. seed: the scene's, recorded on each receptacle."""
    path = Path(path)
    openings = openings or {}
    extractions = extractions or {}
    threads_drawn = threads_drawn or {}
    stage, _world = _new_stage(path, physics)
    set_group(UsdGeom.Scope.Define(stage, "/World/Sockets").GetPrim())
    layout = socket_layout(keys, openings)
    for key, R, origin in layout:
        spec = with_opening(CONNECTORS[key], openings.get(key))
        sp = f"/World/Sockets/{key}"
        if spec.articulated in articulated.SOCKETS:
            _articulated_socket(
                stage, sp, key, spec, R, origin, path, seed, threads_drawn.get(key), clearance_drawn, physics
            )
            continue
        parts = receptacle_parts(spec, "panel")
        x = UsdGeom.Xform.Define(stage, sp)
        # a receptacle's preset is its connector family; its seed is the scene's when it is drawn
        drawn_seed = seed if key in openings or (mating_drawn and key in extractions) else 0
        write_identity(x.GetPrim(), name=key, preset=key, seed=drawn_seed, identifier=f"./{path.name}")
        write_labels(x.GetPrim(), ("socket", key))
        aspects, values = [], {}
        if key in openings:  # its opening, drawn in the published tolerance
            w, h = openings[key]
            aspects.append("clearance")
            values["opening_m"] = [float(w * MM), float(h * MM)]
        if mating_drawn and key in extractions:  # its extraction force, drawn in the published limits
            aspects.append("mating")
            values["extraction_force_n"] = float(extractions[key])
        write_variation(x.GetPrim(), tuple(aspects), values)  # empty when nothing is drawn
        _mating_attrs(x.GetPrim(), spec, extractions.get(key))
        _xform(x, R, origin)
        looks = _Looks(stage, sp)
        if physics:
            mat = _physics_material(stage, sp, "connector", CONNECTOR_FRICTION, CONNECTOR_RESTITUTION)
        mesh = part_mesh(parts)
        groups: dict = {}
        for part, color, look in receptacle_looks(spec, "panel"):
            groups.setdefault((color, look), []).append(part)
        _visual(
            stage,
            looks,
            f"{sp}/Visual",
            [(part_mesh(sel), color, *LOOKS[look]) for (color, look), sel in groups.items()],
        )
        if physics:
            _collision_hulls(stage, f"{sp}/Collision", [h for p in parts for h in p.convex_hulls()], mat)
        mp = mass_properties(mesh, spec.density)
        _attr(x.GetPrim(), "filaire:mass", _F.Float, float(mp["mass"]))
        _attr(x.GetPrim(), "filaire:geometricKeying", _F.Token, keying_of(spec))
        _mate_frame(stage, f"{sp}/MateFrame", spec, "receptacle", "panel")
    if physics:
        ground(stage, (0, 0), (max(o[2][0] for o in layout), 0))
    stage.GetRootLayer().Save()
    return path
