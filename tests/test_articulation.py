"""The engine layers hold what an engine that moves a cable by its joint angles needs: an armature on
each joint, and the angles of the pose the file gives (articulation.py)."""

import re

import numpy as np
import pytest
from pxr import Usd, UsdGeom, UsdPhysics

from filaire import articulation, generate_scene, newton, physx, write_outputs

ENGINES = {"physx": physx, "newton": newton}


@pytest.fixture(scope="module")
def coils(tmp_path_factory):
    """Coiled cables: the layout furthest from the straight one the joints are at rest in."""
    scene = generate_scene("usb_c", count=1, length=0.6, seed=2, layout="coil")
    return write_outputs(scene, tmp_path_factory.mktemp("coils"))


def _poses(stage, joint):
    cache, out = UsdGeom.XformCache(), []
    for rel in (UsdPhysics.Joint(joint).GetBody0Rel(), UsdPhysics.Joint(joint).GetBody1Rel()):
        m = cache.GetLocalToWorldTransform(stage.GetPrimAtPath(rel.GetTargets()[0]))
        out.append((np.array(m.ExtractTranslation()), np.array(m.ExtractRotationMatrix()).T))
    return out


@pytest.mark.parametrize("engine", ENGINES)
def test_the_starting_angles_rebuild_the_coil(coils, engine):
    """From the first segment and the angles alone, as an engine does it, every segment lands where
    the file puts it. Without the angles the cable is straight, tens of centimetres away."""
    base = Usd.Stage.Open(str(coils / "filaire_usb_c.usdc"))
    stage = Usd.Stage.Open(str(coils / f"filaire_usb_c_{engine}.usda"))
    joints = articulation.cable_joints(base)
    assert len(joints) > 50
    p, R = _poses(base, joints[0])[0]
    straight, worst, far = (p, R), 0.0, 0.0
    for joint in joints:
        j = UsdPhysics.Joint(joint)
        l0, l1 = (np.array(a.Get(), float) for a in (j.GetLocalPos0Attr(), j.GetLocalPos1Attr()))
        angles = articulation.read_state(stage.GetPrimAtPath(joint.GetPath()))
        turned = R @ ENGINES[engine].to_rotation(angles).as_matrix()
        p, R = p + R @ l0 - turned @ l1, turned
        straight = (straight[0] + straight[1] @ (l0 - l1), straight[1])
        there = _poses(base, joint)[1][0]
        worst = max(worst, np.linalg.norm(p - there))
        far = max(far, np.linalg.norm(straight[0] - there))
    assert worst < 1e-5  # m
    assert far > 0.1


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
def test_a_layer_whose_cable_would_blow_up_or_straighten_is_refused(coils, tmp_path, engine):
    text = (coils / f"filaire_usb_c_{engine}.usda").read_text()
    (tmp_path / "filaire_usb_c.usdc").write_bytes((coils / "filaire_usb_c.usdc").read_bytes())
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
