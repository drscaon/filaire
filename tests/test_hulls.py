"""PhysX keeps a small hull only in millimetres and with at most 64 vertices: the PhysX layer writes it so."""

import numpy as np
import pytest
from pxr import Usd, UsdGeom, UsdPhysics
from scipy.spatial import ConvexHull

from filaire import articulation, generate_scene, hulls, newton, physx, write_outputs


@pytest.fixture(scope="module")
def pack(tmp_path_factory):
    return write_outputs(generate_scene("ethernet", count=1, seed=1), tmp_path_factory.mktemp("pack"))


def _hulls(file):
    """The hull colliders of a file: {path: its points in the world, in millimetres}."""
    stage = Usd.Stage.Open(str(file))
    cache = UsdGeom.XformCache()
    found = {}
    for prim in filter(hulls.is_hull, stage.Traverse()):
        points = np.asarray(prim.GetAttribute("points").Get(), float)
        matrix = np.array(cache.GetLocalToWorldTransform(prim))
        found[str(prim.GetPath())] = (points @ matrix[:3, :3] + matrix[3, :3]) * 1000
    return found


@pytest.mark.parametrize("name", ["filaire_ethernet", "sockets"])
def test_every_hull_keeps_its_shape(pack, name):
    file, ours = _hulls(pack / f"{name}.usdc"), _hulls(pack / f"{name}_physx.usda")
    assert file and file.keys() == ours.keys()
    reduced = 0
    for path, points in file.items():
        if len(points) == len(ours[path]):
            np.testing.assert_allclose(ours[path], points, atol=1e-4)
            continue
        reduced += 1  # PhysX would put a larger shape around it
        assert len(points) > hulls.VERTICES >= len(ours[path])
        planes = ConvexHull(points).equations
        assert (ours[path] @ planes[:, :3].T + planes[:, 3]).max() < 1e-3  # never outside
        assert ConvexHull(ours[path]).volume > 0.995 * ConvexHull(points).volume
    assert reduced or name == "sockets"  # the plug's housing has 72 vertices


def test_a_sprung_part_of_a_connector_gets_an_armature_in_physx(pack):
    stage = Usd.Stage.Open(str(pack / "filaire_ethernet_physx.usda"))
    latches = [p for p in stage.Traverse() if p.IsA(UsdPhysics.RevoluteJoint)]
    assert latches
    for joint in latches:
        ((dof, k),) = articulation.springs(joint).items()
        assert dof == "angular" and k > 0
        armature = joint.GetAttribute(f"physxJointAxis:{dof}:armature").Get()
        assert armature == pytest.approx(articulation.armature(k), rel=1e-5)


def test_newton_gets_contacts_as_hard_as_the_mujoco_checks(pack):
    stage = Usd.Stage.Open(str(pack / "filaire_ethernet_newton.usda"))
    for prim in stage.Traverse():
        collider = prim.HasAPI(UsdPhysics.CollisionAPI) and prim.GetPath() != newton.GROUND
        for name, value in newton.CONTACT.items():
            assert prim.HasAttribute(name) == collider
            if collider:
                assert tuple(prim.GetAttribute(name).Get()) == value


def test_check_finds_a_hull_that_is_not_the_files(pack, tmp_path):
    layer = physx.overlay_path(pack / "sockets.usdc")
    (tmp_path / "sockets.usdc").write_bytes((pack / "sockets.usdc").read_bytes())
    stage = Usd.Stage.Open(str(layer))
    hull = next(filter(hulls.is_hull, stage.Traverse()))
    points = np.asarray(hull.GetAttribute("points").Get())
    hull.GetAttribute("points").Set((points * 1.01).tolist())
    stage.GetRootLayer().Export(str(tmp_path / layer.name))
    assert any("hull is not the file's" in p for p in physx.check(tmp_path / layer.name))
