"""What engines that simulate a cable by its joint angles need, and the file does not say.

PhysX's articulations and Newton's MuJoCo solver keep one position per link chain: the first
link's pose and the angles of every joint. Two things follow, written in the engine layers
(physx.py, newton.py):

* **an armature**, inertia added to a joint's own coordinate. A segment is thin and light (about
  1e-10 kg m² about its joint for a USB-C cable) and its joint stiff, so the joint alone would
  swing hundreds of times per step of a robot simulation, and the cable blows up. The armature
  slows that swing to PERIOD: a = k (STEP / PERIOD)², the rule of Filaire's own MuJoCo model
  (sim/mujoco_model.py) at the step of a robot simulation. It is added between two links, not to
  the cable: a cable that moves as a whole does not feel it, and a static shape does not depend
  on it;
* **the joint angles of the pose the file gives.** The file places every segment, and the joints of
  a slack cable are at rest straight. An engine that starts from the angles, and finds none, starts
  it straight. A coiled cable is at rest in its coil: its angles are zero.
"""

from __future__ import annotations

import math

import numpy as np
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics
from scipy.spatial.transform import Rotation

STEP = 1 / 120  # s: the physics step the armature is sized for, that of most assembly tasks for robots
PERIOD = 0.3  # the joint turns by at most this phase (rad) per step, as in sim/mujoco_model.py
ROTATIONS = ("rotX", "rotY", "rotZ")
STATE = "PhysicsJointStateAPI"  # the joint's starting angle, read by PhysX and Newton
DEG = math.pi / 180
_F = Sdf.ValueTypeNames


def armature(stiffness: float) -> float:
    """The armature of a joint of this stiffness: kg m² for N m/rad, kg for N/m."""
    return float(stiffness) * (STEP / PERIOD) ** 2


def stiffnesses(joint) -> dict[str, float]:
    """{rotation: stiffness in N m/rad} of a joint between two segments (empty for another prim)."""
    if joint.GetTypeName() != "PhysicsJoint":
        return {}
    return {
        axis: (UsdPhysics.DriveAPI(joint, axis).GetStiffnessAttr().Get() or 0.0) / DEG
        for axis in ROTATIONS
        if joint.HasAPI(UsdPhysics.DriveAPI, axis)
    }


def springs(joint) -> dict[str, float]:
    """The same of a sprung moving part of a connector, a latch or a ferrule: {"angular": N m/rad} or
    {"linear": N/m}. It weighs milligrams: without an armature a SATA latch let go in PhysX."""
    if not (joint.IsA(UsdPhysics.RevoluteJoint) or joint.IsA(UsdPhysics.PrismaticJoint)):
        return {}
    dof, unit = ("angular", DEG) if joint.IsA(UsdPhysics.RevoluteJoint) else ("linear", 1.0)
    if not joint.HasAPI(UsdPhysics.DriveAPI, dof):
        return {}
    k = UsdPhysics.DriveAPI(joint, dof).GetStiffnessAttr().Get() or 0.0
    return {dof: k / unit} if k > 0 else {}


def _matrix(quat) -> np.ndarray:
    q = Gf.Quatd(quat)
    return Rotation.from_quat([*q.GetImaginary(), q.GetReal()]).as_matrix()


def joint_rotation(joint, cache: UsdGeom.XformCache | None = None) -> Rotation:
    """How far a joint is turned in the pose the file gives: the rotation J with
    R0 · localRot0 · J = R1 · localRot1, R0 and R1 the two links' world rotations. That is the
    pose PhysX and Newton give the second link from the first (PxArticulationJointReducedCoordinate,
    setJointPosition; Newton's eval_fk)."""
    cache = cache or UsdGeom.XformCache()
    j = UsdPhysics.Joint(joint)
    frames = []
    for body, local in ((j.GetBody0Rel(), j.GetLocalRot0Attr()), (j.GetBody1Rel(), j.GetLocalRot1Attr())):
        link = joint.GetStage().GetPrimAtPath(body.GetTargets()[0])
        world = cache.GetLocalToWorldTransform(link).RemoveScaleShear().ExtractRotationQuat()
        frames.append(_matrix(world) @ _matrix(local.Get() or Gf.Quatf(1, 0, 0, 0)))
    return Rotation.from_matrix(frames[0].T @ frames[1])


def write_state(joint, angles) -> None:
    """Write a joint's starting angles (degrees, about its x, y and z axes)."""
    for axis, angle in zip(ROTATIONS, angles, strict=True):
        joint.AddAppliedSchema(f"{STATE}:{axis}")
        joint.CreateAttribute(f"state:{axis}:physics:position", _F.Float).Set(float(angle))


def read_state(joint) -> np.ndarray | None:
    """The starting angles of a joint in degrees, or None if one is missing."""
    found = [joint.GetAttribute(f"state:{axis}:physics:position").Get() for axis in ROTATIONS]
    return None if any(v is None for v in found) else np.array(found, float)


def off_pose(stage, base, to_rotation) -> str:
    """The first joint whose starting angles do not give the pose of the file, as a sentence, or "".
    ``to_rotation``: the engine's convention, from three angles in degrees to a Rotation."""
    cache = UsdGeom.XformCache()
    for joint in base.Traverse():
        if not stiffnesses(joint):
            continue
        angles = read_state(stage.GetPrimAtPath(joint.GetPath()))
        if angles is None:
            return f"{joint.GetPath()}: no starting angles, so the cable would start straight"
        error = (to_rotation(angles).inv() * joint_rotation(joint, cache)).magnitude() / DEG
        if error > 1e-2:
            return f"{joint.GetPath()}: its starting angles are {error:.3g} degrees off the file's pose"
    return ""


def cable_joints(stage) -> list[Usd.Prim]:
    """The driven joints between the segments of every cable of a stage."""
    return [p for p in stage.Traverse() if stiffnesses(p)]
