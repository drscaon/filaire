"""The add-on as the documentation runs it, ``blender -P SCRIPT -- FILE``, with Blender as a Python module.

    python .github/addon_in_blender.py SCRIPT FILE

In Blender's default scene, whose cube is the active object: before Blender 5.2 the operator that adds a
constraint gave it to that cube, and the import stopped there. Exits 1 unless every rigid body and every
joint of the file has its object in the scene. Needs bpy only, so that it runs in any Blender.
"""

import glob
import os
import runpy
import sys
import traceback

import bpy

# where usd-core is installed too, Blender's own OpenUSD first: the importer hands over its own stage
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(bpy.__file__))))
for folder in glob.glob(os.path.join(root, "python", "lib", "python3*", "site-packages")):
    if os.path.isdir(os.path.join(folder, "pxr")):
        sys.path.insert(0, folder)

script, file = sys.argv[1:]
sys.argv = ["blender", "-P", script, "--", file]
print("Blender", bpy.app.version_string, "with", [o.name for o in bpy.data.objects])
problems = []
try:
    runpy.run_path(script, run_name="__main__")
except Exception:  # noqa: BLE001 (whatever stops the import)
    problems.append(traceback.format_exc())

from pxr import Usd, UsdPhysics  # noqa: E402

stage = Usd.Stage.Open(file)
prims = list(stage.Traverse())
objects = list(bpy.context.scene.objects)
for what, wanted, got in (
    (
        "rigid bodies",
        {str(p.GetPath()) for p in prims if p.HasAPI(UsdPhysics.RigidBodyAPI)},
        {o.get("usd_rigid_body") for o in objects if o.rigid_body},
    ),
    (
        "joints",
        {str(p.GetPath()) for p in prims if p.IsA(UsdPhysics.Joint)},
        {o.get("usd_joint") for o in objects if o.rigid_body_constraint},
    ),
):
    print(f"{file}: {len(wanted & got)} of {len(wanted)} {what} set up")
    if wanted - got:
        problems.append(f"{what} without an object: {sorted(wanted - got)[:3]}")
if "Cube" in bpy.data.objects:
    problems.append("the cube of Blender's default scene is still there")
print("\n".join(problems) or "ready to play")
sys.stdout.flush()
os._exit(1 if problems else 0)  # Blender's module can hang when Python ends
