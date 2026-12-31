"""The engine layers hold what an engine that moves a cable by its joint angles needs: an armature on
each joint, and the angles of the pose the file gives (articulation.py)."""

import re

import numpy as np
import pytest
from pxr import Usd, UsdGeom, UsdPhysics
from scipy.spatial.transform import Rotation

from filaire import articulation, generate_scene, newton, physx, write_outputs

ENGINES = {"physx": physx, "newton": newton}


@pytest.fixture(scope="module")
def slack(tmp_path_factory):
    """A slack cable: its joints are at rest straight, and it lies in a curve."""
    scene = generate_scene("usb_c", count=1, length=0.6, seed=2, layout="slack")
    return write_outputs(scene, tmp_path_factory.mktemp("slack"))


@pytest.fixture(scope="module")
def coils(tmp_path_factory):
    """A coiled cable: at rest in its coil."""
    scene = generate_scene("usb_c", count=1, length=0.6, seed=2, layout="coil")
    return write_outputs(scene, tmp_path_factory.mktemp("coils"))


def _poses(stage, joint):
    cache, out = UsdGeom.XformCache(), []
    for rel in (UsdPhysics.Joint(joint).GetBody0Rel(), UsdPhysics.Joint(joint).GetBody1Rel()):
        m = cache.GetLocalToWorldTransform(stage.GetPrimAtPath(rel.GetTargets()[0]))
        out.append((np.array(m.ExtractTranslation()), np.array(m.ExtractRotationMatrix()).T))
    return out


def _frame(quat):
    return Rotation.from_quat([*quat.GetImaginary(), quat.GetReal()]).as_matrix()


def _rebuilt(base, stage, engine):
    """How far (m) the segments land from where the file puts them, at worst, when each is placed from
    the one before by its joint's frames and starting angles, as an engine does it, and when the
    angles are left out: the shape the springs are at rest in."""
    joints = articulation.cable_joints(base)
    assert len(joints) > 50
    given = rest = _poses(base, joints[0])[0]
    worst = bent = 0.0
    for joint in joints:
        j = UsdPhysics.Joint(joint)
        l0, l1 = (np.array(a.Get(), float) for a in (j.GetLocalPos0Attr(), j.GetLocalPos1Attr()))
        f0, f1 = _frame(j.GetLocalRot0Attr().Get()), _frame(j.GetLocalRot1Attr().Get())
        angles = articulation.read_state(stage.GetPrimAtPath(joint.GetPath()))

        def follow(pose, turn, l0=l0, l1=l1, f0=f0, f1=f1):
            p, R = pose
            turned = R @ f0 @ turn @ f1.T
            return p + R @ l0 - turned @ l1, turned

        given = follow(given, ENGINES[engine].to_rotation(angles).as_matrix())
        rest = follow(rest, np.eye(3))
        there = _poses(base, joint)[1][0]
        worst = max(worst, np.linalg.norm(given[0] - there))
        bent = max(bent, np.linalg.norm(rest[0] - there))
    return worst, bent


@pytest.mark.parametrize("engine", ENGINES)
def test_the_starting_angles_rebuild_the_pose(slack, engine):
    """From the first segment and the angles alone, every segment lands where the file puts it.
    Without the angles the cable is straight, centimetres away."""
    base = Usd.Stage.Open(str(slack / "filaire_usb_c.usdc"))
    stage = Usd.Stage.Open(str(slack / f"filaire_usb_c_{engine}.usda"))
    worst, bent = _rebuilt(base, stage, engine)
    assert worst < 1e-5  # m
    assert bent > 0.05
    assert base.GetPrimAtPath("/World/Cables/usb_c_000").GetAttribute("filaire:restShape").Get() == "straight"


@pytest.mark.parametrize("engine", ENGINES)
def test_a_coiled_cable_is_at_rest_in_its_coil(coils, engine):
    """The springs hold the coil: with every joint at zero, the cable lies where the file puts it, so
    it starts still in any engine that reads the joints' frames."""
    base = Usd.Stage.Open(str(coils / "filaire_usb_c.usdc"))
    stage = Usd.Stage.Open(str(coils / f"filaire_usb_c_{engine}.usda"))
    worst, bent = _rebuilt(base, stage, engine)
    assert worst < 1e-5 and bent < 1e-5  # m
    angles = [
        articulation.read_state(stage.GetPrimAtPath(j.GetPath())) for j in articulation.cable_joints(base)
    ]
    assert np.abs(angles).max() < 1e-3  # degrees
    assert base.GetPrimAtPath("/World/Cables/usb_c_000").GetAttribute("filaire:restShape").Get() == "coiled"


