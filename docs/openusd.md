# OpenUSD layout and contract

How a cable is laid out in the file, the ground and physics scene, and what the Primvaria contract writes on every cable.

Part of the [Filaire](../README.md) documentation.

## OpenUSD layout

Z up, metres, kilograms, `/World` the default prim.

```
/World
  /PhysicsScene                  gravity (shared, see below)
  /Cables/<cable>                Xform, PhysicsArticulationRootAPI, filaire:* attributes,
                                 variant sets "end_a" and "end_b"
    /Looks, /PhysicsMaterials    its UsdPreviewSurface materials; friction and restitution
    /Segments/seg_000 …          rigid bodies (RigidBodyAPI, MassAPI), x along the cable
      /Visual                    ONE mesh: the piece of tube this segment carries
      /Collision                 Capsule along x (round, coiled) or Cube (flat, figure-8), purpose guide
    /Joints/joint_000 …          PhysicsJoint: translations locked (coil: transX free between limits),
                                 drives rotX (twist), rotY, rotZ (bending) [, transX (coil)]
    /End_A, /End_B               filled by the selected variant:
      /Body                      rigid body of the connector or stripped end
        /Visual                  ONE mesh, a GeomSubset per material (shell, body, insulators, clear plastic, cores, copper)
        /Collision/hull_00 …     convex parts (MeshCollisionAPI convexHull, purpose guide)
        /MateFrame               origin on the mating plane, +Z = insertion direction
      /Attach                    PhysicsFixedJoint to the end segment
      /Nut, /Sleeve, /Latch, /Latch_R, /Latch_L, /Button, /Grip, /Ferrule  an articulated plug's (FC, LC, SC, ST, BNC, RJ45, DisplayPort, SATA) moving parts: rigid bodies placed like
                                 the Body, each with its Visual and Collision
      /NutJoint                  PhysicsRevoluteJoint about the Body's +Z (angular drive: damping only),
                                 filaire:jointFriction, filaire:threadPitch, filaire:threadClearance
      /LatchJoint                PhysicsRevoluteJoint about the Body's X through the hinge (localPos0/1),
                                 limits in degrees, angular drive (stiffness, target 0) as the spring
      /FerruleJoint              PhysicsPrismaticJoint along +Z, limits, linear drive (stiffness, target 0)
                                 as the spring, filaire:springForceMated, filaire:springRate
  /Ground                        the shared ground: a collision box, its top face at z = 0
  /GroundMaterial                its physics material
```

A fixed receptacle with moving parts (the SC adapter) holds them beside its
static colliders: `/World/Sockets/sc/Latch_R` and `Latch_L`, rigid bodies placed
like the receptacle, each on a `PhysicsRevoluteJoint` (`Latch_RJoint`,
`Latch_LJoint`) whose body0 is the receptacle itself, a static prim, about Y at
the arm's deep end, its limits in degrees and an angular drive as its spring.

A cable's materials, and a socket's, are inside it, so an asset referenced
alone into another stage keeps its looks and its friction (contract,
section 4).

## Ground and physics scene (the same in every Primvaria project)

Every file with physics carries the same two prims, so that assets from
different generators can share one scene and every engine gets the same floor:

| Prim | What it is |
|---|---|
| `/World/PhysicsScene` | gravity 9.81 m/s² along −Z |
| `/World/Ground` | a static box (`UsdGeom.Cube`, `CollisionAPI`), its top face at z = 0, covering the content with 0.5 m to spare on each side (1 m × 1 m at least), grey and rendered, no PhysX attributes (engines derive their contact offsets) |
| `/World/GroundMaterial` | its physics material: static friction 0.6, dynamic friction 0.5, restitution 0.1, a wooden or concrete floor |

