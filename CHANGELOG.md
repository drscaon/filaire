# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.0.0] - 2027-01-08

First stable version. From here on, the same version, preset, seed and options give the same drawn and measured values, and a release that changes them for an existing preset and seed raises the major version ([what 1.0 promises](https://github.com/drscaon/primvaria/blob/main/docs/stability.md)). Apart from the contract version they state and a thicker ground, the files are those of 0.12.0b5.

### Added

- `generate --simready`: each exported asset carries its PhysX settings (solver iterations, contact offsets, the joints' armature and starting angles) in the variant set `PhysX` that SimReady defines, `Disabled` by default as the profile asks (primvaria-contract 1.0.0). Without them a cable flew apart in PhysX within a tenth of a second; with `PhysX` set to `Enabled` it rests.

### Changed

- Files state `primvaria:contract = "1"`: the [contract](https://github.com/drscaon/primvaria/blob/main/docs/contract.md) is no longer a candidate, and its rules are the same. Requires primvaria-contract 1.x.
- The ground is 25 cm thick instead of 2 cm, its top still at z = 0 (primvaria-contract 1.0.0): an engine without continuous collision moves a body by its speed times the step, and a body that fell 0.8 m passed through 2 cm at 1/120 s.

### Fixed

- `generate --simready` writes hulls in millimetres under a scale of 0.001, the same shapes: in metres PhysX drops up to 0.7 mm of a hull. A second run in the same folder no longer fails on the files of the first (primvaria-contract 1.0.0).

### Documentation

- README: the licence covers the code, and what you generate is yours, for any use.
- README: what a version promises, and how to keep an evaluation comparable.

## [0.12.0b5] - 2027-01-01 (beta)

### Changed values

- `variation:layout`: `coil` becomes `slack` for the cables too short to coil that drew it: with a length given, those shorter than 0.4 to 0.8 m, depending on the cable; with `--length preset`, those of 0.5 m (`ethernet`, `can_bus`, `bnc_coax`) and of 15 and 30 cm (`servo_lead`). `battery_lead`, sold up to 30 cm, no longer has the layout (now slack 70 %, straight 30 %).

### Fixed

- **A cable asked coiled looks coiled.** The first loop had a radius of at least 12 times the cable's width: a 1 m battery lead made 1.2 loops, 23 cm across, and every cable of 30 or 50 cm came out as a straight line, recorded as `coil`. A coil now has three loops as soon as the cable is long enough, tighter ones on a shorter cable, down to its smallest bending radius: 4 times its width (HD 516), or what its datasheet asks for (RG-58, sensor cables, fibre). The inner plug lies inside the loops and the outer one clear of them. The same battery lead makes 2.5 loops, 14 cm across.
- A cable too short for a loop and a half (0.4 m for a servo lead, 0.8 m for a DB25 cable) is refused `--layout coil`, with the length it takes, and never draws it.
- **A coiled cable stays coiled when simulated.** Its springs were at rest with the cable straight, so it sprang open as soon as it was let go: dropped in PhysX, a 1 m Ethernet cable opened by 59 cm. It is now at rest in its coil, like a cable that has taken the shape it was stored in: the same cable moves by 2 mm in PhysX and 3 mm in Newton (Isaac Lab). In the file, the two frames of each joint coincide in the pose it gives, and `filaire:restShape` says `coiled`. Straight and slack cables are at rest straight, as before.

### Documentation

- New logo, shared by the five projects of Primvaria: a graduated ring that holds what the project makes, in 3D in the README and flat for small sizes (`docs/images/`).
- README: the opening paragraph names Isaac Lab and PhysX, where every preset is run too, beside MuJoCo and Blender.

## [0.12.0b4] - 2026-12-31 (beta)

### Fixed

- The Blender add-on works in Blender 4.4 to 5.1, 4.5 LTS included, from the scene Blender opens with. There the operator that adds a constraint gave it to the default cube instead of the joint, and the import stopped with an error; Filaire's own check starts from an empty scene and did not see it. CI now runs the add-on in the default scene, in the newest Blender on every commit and in 4.4 before a release.
- The add-on imports a pack in seconds: six 1 m cables took more than ten minutes, now 6 s. Bodies, collision shapes and joints are the same.
- A folder that does not exist is named, with the command that writes it, where `preview`, `sim-test` and `blender-test` showed an error of Python or OpenUSD.

### Documentation

- docs/physics.md: how to open Blender on a file without installing the add-on, `filaire blender-addon --out filaire_physics.py`, then `blender -P filaire_physics.py -- FILE`. The page named a script that the command does not write by default. Run this way, the script also removes the default cube, 2 m wide around the cable.
- The examples of the pages run as they are, in the order of the page, from an empty folder: docs/openusd.md checked a pack it had not generated. CI runs them on every commit.

## [0.12.0b3] - 2026-12-30 (beta)

### Changed values

- Every connector weighs up to 1.7 % less (`measured:end_a_mass_kg`, `measured:end_b_mass_kg`): its front edges are bevelled, see *Fixed*. The balance plug changes most, 0.563 g to 0.553 g; a USB-C plug weighs 1.935 g instead of 1.937 g.
- SATA plugs weigh 1.692 g instead of 1.696 g (`measured:end_a_mass_kg` and `measured:end_b_mass_kg` of `sata_data`): their cavity is 0.2 mm deeper, see *Fixed*.

### Fixed

- **A plug a little off its line goes in.** The front edges of plugs and receptacles were square, so a plug 0.05 mm to a side stopped on the receptacle's face, in MuJoCo as in PhysX. The plug's tip, the receptacle's mouth, the tongue and the pins inside now have lead-ins, as on real connectors: bevels up to 0.5 mm wide and twice as deep, seen and collided with. Held up to 0.2 mm off to each side and 1° about each axis, 186 pushes of 186 go in in PhysX at 1/120 s; 20 did. `filaire sim-test` has a check for it (*off line*), and its insertion checks use the contacts the Newton layer gives: with MuJoCo's own, for bodies of a kilogram, 5 N press some plugs through the wrong way round (docs/limits.md).
- **SATA and LC plugs latch every time.** A pressed latch reaches further back than at rest, so it springs up only once the plug has gone 0.2 to 0.3 mm past its latched place. A SATA plug, and an LC plug with the strongest spring of its range, were stopped 0.01 mm after that. MuJoCo's contacts give enough to hide it; in PhysX the SATA latch caught in some runs and not in others. The SATA plug's cavity is now 0.2 mm deeper and the LC ferrule travels 2.0 mm instead of 1.5. A test asks room for it of every latch.
- The pieces of the SATA housing's collider run its whole length: the joint between two of them caught the socket's mouth.
- **Cables no longer blow up in PhysX and in Newton's MuJoCo solver (Isaac Lab) at the steps robots are simulated with.** A cable's joints are stiff and its segments light: at 1/120 or 1/240 s most presets became non-finite. The PhysX and Newton layers now give every joint an armature, sized by the rule of Filaire's own MuJoCo model for a step of 1/120 s, and the Newton layer the damping that goes with it. In the open-source PhysX SDK 5.13 on CPU, 7 of the 30 presets stayed finite in a drop at 1/240 s without the armature, all 30 with it, from 1/120 s down; eight of them held at one end sag within 1 % of their own statics.
- **Slack and coiled cables start in the file's pose in those engines.** They move a cable by its joint angles, which the layers did not give, so every cable started straight, tens of centimetres from where the file puts it. The layers now hold each joint's angle (`PhysicsJointStateAPI`).
- The PhysX layer gives each cable's articulation the solver iterations it gave the links: PhysX solves an articulation with its own.
- **Plugs enter their sockets in PhysX.** PhysX computes a convex hull from a mesh's own points and drops what stands out of it by less than 0.0007 of their unit, 0.7 mm in metres, more than the play of a plug: 5 of the 27 plugs that are simply pushed in did. The PhysX layer now gives each hull its points in millimetres under a scale of 0.001, at most 64 of its own vertices: the same shape in the world, and all 27 enter at steps from 1/60 to 1/1000 s, the right way round only (open-source PhysX SDK 5.13, CPU).
- The sprung parts of the connectors have an armature in the PhysX layer, as in the Newton one. Pushed in and pulled, the RJ45, SATA, DisplayPort and LC latches hold the pull they are given for in the PhysX SDK (89, 20, 49 and 20 N, from 1/120 s); without it three of the four let go.
- Newton layer: contacts as hard as in Filaire's own MuJoCo model (`mjc:solref`, `mjc:solimp`) for Newton's MuJoCo solver, the one Isaac Lab uses. The 27 plugs enter their sockets there too, at 1/1000 s.

### Documentation

- docs/connectors.md and docs/limits.md: the lead-ins, and how far off its line a plug may be.
- The README names Isaac Lab and PhysX among the engines the files are run in, and links to how to use them in Isaac Lab.
- docs/usage.md: cables for training a robot, with their speed by number of segments. docs/openusd.md: why the layers hold an armature and starting angles. docs/limits.md: what has been simulated in PhysX and in Newton with MuJoCo Warp, with which settings, and what has not.

## [0.12.0b2] - 2026-12-29 (beta)

### Documentation

- docs/physics.md compares a coiled cord's rod with the coil itself, simulated turn by turn (`scripts/coil_model.py`; a short coil in the tests): bending and twist agree within 1 % while the turns are apart, the stretch within 4 % up to twice the length. docs/limits.md says what the rod leaves out: turns that catch, the extra bending stiffness while they touch, and the stretch at three times the length and beyond. The files do not change.

## [0.12.0b1] - 2026-12-25 (beta)

### Changed

- The fixed RJ45 jack, LC adapter and SATA device connector are as tall as the plug's housing, 0.06 mm (LC: 0.05 mm) above it, with a channel over the latch only. Their ceiling was the latch's height over the whole width (RJ45 1.6 mm, LC 1.05 mm, SATA 1.1 mm above the housing), so a latched plug left free tilted in it: 4.4° for the RJ45 and 7.0° for the LC with 15 cm of cable hanging, now 0.5° and 0.7°. Latching, holding and release are unchanged (`filaire sim-test`).
- `sata_data` no longer draws the coil layout (now slack 70 %, straight 30 %), and `--layout coil` is refused for flat cables more than 10 times stiffer edgewise than flatwise (SATA, ribbon, balance lead). Coiled flat on the ground, such a cable is bent about its stiff axis: a SATA cable held about 0.2 N·m there, sprang straight at over 30 m/s when dropped and failed the drop check. Servo leads (9 times) still coil.

### Added

- `filaire sim-test` checks the play of each latched plug (LC, RJ45, DisplayPort, SATA): seated on a free joint in a horizontal receptacle, with the weight of the plug and of 15 cm of its cable at its back, it must tilt no more than 1.5 × 2 c / L, c the cavity's clearance and L the housing's length in it (docs/physics.md).

### Fixed

- `filaire sim-test` checks the coil of a coiled cord again. Since 0.3.0b1, when the cord got straight leads at its plugs, it took the cord for a straight cable and measured the sag of a lead. The coil itself was right: its extension under its own weight is the one of spring theory.
- The simulation checks fail when MuJoCo resets an unstable simulation (its bad-acceleration warning). The state it resets to is finite, so a cable that had blown up could pass the drop check.

### Documentation

- Limits: a layout is a starting pose, not a resting one. The joints' springs are at rest straight, so slack and coiled cables move when simulated (a coiled USB-C cable unwinds by up to 34 cm in a 3 s drop); the drop check does not check that the layout is kept.
- `filaire generate --help` explains every option (units, defaults, accepted values and the command that lists them), each `--no-vary` aspect, and ends with examples and the link to the documentation. docs/usage.md gains `--out`, which it lacked; a test keeps the page and the command line in step and checks that the examples parse.

## [0.11.0b1] - 2026-12-18 (beta)

### Documentation

- Sources: the RJ45 latch's spring and strength, the DisplayPort button's spring and the BNC sleeve's quarter turn and friction now name their source (estimates, with what they rest on), and the source test requires every spring, strength and turn of the articulated connectors.
- Limits: a cable's sag in Newton depends on XPBD's iteration count (a limit of the solver, not of the file).

### Changed

- Supported Pythons are the tested ones, 3.11 to 3.14: the release checks run on 3.14 on Linux, Windows and macOS, and the classifiers list 3.11 to 3.14. Python 3.15 waits for `usd-core` wheels.

### Removed

- The per-aspect flags deprecated before 1.0: `--no-vary-length`, `--no-vary-layout`, `--no-vary-ends`, `--no-vary-color`, `--no-vary-stiffness`, `--no-vary-density`, `--no-vary-clearance`, `--no-vary-mating` and their `--vary-…` forms (now only `--no-vary ASPECTS` and `--nominal`).

## [0.10.0b1] - 2026-12-11 (beta)

### Added

- Two new connector families, articulated: DisplayPort (`dp`, standard, latching) and the SATA signal connector (`sata`, 7 positions, latching), with the presets `displayport` and `sata_data`. The DisplayPort plug's two latch arms are sprung bodies on `UsdPhysics.RevoluteJoint`s at their back, their hooks standing up through the shell, and its release button a sprung body on a `UsdPhysics.PrismaticJoint` whose stem presses both arms; its receptacle has the two latch holes, and the latch holds the published 49 N. The SATA cable connector's latch spring is fixed at its front, its two shoulders snapping up into depressions under the device connector's top cover, its tab pressed down to release it, as on a latching SATA connector (US 7083459 B1); its strength has no public figure and the check pulls with 20 N. The MuJoCo check `latch` presses a plug's release button where it has one.
- The RJ45 plug's latch is a body of its own: a tab on a `UsdPhysics.RevoluteJoint` about the housing's X axis at its root, held up by a torsion spring (an angular drive). The fixed RJ45 jack (`sockets.usdc`) is now its own: a bore with room for the latch and a recess its shoulder snaps into, with the published mating forces as before; the inline coupler is still derived from the plug's sections. The MuJoCo check `latch` takes a plug with no sprung ferrule (drawn back to its shoulder by 2 N) and a pull of its own: the RJ45 plug holds its published latch strength, 89 N, and comes out once the tab is pressed.
- The BNC plug's coupling sleeve is a body of its own, on a `UsdPhysics.RevoluteJoint` about the plug's axis (`Sleeve`, the slots and grip ridges); the body (pin, outer contact, crimp ferrule, boot) does not turn with it. The jacks, fixed and on a cable, are derived from the whole plug as before. The MuJoCo check `bayonet` now also turns the BNC sleeve by a hand in each jack: coupled, held at 20 N, off once turned back; a plug with no sprung ferrule is held by its slots alone.
- A fourth articulated connector: the ST fibre plug (IEC 61754-2, BFOC/2.5), a bayonet. Its coupling nut turns on a `UsdPhysics.RevoluteJoint` about the plug's axis, its wall cut with two slots (an entry, a quarter-turn arc, a notch); its ferrule slides on a sprung `UsdPhysics.PrismaticJoint`, the spring's force when mated drawn per plug in 7.8 to 11.8 N (aspect `mating`; an estimate, the FC and SC range, as the standard's public preview gives none). The fixed ST adapter (`sockets.usdc`) has a keyed barrel with two studs. New preset `fiber_st`. New MuJoCo check `bayonet`: pushed in, the nut turned a quarter turn, let go, the plug coupled with its spring near the drawn force, holds a 20 N pull, and comes off once the nut is turned back.
- A third articulated connector, and the first whose receptacle moves: the SC fibre connector (IEC 61754-4), push-pull. The plug's grip slides on its inner housing (`UsdPhysics.PrismaticJoint`, 1.8 mm between stops) and its ferrule on a spring whose force when mated is drawn in the standard's 7.8 to 11.8 N (aspect `mating`); the fixed SC adapter (`sockets.usdc`) has two latch arms, each a rigid body on a `UsdPhysics.RevoluteJoint` with a torsion spring, jointed to the static receptacle. Pulled by the cable, the plug stays; pulled by the grip, it comes out. New preset `fiber_sc`. New MuJoCo check `push_pull`. The Blender add-on anchors a static receptacle's joints to one of its colliders; the MuJoCo checks give a sprung latch's hinge an armature.
- A second articulated connector: the LC fibre plug (IEC 61754-20). Its latch is a lever on a `UsdPhysics.RevoluteJoint` about the housing's X axis, held up by a torsion spring (an angular drive); its ferrule slides on a sprung `UsdPhysics.PrismaticJoint`, the spring's force when mated drawn per plug in the standard's 5.0 to 6.0 N (aspect `mating`). It latches into a fixed LC adapter (`sockets.usdc`): the lug snaps into a window in the adapter's ceiling and holds the plug against the spring. New preset `fiber_lc`, a simplex Ø2 mm patch cord. New MuJoCo check `latch`: pushed in and let go, the plug latches at the mated position with its spring within 5 % of the drawn force, holds a 20 N pull, and comes out once its latch is pressed. A moving part's joint now has its own axis and anchor (`localPos0/1`), and a revolute joint's limits are written in degrees as UsdPhysics asks.
- An articulated connector: the FC fibre plug (IEC 61754-13), whose moving parts are bodies of their own. Its coupling nut turns on a `UsdPhysics.RevoluteJoint` and carries a real M8 × 0.75 internal thread; its ferrule slides on a `UsdPhysics.PrismaticJoint` whose linear drive is the spring. It screws onto a fixed FC adapter (`sockets.usdc`) with the matching external thread, and the ferrule's spring gives, mated, a force drawn per plug in the standard's 7.8 to 11.8 N (aspect `mating`). The threads' play is drawn in the usual fit, a 6H nut on a 6g barrel (ISO 965-1; aspect `clearance`). New preset `fiber_fc`, a simplex Ø3 mm patch cord (category Fibre optics), classed as an optical fiber cable for SimReady. New MuJoCo check `screw`: the plug screwed on by its nut with a hand's capped torque seats, its spring gives the drawn force within 5 %, and it comes off again. The Blender add-on turns the nut's and the ferrule's joints into constraints free on their one axis, with their limits and the ferrule's spring.
- Mating forces of the fixed receptacles (`sockets.usdc`), from datasheets (docs/sources.md): USB-C insertion 5 to 20 N, extraction 8 to 20 N; USB-A insertion 35 N max, extraction 10 to 35 N; HDMI A insertion 44.1 N max, extraction 9.8 to 38.2 N; RJ45 insertion 22 N max, extraction 9.8 N max with the latch pressed, 89 N min latched; C13 released from a C14 gauge at 50 N max. Written as `filaire:insertionForceMin/Max`, `filaire:extractionForceMin/Max` and `filaire:latchedExtractionForceMin`. Where both extraction limits are published (USB-C, USB-A, HDMI), each receptacle draws its extraction force uniformly between them (`filaire:extractionForce`, aspect `mating`, `--no-vary mating` for the middle). New MuJoCo check `extraction`: the plug, fully in, on a slide with that force as joint friction, breaks free within 5 % of it; docs/physics.md gives the MuJoCo settings.

### Fixed

- The latches of the RJ45, LC and SATA plugs, pressed to their lower limit, went through their housing's top (up to 2.7 mm on the RJ45). Each housing now has a pocket under its latch, and the latch's lower limit is where its tail meets the pocket's floor, low enough for its shoulders to clear the receptacle's catch: RJ45 -0.10 rad from rest (pocket 0.55 mm deep), LC -0.235 rad (1.25 mm), SATA -0.195 rad (0.8 mm). The MuJoCo checks pass as before.
- In a socket file written without physics, a fixed receptacle's moving parts (the SC adapter's latch arms) were under a typeless prim, which Blender's importer skips: they lost the receptacle's transform. They are now under an `Xform`.

## [0.9.0b1] - 2026-12-08 (beta)

### Changed

- CI: the engine checks use 0.5 m cables and run as four parallel jobs each for MuJoCo and Blender, so a release's checks take about a quarter of the 28 minutes they took (FIL-14); the checks themselves are unchanged.

## [0.8.0b1] - 2026-12-01 (beta)

### Added

- `generate --simready --author NAME --license ID`: each distinct asset of the pack also exported alone in NVIDIA's SimReady layout (profile Robotics-Prop 5.0.0, Isaac Sim's asset check), in `<out>/simready/`, with metadata, thumbnail and Wikidata category (primvaria-contract 0.6.0b1). Refused without author and licence.

## [0.7.0b1] - 2026-11-27 (beta)

### Documentation

- The README links to Primvaria's note on how standards are used; the pull request checklist gains a line for it.

### Added

- `generate --usdz`: also write the pack's file as one `.usdz` package, with the textures and files it references and its engine layers inside (`primvaria_contract.usdz`, primvaria-contract 0.5.0b1); off by default, so the output is unchanged. Each package passes OpenUSD's validators with their packaging rules and opens in Blender.
- Every material says what it is made of with a semantic label (`semantics:labels:material`, Primvaria contract section 5), as NVIDIA's SimReady profiles ask; the shared ground is labelled `ground` and rendered with its own grey material (`concrete`). Requires primvaria-contract 0.4.0b1. The jacket's physics material is labelled with its compound (`pvc`), the connectors' `plastic`, each look `plastic`, `clear_plastic` or `metal`.
- D-sub connectors in shell sizes A and B, DA-15 (`dsub15`) and DB-25 (`dsub25`), built as the DE-9:
  a female D insert on the cable, the male shell on the receptacle, contacts at 2.77 mm in two
  rows 2.84 mm apart. The D's width, the flange and the mounting holes come from a manufacturer's
  table for each shell size.
- DE-15 (`de15`, VGA): the high density D-sub, three rows of five contacts (2.29 mm pitch, rows
  1.98 mm apart) in shell size E, with the male shell and its pins on the cable side.
- M8 A-coded female cable connectors with 3 or 4 contacts (`m8a3`, `m8a4`, IEC 61076-2-104): an
  M8 × 1 coupling nut (SW9) around the insert. The insert's layout is not public: its diameter,
  the pin circle and the key are estimates, listed in `approximate`.
- Four presets: `vga` (DE-15 both ends, Ø 9 mm), `db25` (DB-25, Ø 8.4 mm), `da15` (DA-15 and an
  open end, Ø 6.9 mm) and `m8_sensor` (M8 female, 4 or 3 contacts, and an open end, Ø 4.5 mm).
  Diameters and weights from datasheets of common cables of each kind (Lapp LiYCY, StarTech VGA,
  Murrelektronik M8), see `docs/sources.md`; the moduli are estimates, as for every preset.
  29 connector families, 48 end variants, 24 presets.

### Changed

- `tests/test_contract.py`, `test_pack.py` and `test_golden.py` import the shared tests of primvaria-contract 0.3.0b1 (`primvaria_contract.testing`) instead of keeping a copy of them; the same tests run, one for one. Requires primvaria-contract 0.3.0b1.
- The code of the Primvaria contract comes from the new package primvaria-contract, which
  this generator now requires, instead of copies kept identical in the four generators.
  `contract`, `pack`, `ground` and `conformance` stay as modules of this package and give
  the same names as before, filled in with this generator's name and version: nothing
  changes for code that imports them or for `python -m filaire.conformance`. The contract
  tests on stages written by hand moved to primvaria-contract; `tests/test_contract.py`
  keeps the tests of this generator's files.
- `filaire.validate` (the OpenUSD validators) comes from primvaria-contract too, which this
  generator now requires at 0.2.0b1 or later; `python -m filaire.validate` works as before. Nothing changes: Filaire's copy was the one the shared module now follows for missing paths.
- CI runs at two levels. On a commit (push to main, pull request): the tests not marked
  `slow` on Ubuntu and Python 3.12 only, and the engine checks on two presets, the first one and one picked from the commit's hash (`.github/ci_presets.py`). Before a release and with the "Run
  workflow" button: every test, platform and Python, the oldest OpenUSD and every
  preset, as before. `release.yml` runs that full level first and releases nothing
  unless it passes. Tests of 8 s or more are marked `slow` (`pytest -m "not slow"` runs
  the others).

### Fixed

- The release workflow installs the package it has just built before writing the Blender add-on (`filaire blender-addon`); since the release runs the full CI first, the command was missing and 0.7.0b1 could not be published at the first attempt.

## [0.6.0b1] - 2026-11-24 (beta)

### Added

- A Newton layer beside every file with physics, `<file>_newton.usda` (contract section 9,
  a new engine layer): `newton:contactGap` on every collider, and a ±170° limit on each
  rotation between two segments. Newton 1.8 gives a generic joint a degree of freedom only on
  an axis with a limit, so without it a cable is rigid there. The files and their PhysX layers
  are unchanged; `python -m filaire.newton` checks the layers.
- `generate --engines LIST`: the engine layers to write (`physx`, `omniphysics`, `newton`,
  comma-separated, or `none`); by default all of them, as the four Primvaria generators do.

### Changed

- Newton layer: every segment's inertia is raised by the armature Filaire's MuJoCo model gives
  its joints (k (dt / 0.3)², dt = 1 ms); the mass is unchanged. Without it Newton's XPBD solver
  cannot hold the drives against a thin segment's inertia (about 1e-10 kg m²), and a USB-C
  sample held flat at one end drooped 7.9 times more than beam theory; with it, the cable holds
  its shape, its bend depending on XPBD's iteration count.

## [0.5.0b1] - 2026-11-20 (beta)

### Breaking changes

- A cable's materials, and a socket's, are inside it:
  `/World/Cables/<cable>/Looks/…` and `…/PhysicsMaterials/jacket`,
  `connector`, instead of `/World/Looks` and `/World/PhysicsMaterials`
  shared by the file. A cable referenced alone into another stage lost its
  colours and its friction; it now keeps them (PRV-40). The values are
  unchanged.

### Changed values

- `usb_c`: every cable lists the aspect `clearance` and records its USB-C
  extension's drawn opening; the extension's mass follows its opening
  (golden reference updated); the USB-C port of `sockets.usdc` records the
  scene's seed instead of 0.

- Receptacle clearances from published openings (FIL-10), per axis around
  the plug's outline: USB-C 0.05 → 0.045 mm across and 0.05 → 0.08 mm up
  and down (receptacle opening 8.34 × 2.56 mm), USB-A 0.08 → 0.25 and
  0.31 mm (opening 12.50 × 5.12 mm for a 12.00 × 4.50 mm plug). HDMI
  Type A and the 3.5 mm jack keep 0.05 mm, now sourced. The tongue or pins
  inside keep each family's clearance. A USB-C extension's receptacle is
  4 mg lighter: `measured:end_b_mass_kg` 0.0029647 → 0.0029604 kg in the
  `usb_c` golden reference.

- Every physical value of the catalogue now names its source (PRV-33), and
  the values that did not match theirs were corrected. Diameters: `power_c7`
  2 × Ø3.4 → 2 × Ø3.2 mm (H03VVH2-F 2 × 0.75 mm²), `ethernet` Ø6.0 → Ø5.4 mm
  (a Cat.6 patch cable), `hdmi` Ø7.0 → Ø7.3 mm, `speaker_wire` 2 × Ø3.2 →
  2 × Ø3.0 mm, `m12_sensor` Ø5.0 → Ø4.5 mm (PUR 4 × 0.34 mm²), `can_bus`
  Ø5.5 → Ø8.4 mm (a shielded 2 × 2 × 0.25 mm² PUR cable), the ribbon 0.90 →
  0.89 mm thick (3M 3365). Linear densities (g/m): `power_c13` 75–90 → 60–70,
  `power_c7` 30–40 → 32–40, `dc_barrel` 18–28 → 17–22, `usb_c` 30–45 →
  20–30, `usb_micro` 20–35 → 17–23, `usb_a_to_c` 25–40 → 18–26, `ethernet`
  40–55 → 30–36, `hdmi` 60–90 → 60–75, `xlr_mic` 50–70 → 40–56,
  `speaker_wire` 40–55 → 34–40, `m12_sensor` 35–50 → 28–36, `ribbon_idc`
  8–12 → 17–22, `can_bus` 40–55 → 68–80, `servo_lead` 4–7 → 6–7.5,
  `jumper_wire` 2–3 → 2.4–2.9, `battery_lead` 65–80 → 66–80, `balance_lead`
  11–16 → 18–23, `bnc_coax` 36–42 → 36–40, `coiled_handset` 10–15 → 9–12.
  A PVC jacket's friction 0.55 → 0.6 (soft plastic on concrete or wood).
  The moduli are unchanged: they stay estimates.
- A coiled cord records what was drawn for it: `variation:length_m` is the
  coil's length and `variation:linear_density_kg_per_m` the wire's density,
  instead of the axis length with its two leads and the density per metre of
  axis. Those two are now measured: `measured:axis_length_m` and
  `measured:axis_linear_density_kg_per_m`. The cable itself is unchanged; no
  other preset changes (PRV-34).

### Added

- Aspect `clearance` (FIL-10): a receptacle whose opening is published with
  a tolerance draws its own width and height, uniformly over it, and its
  cavity and colliders follow. Today the USB-C extension at the end of a
  `usb_c` cable (`variation:end_b_opening_m`) and the USB-C and USB-A ports
  of `sockets.usdc` (`variation:opening_m`, seed: the scene's).
  `--no-vary clearance` keeps the nominal opening.

- `filaire:clearanceWidth` and `filaire:clearanceHeight` on every mate
  frame: the clearance around the plug's outline, across its width and its
  height (FIL-10).

- `docs/sources.md` and `filaire/sources.py`: the source of every physical
  value (cable datasheets, a friction table, or an estimate with what it
  rests on), the range each source gives, and each connector family's
  published figures and approximate dimensions. `tests/test_sources.py` fails
  on a value with no source, on a value or a drawn cable outside its source's
  range, and when the page is not the module's tables (PRV-33).
- `CONNECTOR_RESTITUTION` in `filaire.catalog`: the connectors' restitution,
  0.2, was a number written in the export code.
- The conformance check (shared by the four generators) checks that an asset
  is whole on its own (contract, section 4): every relationship or connection
  inside an asset root (a material binding, a physics material, a joint's
  bodies) points inside it, in every variant (PRV-40).
- `tests/test_mate_frames.py`: on every connector of every preset, the plug's
  colliders reach its declared insertion depth along +Z of its MateFrame, and
  a receptacle's, on a panel or on a cable, start on the frame's plane
  (contract, section 8).
- The conformance check (`contract.conformance`, `python -m filaire.conformance`,
  shared by the four generators) checks sections 7 and 8 of the contract: a
  variant set and its variants are named in `snake_case`, have a default
  selection, and the set is one section 7 lists, with its meaning, for the
  asset's generator (`contract.VARIANT_SETS`); no variant changes what identifies the asset (its `assetInfo`,
  `primvaria:*` identity and semantic labels), each variant being selected in
  turn on a copy of the stage; a mate frame is an `Xform` named `MateFrame` or
  `MateFrame_<feature>`, inside an asset, in every variant; nothing is written
  under `primvaria:mate:*`, which is not in the contract yet (PRV-35).
- `generate --no-vary ASPECTS` and `--nominal`, as in the other generators of
  the suite: `--no-vary layout,color` keeps those aspects nominal, and an
  unknown aspect is refused. `--no-vary-layout`… still work, and are
  deprecated (PRV-35).
- `docs/variation.md`: how every drawn value follows its preset, and every
  preset's numbers, written from `filaire/declared.py` and the presets;
  `tests/test_distributions.py` draws 1500 cables of every preset and checks
  that each value stays in its range and follows its rule, and builds one
  cable of each preset to check that it records what was drawn (PRV-34).

- Reproducibility references (`tests/test_golden.py`, shared by the four
  generators): four cases of fixed preset, seed and options whose pack tables
  must give the same drawn and measured values on every Python and platform
  of the CI. Contract, section 6, rule 1 (PRV-32).

### Changed

- README and docs images rendered again with the sourced values of PRV-33
  (diameters, densities): the hero, the presets and plugs sheets, the social
  preview, and the coiled-cord and drop GIFs, simulated again.
- The README's hero image shows every preset as a 15 cm cable, in rows of
  three, framed close enough to see the connectors' details, on a plain
  blue-grey floor that dark and white jackets both stand out from
  (`scripts/readme_images.py`).
- `sim-test` places plug and receptacle by their MateFrames for the insertion
  and locking checks, instead of by their bodies' origins, where the frames
  are today: a frame moved in a file is now what the check tests.

## [0.4.0b1] - 2026-11-13 (beta)

### Breaking changes

- The PhysX schemas and attributes (`PhysxRigidBodyAPI`, `PhysxCollisionAPI`)
  are no longer in the files: they are a layer over each file,
  `filaire_<preset>_physx.usda` and `sockets_physx.usda`, to open instead of
  the file in Isaac Sim (`physx.py`, `python -m filaire.physx` to check a
  pack). The files hold plain OpenUSD and `UsdPhysics` only. The Blender
  add-on no longer reads its collision margin from a PhysX attribute (the
  margin is the same, 0.05 mm).

- Pack files (Primvaria contract): `cables.csv` and `summary.json` are replaced by
  `instances.csv` and `manifest.json`, the same in the four generators. The
  table is read back from the OpenUSD files, one row per asset: identity,
  aspects, `variation:<name>` and `measured:<name>` columns, then the
  generator's own; the former summary is the manifest's `summary`.
- The `filaire:preset` attribute of a cable and the custom data
  `filaire:preset`, `filaire:version` and `filaire:seed` on `/World` are gone:
  each cable has them as `primvaria:preset`, `primvaria:version` and
  `primvaria:seed` (Primvaria contract). `filaire:physics` stays.

### Added

- Semantic labels on every asset, with OpenUSD's `UsdSemantics.LabelsAPI`:
  `semantics:labels:class` (`cable` and the preset (`usb_c`)) and
  `semantics:labels:instance` (the asset's name). `instances.csv` gains a
  `classes` column and `manifest.json` lists the classes of the pack; the
  conformance check requires the labels (`contract.write_labels`,
  `contract.labels`).
- `python -m filaire.conformance` refuses engine data in a file (schemas and
  attributes of PhysX or OmniPhysics belong in an engine layer, contract
  section 9) and checks that an engine layer lies over the file it is named
  after and over nothing else. `contract.py` and `tests/test_contract.py`
  stay the same in the four generators.
- `examples/`: four short scripts, each explained by its own comments (a first
  pack and its ground truth, one aspect switched off, reading the file with
  OpenUSD alone, the sag and drop checks in MuJoCo); a test runs each one.
- Checking a preset against a real cable (`docs/physics.md`): the few
  published bending stiffness values, none of them by cable type, and a ruler
  test (Peirce's cantilever test) with the overhang each preset predicts.
- What was measured on each cable is written in the file as
  `primvaria:measured:<name>` (`cable_mass_kg`, `end_a_mass_kg`, `bending_stiffness_y_nm2`, `torsional_stiffness_nm2`, `segments`…).
- `python -m filaire.conformance` also checks every pack it finds: the table must
  say what the files say. `pack.py` and `tests/test_pack.py` are shared by the
  four generators.
- Ground truth of the variation, in the file (Primvaria contract, variation
  model): `primvaria:variation:aspects`, the aspects that were switched on, and
  one `primvaria:variation:<name>` per drawn value (`length_m`, `nominal_length_m`, `layout`, `end_a`, `end_b`, `color`, `youngs_modulus_pa`, `linear_density_kg_per_m`).
  `python -m filaire.conformance` requires the aspects on every asset.
- `CONTRIBUTING.md`, issue templates (bug report, cable or connector request),
  `SECURITY.md` and `CITATION.cff`.
- Primvaria OpenUSD contract, version 0
  ([docs/contract.md](https://github.com/drscaon/primvaria/blob/main/docs/contract.md)):
  every cable and every socket is an asset any tool can find without knowing Filaire: a model of kind `component` with `assetInfo` (name,
  identifier, version) and the attributes `primvaria:contract`,
  `primvaria:generator`, `primvaria:version`, `primvaria:preset` and
  `primvaria:seed`; `/World` is an `assembly`, `/World/Cables` and `/World/Sockets` are groups; a socket is not drawn, so its preset is its connector family and its seed 0.
- `python -m filaire.conformance`: checks files against the contract (stage
  units, model hierarchy, identity). Run in the tests and, in CI, on every
  preset.

### Changed

- The README's table of outputs says that `instances.csv` holds each asset's classes, with a link to the
  semantic labels.
- The README is a third of its former length; the detail moved, unchanged, to
  `docs/`: `usage.md`, `connectors.md`, `openusd.md`, `physics.md`,
  `limits.md`, `development.md`.
  [primvaria.com/filaire](https://primvaria.com/filaire/) is built from these
  files.
- Continuous integration runs the checks shared by the four generators
  (Primvaria's reusable workflow).

### Fixed

- `filaire list` no longer fails on a console that is not UTF-8 (cp1252:
  Windows with redirected output, Git Bash): a sign the console lacks is
  printed as `?`.

## [0.3.0b1] - 2026-11-11 (beta)

### Breaking changes

- Python 3.11 or later (was 3.10): MuJoCo 4 requires it, and Python 3.10 reached
  its end of life in October 2026.
- `usd-core` 26.5 or later (was 24.0): the OpenUSD validators do not load from
  earlier wheels (25.5 lacks the validator libraries, 25.8 and 25.11 the
  UsdPreviewSurface definitions), and 24.x has no `UsdValidation` at all. A CI
  job runs the tests on exactly 26.5.
- MuJoCo 4 (`mujoco>=4.0`, was 3.2) for the `sim` and `dev` extras; MuJoCo 3 is no
  longer supported.
- The ground and physics scene are the same in every Primvaria project (`ground.py`, the
  same file in each): `/World/PhysicsScene`, gravity 9.81 m/s² along −Z; `/World/Ground`,
  a 2 cm box (`UsdGeom.Cube`) whose top is z = 0, covering the content with 0.5 m to
  spare, rendered, no PhysX attributes; `/World/GroundMaterial`, static friction 0.6,
  dynamic 0.5, restitution 0.1. A test checks every generated file against it.
  Filaire's ground had PhysX contact offsets, a 1 m margin and no physics material,
  and the MuJoCo floor copied each cable's friction; it now takes the file's ground.

### Added

- `python -m filaire.validate FILE_OR_FOLDER...`, as in the other Primvaria projects:
  every OpenUSD validator on each file, exit 1 on any error or warning; CI uses it.
  Each file is now also checked as authored (its default variant selections), not
  only once per end variant.
- `bnc_coax` (new Lab category): a stiff 50 Ω coaxial lead (RG-58, Ø4.95 mm) with BNC
  plugs, a BNC jack on an extension, or a stripped end. The `bnc` family is the first
  **bayonet**: the plug goes on with its slots over the jack's two studs, then turns a
  quarter turn to lock.
  - Receptacles of a bayonet keep clear of everything the plug sweeps, pushed in then
    turned (`twist` on a connector spec); the studs are what is left.
  - `locked()` checks it geometrically, and `filaire sim-test` in MuJoCo: pushed in,
    turned 90°, pulled with 5 N, the plug stays in; not turned, it comes out.
  - The locking turn is authored on the mate frames (`filaire:lockTwist`).
- Robotics and drones: four presets and six connector families.
  - `servo_lead`: a 3-wire flat lead (brown, red, orange or black, red, white), with a
    3-way 2.54 mm servo plug keyed by a rib; at the other end a servo extension
    (3 pins), cut or stripped. Fixed receptacle: a servo port, 3 pins in a slot.
  - `jumper_wire`: 2.54 mm jumper pins (`pin_m`) and sockets (`pin_f`), in any
    combination; receptacles: a breadboard contact and a header pin. The new
    `square` keying: square pins go in at every quarter turn.
  - `battery_lead`: a red and black silicone figure-8 lead with a high-current DC plug
    (3.5 mm bullets, 7.2 mm apart, 60 A class), female on the battery side, male on
    an extension or on a board.
  - `balance_lead`: a 5-wire 2.5 mm balance lead (4S), black and four red, into a
    charger or BMS header.
  - `can_bus` (Industrial): a CAN bus cable with D-sub 9 (DE-9, shell size E) female
    plugs, a male one on an extension, or a stripped end.
- Wire colours: flat and figure-8 presets can give each wire its own jacket colour
  (`stripes`): the servo, battery and balance leads, and the ribbon's red wire 1.
- A silicone jacket (friction 0.9), for the battery and balance leads.
- CI job: the OpenUSD validators on every preset, with and without physics
  (was three sample files).

### Changed

- README: Isaac Sim note on the length of the cable articulations (up to 400 links)
  and `--max-segments`.
- README hero image: the cables 30 to 50 cm long, in two columns stacked by their
  own width, seen from closer (about twice the scale), so the connectors show.
- MuJoCo drop check: the same stiff contacts as the multi-cable scene (time constant
  max(4 dt, 2 ms) instead of MuJoCo's 20 ms). The light plugs of thin leads (a few
  grams per metre) rested up to 2 mm into the floor with the default.
- Coiled handset cord: a straight lead of bare wire (4–8 cm, drawn per end) between
  each RJ9 plug and the coil, as on real cords, instead of coil right up to the plug.
  The coil opens out of the lead over about one coil diameter. The leads are physical
  too: their joints bend and twist like the wire and do not stretch, their segments
  weigh and collide as the wire. New `filaire:coil:coiledLength` and
  `filaire:coil:leads`; `filaire:length` is the whole axis (coil and leads).
- Coiled cords: the axial joints are limited (`PhysicsLimitAPI` on `transX`, read by the
  MuJoCo and Blender importers): from 0, as a close-coiled cord does not compress (its
  turns touch), to the stretch at which the wire is straight. Without it a released
  coil sprang back shorter than its rest length.
- `coarsen` (fewer, longer links for fast simulation) puts springs in series joint by
  joint, so a cord whose joints differ (a coil and its leads) keeps its stiffness.
- `scripts/drop_gif.py`: six 1.5 m cables, the coiled cord among them, dropped in very
  different orientations (yaw, pitch and roll) onto a steel swing-set frame instead of
  a bar; obstacles take an optional friction, colour and metalness. New
  `scripts/coil_gif.py`: a coiled cord pulled down and let go. README animations
  re-rendered.
- README images: a factory floor (grey concrete; saw-cut joints and a lane line in the
  animations) instead of the plain sand-coloured floor.
- Connector looks, closer to the real parts (visual only: the colliders, masses and
  insertion results do not change):
  - panel receptacles: a metal shell around the opening of USB-C, USB-A, micro-USB,
    HDMI, RJ45, XLR and M12 ports, in a dark device face instead of a white block;
    power inlets (C14, C8) in black with metal pins; DC jacks black with a metal
    centre pin; the IDC header black with gold pins; wall sockets stay white;
  - the tongue or insert inside a receptacle has its own colour;
  - the 3.5 mm plug gets its two black insulator rings (tip, ring, sleeve);
  - RJ45 and RJ9 plugs are clear plastic (`opacity` and `ior` in UsdPreviewSurface);
  - bare metal pins on the CEE 7/7 and Europlug plugs, the Europlug's with their
    insulated sleeves; metal pins in the male XLR and M12 receptacles; XLR and M12
    plugs show a black insert inside their metal rim or coupling nut.
- Blender import: faces whose authored normals are all their own face normal are
  marked flat (`filaire.blender.physics.flat_where_flat`, run by the add-on hook and
  `scripts/render_blender.py`). Blender imported them smooth, and Cycles shaded the large
  flat faces next to curved ones with dark streaks (white wall sockets looked dirty).
- README images re-rendered with these looks (hero, presets, every connector
  family, social preview), and a paragraph on the looks in the Connectors
  section. `scripts/render_blender.py` renders clear plastic as transmission
  (Blender reads UsdPreviewSurface opacity as alpha).
- README: the same header as the other Primvaria projects (PyPI and suite
  badges), an Engines table matching the suite's engine matrix, and links to
  primvaria.com.

## [0.2.0b1] - 2026-10-29 (beta)

First release on PyPI; USB Micro-B and DC barrel connectors, a Blender add-on.

### Added
- Connector families: USB Micro-B (`usb_micro`, keyed by its trapezoid) and
  coaxial DC barrels 5.5 × 2.1, 5.5 × 2.5 and 4.0 × 1.7 mm (`dc5521`,
  `dc5525`, `dc4017`), each with a jack on a cable and a fixed jack: 17
  families, 28 end variants.
- Presets `dc_barrel` (DC power cord, figure-8) and `usb_micro` (USB-A to
  Micro-B): 14 presets.
- `fits(plug, angle, socket=other)` tests a plug against another family's
  receptacle: a 5.5 × 2.5 mm plug goes loosely onto a 5.5 × 2.1 mm jack, the
  reverse is stopped by the thicker pin.
- A Blender add-on (`filaire blender-addon`, a Blender 4.4+ extension, also
  attached to releases), adapted from Quincaillerie's: on File > Import >
  USD, every segment and connector becomes a rigid body (origin at its
  centre of mass, compound of the USD capsules, boxes and convex hulls,
  mass, friction, margins), the cable joints Generic Spring constraints with
  the drives' stiffness and damping, the connectors' fixed joints Fixed
  constraints; 4000 substeps per second.
- `filaire blender-test`: the drop check in Blender through the add-on, and
  `--mode naive` (rigid bodies set by hand) for comparison. CI runs it on
  every preset.
- `--no-physics` (`write_outputs(…, physics=False)`): visual assets only, one
  mesh per cable, no rigid bodies, colliders, joints, physics scene or ground.
- `filaire.validate.validate()`: every OpenUSD `UsdValidation` validator on
  each end variant; the tests and the CI smoke test require no issue.
- README: hero with every preset, a labelled sheet of the 14 presets and of
  the 17 connector families (each plug on its cable in front of its
  receptacle), on a warm wood surface where grey cables stand out.

### Changed
- Released on PyPI (`pip install filaire`) by the release workflow, through Trusted Publishing.
- README images and links use absolute URLs, so that they show on PyPI; the README links to
  Primvaria, the suite the project belongs to.
- One visual mesh per rigid body: a connector's shell, body, cores and
  copper are one mesh with a GeomSubset per material (displayColor per
  face), so every DCC imports one object per body. Crease normals on every
  visual mesh (smooth tubes, sharp connector edges).
- Every body carries `PhysxRigidBodyAPI` (solver iterations) and every
  collider `PhysxCollisionAPI` (contact and rest offsets), for Isaac Sim.
- The ground is a collision box whose top face is at z = 0, instead of a
  plane mesh.

### Fixed
- On tight curves the rigid segments were as long as the arc they stand
  for, so neighbouring segments overlapped by up to 0.4 mm at their joint;
  each segment now spans the chord between its two joints (its mass is
  still that of the arc).

## [0.1.0b1] - 2026-10-24 (beta)

First beta.

### Added
- 12 cable presets in 5 categories: Power (`power_c13`, figure-8
  `power_c7`), Data (`usb_c`, `usb_a_to_c`, `ethernet`, `hdmi`), Audio
  (`audio_jack`, `xlr_mic`, `speaker_wire`), Industrial (`m12_sensor`,
  `ribbon_idc`), Telephone (`coiled_handset`).
- 13 connector families (USB-C, USB-A, HDMI A, RJ45, RJ9, 3.5 mm jack, IEC
  C13/C14, IEC C7/C8, CEE 7/7, Europlug, XLR3, M12 A-coded, IDC 2 × 5) with
  male and female contacts kept apart from the geometric role. Receptacles
  (fixed, and on a cable for extensions and couplers) are derived from the
  plugs layer by layer with a clearance; the keying is found from the
  geometry. Published dimensions where found, the others marked approximate.
- End variants: any connector plug or receptacle on a cable, a clean cut or
  a stripped end with the cores out, on each end independently
  (`--end-a`, `--end-b`; 21 variants), all authored as OpenUSD variant sets.
- Cables 1 m long by default (`--length`, or `--length preset` for retail
  lengths), lying straight, slack or coiled on the floor (`--layout`);
  `--color`, `--modulus`, `--max-segments`; one random stream per aspect
  (`--no-vary-…`).
- Rod model: rigid segments with twist and bending springs from the
  cross-section (round, figure-8, flat ribbon) and an effective modulus;
  coiled cords as helical springs with an axial spring. Exported with
  UsdPhysics: rigid bodies, D6 joints with drives, articulation root,
  convex collision parts, mate frames; fixed receptacles in `sockets.usdc`.
  `cables.csv` and `summary.json`.
- MuJoCo checks (`filaire sim-test`), read from the OpenUSD files: drop,
  cantilever sag against beam theory, coil extension against spring theory,
  insertion and keying at 0°, 90° and 180°.
- `filaire preview` (top view) and `filaire connectors` (plug faces and
  receptacles), with matplotlib; `filaire list`, `filaire ends`.
- Several cables in one MuJoCo scene, colliding with each other and with
  static obstacles (`filaire.sim.mujoco_model.scene_model`).
- README with results, Blender renders, an animated drop of five cables onto
  a bar (simulated in MuJoCo), logo and GitHub social preview
  (`docs/images/social_preview.png`); scripts to rebuild the images.
- Test suite (pytest), lint and format (ruff), continuous integration with
  the MuJoCo checks of every preset, release workflow, Dependabot, GitHub
  Flow `pre-push` hook.