def test_the_armature_spreads_a_joints_swing_over_many_steps(coils):
    """PhysX takes one armature per axis: the joint alone then turns by PERIOD per step."""
    stage = Usd.Stage.Open(str(coils / "filaire_usb_c_physx.usda"))
    joints = articulation.cable_joints(stage)
    assert joints
    for joint in joints:
        for axis, k in articulation.stiffnesses(joint).items():
            a = joint.GetAttribute(f"physxJointAxis:{axis}:armature").Get()
            assert np.sqrt(k / a) * articulation.STEP == pytest.approx(articulation.PERIOD, rel=1e-4)
            assert f"PhysxJointAxisAPI:{axis}" in physx._authored(joint)


def test_a_cable_is_solved_with_the_iterations_of_its_links(coils):
    stage = Usd.Stage.Open(str(coils / "filaire_usb_c_physx.usda"))
    roots = [p for p in stage.Traverse() if p.HasAPI(UsdPhysics.ArticulationRootAPI)]
    assert roots
    for root in roots:
        assert "PhysxArticulationAPI" in physx._authored(root)
        counts = {"Position": physx.POSITION_ITERATIONS, "Velocity": physx.VELOCITY_ITERATIONS}
        for name, value in counts.items():
            assert root.GetAttribute(f"physxArticulation:solver{name}IterationCount").Get() == value


@pytest.mark.parametrize("preset", ["usb_c", "ribbon_idc", "fiber_lc"])
def test_newton_gets_one_armature_and_its_critical_damping(tmp_path, preset):
    """Newton takes one of each for all the rotations of a joint: the soft axis is critically damped
    and, on a flat cable too, the stiff one turns by no more than FLAT_PERIOD per step. The sprung
    parts of the connectors (the LC latches and ferrules) get theirs."""
    out = write_outputs(generate_scene(preset, count=1, length=0.3, seed=1), tmp_path)
    stage = Usd.Stage.Open(str(out / f"filaire_{preset}_newton.usda"))
    seen = set()
    for joint in stage.Traverse():
        drives = [n for n in (*newton.ROTATIONS, "angular", "linear") if joint.HasAPI(UsdPhysics.DriveAPI, n)]
        if not drives or not joint.HasAttribute(newton.ARMATURE):
            continue
        unit = 1.0 if drives == ["linear"] else newton.DEG
        k = sorted(UsdPhysics.DriveAPI(joint, n).GetStiffnessAttr().Get() / unit for n in drives)
        c = min(UsdPhysics.DriveAPI(joint, n).GetDampingAttr().Get() / unit for n in drives)
        a = joint.GetAttribute(newton.ARMATURE).Get()
        damping = c + joint.GetAttribute(newton.DAMPING).Get() / unit
        assert damping >= 2 * np.sqrt(k[0] * a) * (1 - 1e-4)
        assert np.sqrt(k[-1] / a) * articulation.STEP <= newton.FLAT_PERIOD * (1 + 1e-4)
        seen.add(joint.GetTypeName())
    assert "PhysicsJoint" in seen
    if preset == "fiber_lc":
        assert {"PhysicsRevoluteJoint", "PhysicsPrismaticJoint"} <= seen


@pytest.mark.parametrize("engine", ENGINES)
def test_a_layer_whose_cable_would_blow_up_or_straighten_is_refused(slack, tmp_path, engine):
    text = (slack / f"filaire_usb_c_{engine}.usda").read_text()
    (tmp_path / "filaire_usb_c.usdc").write_bytes((slack / "filaire_usb_c.usdc").read_bytes())
    layer = tmp_path / f"filaire_usb_c_{engine}.usda"

    def problems(changed):
        assert changed != text
        layer.write_text(changed)
        return ENGINES[engine].check(layer)

    layer.write_text(text)
    assert ENGINES[engine].check(layer) == []
    armature = r"(\w+:(?:rotZ:)?armature = )[\d.e-]+"
    assert any("armature" in p for p in problems(re.sub(armature, r"\g<1>1", text, count=1)))
    angle = r"(state:rotZ:physics:position = )-?[\d.e-]+"
    assert any("off the file's pose" in p for p in problems(re.sub(angle, r"\g<1>0", text)))