The code is in the package primvaria-contract (`primvaria_contract.ground`, given
here as `filaire.ground`), on which Granulaire, Maillage, Filaire and Quincaillerie
depend; a test checks every generated file against it. The MuJoCo
checks and the Blender rigid-body checks take the ground's friction from the
file (Blender's cloth, in Maillage, has its own collision settings).

Each rigid body has exactly one visual mesh, as in Quincaillerie: Blender
and other DCCs import one object per body, so a rigid body set on it moves
the whole part. Each segment spans the chord between its two joints, so
neighbouring segments meet exactly at their joint even on a tight curve.

## PhysX layer

The files hold plain OpenUSD (`UsdGeom`, `UsdShade`, `UsdPhysics`) and
nothing specific to an engine. What only PhysX reads is written beside each
file as a layer over it, `filaire_<preset>_physx.usda` and
`sockets_physx.usda`:

| On | Schema | Values |
|---|---|---|
| every rigid body | `PhysxRigidBodyAPI` | 32 position and 4 velocity solver iterations (light links on stiff joints need many), depenetration velocity capped at 1 m/s, no CCD |
| every collider but the ground | `PhysxCollisionAPI` | contact offset 0.5 mm, rest offset 0 |
| every convex hull (the connectors) | its points in millimetres under a scale of 0.001, at most 64 of its vertices | the same shape in the world (see [Hulls in millimetres](#hulls-in-millimetres)) |
| every cable, an articulation | `PhysxArticulationAPI` | the same iteration counts: PhysX solves an articulation with its own, not with its links' |
| every joint between two segments, on `rotX`, `rotY` and `rotZ` | `PhysxJointAxisAPI` | an armature, k (dt / 0.3)² for the axis's stiffness k at dt = 1/120 s (see [Armature and starting angles](#armature-and-starting-angles)) |
| | `PhysicsJointStateAPI` | the joint's angle in the pose the file gives, as PhysX reads it: a rotation vector |
| every sprung joint of a connector | `PhysxJointAxisAPI` | an armature by the same rule: a latch weighs milligrams |

The layer has the file as its only sublayer and holds `over`s only, so
opening it (Isaac Sim: File > Open) gives the file with these settings, and
the file alone is still complete for every other engine. The settings of a
connector are written inside the variant that brings it, so they follow the
end you select. `python -m filaire.physx <folder>` checks the layers of a
pack; the OpenUSD validators run on them in CI. What has been simulated with
it, and what has not, is in [Limits](limits.md#limits).

### Hulls in millimetres

PhysX computes a convex hull from a mesh's own points and puts the mesh's scale
on it afterwards. A point that stands out of the hull by less than 0.0007 of
its unit is dropped, and a thinner wall is thickened: 0.7 mm in metres, more
than the play of a plug in its socket. A hull of more than 64 vertices is replaced by
a shape around it. In the open-source PhysX SDK 5 of the 27 plugs that are
simply pushed in entered their sockets before; with the points in millimetres
all 27 do, and the ones turned the wrong way stay out. The file itself stays in
metres. `src/filaire/hulls.py` has the details.

### Armature and starting angles

PhysX's articulations, and Newton's MuJoCo solver, move a cable by its joint
angles. They need two things of it that the file does not say:

- **An armature on each joint.** A segment is light and its joint stiff: left
  to itself, a joint of a USB-C cable swings about 1400 times a second. At the
  steps robots are simulated with, 1/60 to 1/240 s, a solver cannot follow that
  and the cable blows up. The armature is inertia added to the joint's own
  coordinate, between the two links, so that a step of 1/120 s is a small part
  of the joint's swing (0.3 rad of its phase). It is the rule of Filaire's
  MuJoCo model, for a larger step. A static shape does not depend on it, and a
  cable that moves as a whole hardly feels it: 1 m cables of seven presets,
  held at one end and let go flat, reach their lowest point within 0.01 s of
  the same cables simulated without it at a step of 0.1 ms, their tip within
  2 cm of the reference on the way down (Newton, steps of 1/120 and 1/240 s).
- **The angles of the starting pose.** The file places every segment. An engine
  that starts from the angles, and finds none, starts them at zero: a slack
  cable springs out straight, up to tens of centimetres from where the file
  puts it. A straight or a coiled cable is at rest in the file's pose, and its
  angles are zero.

The armature is sized for steps of 1/120 s and shorter. The one that suits
another step dt is the layer's times (120 dt)².

## Newton layer

What Newton needs and cannot guess from the file is a second layer beside
it, built the same way: `filaire_<preset>_newton.usda` and
`sockets_newton.usda`.

| On | What | Value |
|---|---|---|
| every collider but the ground | `newton:contactGap`, the distance from which contacts are generated | 0.5 mm, the PhysX layer's contact offset. Newton's own default, 0.1 m, is meant for robots |
| the same colliders | `mjc:solref`, `mjc:solimp`, how hard a contact is to Newton's MuJoCo solver, the one Isaac Lab uses | 2 ms (the solver takes at least two of its steps), as in Filaire's own MuJoCo model, and 0.95 to 0.99. With MuJoCo's own 20 ms a part at rest sinks into the floor whatever the step |
| every joint between two segments | `PhysicsLimitAPI` on `rotX`, `rotY`, `rotZ` | ±170°. The file leaves these rotations free, which is what UsdPhysics means by an axis with no limit; Newton (1.8 and 1.9) gives a generic joint a degree of freedom only on an axis with a limit, and would make the cable rigid. Two neighbouring segments never turn that far, so the limit is never reached |
| every segment | its `PhysicsMassAPI` diagonal inertia, plus an armature | the armature Filaire's MuJoCo model gives the joints around it, k (dt / 0.3)² for the stiffest drive k, at dt = 1 ms; the mass stays the file's. A thin segment's own inertia (about 1e-10 kg m² for USB-C) is so small that Newton's XPBD solver cannot hold a drive against it: without the armature a cable held flat at one end hangs like a chain. XPBD has no joint armature, so it is written as inertia |
| every joint between two segments, and every sprung joint of a connector | `NewtonJointAPI`: `newton:armature`, `newton:damping` | for the solvers that have a joint armature, MuJoCo Warp first (the default of Isaac Lab): [the armature](#armature-and-starting-angles), and the damping that is critical for it, as in Filaire's MuJoCo model. Newton takes one of each for all the axes of a joint; on a flat cable they suit the soft axis |
| every joint between two segments | `PhysicsJointStateAPI` | the joint's angle in the pose the file gives, as Newton reads it: turns about x, then y, then z |

The drives (twist and bending stiffness, damping) are the file's: Newton
reads them and converts them from per degree to per radian. Under XPBD the
bend still depends on the solver's iteration count, which this layer cannot
set: a USB-C sample held flat at one end drops 13.4 mm with 5 iterations,
5.1 mm with 20 and 3.4 mm with 50, where beam theory gives 13.8 mm. `python -m
filaire.newton <folder>` checks the layers of a pack. Primvaria's CI opens
them in Newton 1.8 on CPU, with its XPBD solver: a cable hung from one end
bends under its weight; it is not yet compared with MuJoCo. The latches, nuts
and sleeves of the articulated connectors are read there but not run yet
(see [Limits](limits.md#limits)).

`generate --engines` chooses the layers: `physx,newton` (or the default,
which also names `omniphysics`, a layer Filaire has nothing for), `physx`,
`newton`, or `none`.

**Without physics** (`--no-physics`, `write_outputs(…, physics=False)`):
each cable is one mesh, `/World/Cables/<cable>/Visual`, each end a `Body`
with its `Visual` and `MateFrame`; no rigid bodies, colliders, joints,
physics materials, physics scene or ground. The `filaire:*` attributes stay.

**OpenUSD compliance.**

```bash
filaire generate --preset usb_c
python -m filaire.validate output/usb_c      # files or folders; exit 1 on any issue
```

This runs every validator of OpenUSD's `UsdValidation` registry, the checks
`usdchecker` runs (composition, stage metadata, geometry and subsets,
material bindings, shaders, UsdPhysics bodies, colliders, joints and
articulations), on each file as authored and once per end variant of each
cable, since a variant that is not selected is not composed. From Python:
`filaire.validate.validate(file)` returns the messages. The tests and CI
require no error and no warning, with and without physics.

What the files use of the OpenUSD Core Specification 1.0, and which schemas
give them their meaning beyond it, is in the
[Primvaria contract, section 13](https://github.com/drscaon/primvaria/blob/main/docs/contract.md#13-openusd-core-specification).

Selecting a variant (`end_b = "usb_c_inline"`, `"cut"`…) swaps the end, its
collision parts and its joint. Angular drives use UsdPhysics units
(stiffness per degree); the same values per radian and the rod's stiffness
are kept as engine-neutral attributes:

| Attribute (on the cable) | Content |
|---|---|
| `filaire:bendingStiffness` | E·I about the width axis and about the height axis (N·m²) |
| `filaire:torsionalStiffness` | G·J (N·m²) |
| `filaire:jointStiffness` | per joint: twist, bend y, bend z (N·m/rad) |
| `filaire:youngsModulus`, `filaire:shearModulus`, `filaire:linearDensity` | material (Pa, kg/m) |
| `filaire:segmentLength`, `filaire:segmentCount`, `filaire:restShape` | discretisation; the shape the springs hold: `straight`, or `coiled` for a cable that lies coiled |
| `filaire:dampingTime` | joint damping = stiffness × 0.01 s |
| `filaire:coil:*`, `filaire:axialStiffness` | coiled cords: coil diameter, pitch, turns, wire length, coiled length, straight leads (m, end A and B); spring k (N/m) |
| `filaire:length`, `filaire:layout`, `filaire:profile`, `filaire:jacket`, … | what the cable is |

| Attribute (on a `MateFrame`) | Content |
|---|---|
| `filaire:connector`, `filaire:name`, `filaire:standard` | family and name (`usb_c`, "USB-C plug") |
| `filaire:role`, `filaire:mount`, `filaire:contactGender` | plug / receptacle, cable / panel, male / female |
| `filaire:insertionDepth`, `filaire:clearance`, `filaire:keying` | for insertion tasks (m) |
| `filaire:clearanceWidth`, `filaire:clearanceHeight` | clearance around the plug's outline, across its width and its height (m); `filaire:clearance` is then the one inside and at the tip |
| `filaire:lockTwist` | bayonets only: the turn that locks the plug once fully in (degrees, about +Z) |

## Primvaria contract

```bash
python -m filaire.conformance output/usb_c
```

Filaire is part of [Primvaria](https://primvaria.com) and follows its
[mission](https://github.com/drscaon/primvaria/blob/main/MISSION.md) and its
[OpenUSD contract](https://github.com/drscaon/primvaria/blob/main/docs/contract.md),
version 0, which the four generators share. Every cable and every socket is an asset any tool can find without knowing Filaire: a model of kind
`component` with `assetInfo` (name, identifier, version) and the attributes
`primvaria:contract`, `primvaria:generator`, `primvaria:version`,
`primvaria:preset` and `primvaria:seed`; `/World` is an `assembly`, `/World/Cables` and `/World/Sockets` are groups; a socket's preset is its connector family, and its seed is the scene's when its opening is drawn, else 0. The command above checks
the stage units, the model hierarchy and this identity; the tests and CI
require it on every preset.

What was drawn for each cable is in the file too, its ground truth:
`primvaria:variation:aspects` lists the aspects that were switched on
(`length`, `layout`, `ends`, `color`, `stiffness`, `density`, `clearance`) and `primvaria:variation:<name>` holds each drawn value
(`length_m`, `nominal_length_m`, `layout`, `end_a`, `end_b`, `color`, `youngs_modulus_pa`, `linear_density_kg_per_m`; a coiled cord also `coil_leads_m`; a cable with a USB-C extension `end_b_opening_m` (width, height); and a coiled cord's `length_m` and `linear_density_kg_per_m` are the coil's and the wire's, as drawn: the axis, leads included, is measured). How each is drawn: [variation.md](variation.md). A socket draws only its opening (`opening_m`, aspect `clearance`), when it is published with a tolerance (USB-C, USB-A ports); the others draw nothing: their list of aspects is empty. An aspect that is switched off is still recorded, at its
nominal value, and the other aspects keep their draws.

What was measured on each cable once generated is there as well, as
`primvaria:measured:<name>` (`cable_mass_kg`, `end_a_mass_kg`, `bending_stiffness_y_nm2`, `torsional_stiffness_nm2`, `segments`…).
The pack's `instances.csv` is read back from the OpenUSD files, one row per
asset with the same names (`variation:<name>`, `measured:<name>`), and
`manifest.json` says what the pack is; both have the same shape in the four
generators, and the command above fails when the table and the files disagree.

Each cable also says what it is with OpenUSD's own semantic labels
(`UsdSemantics.LabelsAPI`), which renderers such as Isaac Sim turn into
segmentation masks: `semantics:labels:class` holds `cable` and the preset (`usb_c`); for a socket, `socket` and its connector family (`rj45`), and
`semantics:labels:instance` the asset's name. The classes are a
column of `instances.csv` and are listed in `manifest.json`.

Every material also says what it is made of, in the taxonomy `material`: `semantics:labels:material` holds the jacket's compound (`pvc`) on the jacket's physics material, `plastic` on the connectors', and `plastic`, `clear_plastic` or `metal` on each look, from its metalness and opacity; `concrete` on the shared ground's (contract, section 5).
