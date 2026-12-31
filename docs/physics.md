# Physics: model and checks

The rod model, the Blender add-on, the MuJoCo and Blender checks with their results, and how to check a preset against a real cable.

Part of the [Filaire](../README.md) documentation.

## Physics model

- **Rod.** The cable is a chain of N rigid segments (length ≈ 1.5 cable
  widths, at most 400 per cable). Consecutive segments share a joint at
  their common end point with three rotational springs: twist `G·J / L`,
  bending `E·I_y / L` and `E·I_z / L`, the discrete Kirchhoff rod. `E·I` and
  `G·J` come from the cross-section (polygon second moments, so a flat
  ribbon is a hundred times softer across its thickness than across its
  width) and an effective modulus drawn per cable; `G = E / (2 (1 + ν))`,
  ν = 0.45. The rest shape is straight, and a slack cable is a deformed state
  of it. A coiled cable is at rest in its coil, as one that has taken the shape
  it was stored in: the two frames of each joint coincide in the pose the file
  gives, which is where `UsdPhysics` puts a spring's rest.
- **Coiled cords** are modelled along their axis, as a helical spring seen
  as a rod (Wahl's close-coiled formulas): bending `2 E I p / (π D (2 + ν))`,
  twist `E I p / (π D)`, and an axial spring `4 G J / (π D³ n)` shared by
  free `transX` joints, limited (`PhysicsLimitAPI`) from 0 (a close-coiled cord
  does not compress: its turns touch) to the stretch at which the wire is
  straight. The coil itself is in the visual mesh only
  ([why, and what it costs](#the-rod-against-the-coil-itself)). As on a real
  handset cord, each plug is on a straight lead of bare wire (4–8 cm, drawn
  per end, added to the coiled length): there the joints bend and twist like
  the wire (`E I`, `G J`), do not stretch, and the segments weigh and collide
  as the wire; the coil opens out of the lead over about one coil diameter.
- **Masses** from the linear density; connectors from the volume of their
  parts and an effective density; inertia tensors from the meshes.
- **Mating forces.** A fixed receptacle in `sockets.usdc` carries the
  mating forces its datasheet publishes, in N (`filaire:insertionForceMin`,
  `…Max`, `filaire:extractionForceMin`, `…Max`, and for a latching RJ45
  plug `filaire:latchedExtractionForceMin`), and, for USB-C, USB-A and
  HDMI, whose extraction force is published with both limits, the one drawn
  for it (`filaire:extractionForce`, also `primvaria:variation:extraction_force_n`).
  The plug's contact springs are not in the geometry, so the force is not
  produced by contact: an engine gives it to the plug's slide out of the
  receptacle as a joint friction. In MuJoCo, a slide joint with
  `frictionloss` equal to the force and a nearly hard friction constraint,
  `solreffriction="0.0002 1"` and `solimpfriction="0.9999 0.9999 0.001 0.5 2"`
  (the defaults let the plug creep out under a fraction of the force); the
  `extraction` check below does exactly this. Insertion force, the other
  families, wear over mating cycles and receptacles on a cable are not drawn
  yet.

## Blender

Blender's USD importer reads geometry and materials but ignores UsdPhysics:
imported as is, a cable is a heap of loose tube pieces and its connectors
fall off (see the comparison below). The add-on, adapted from
Quincaillerie's, sets the physics up once and for all:

1. `filaire blender-addon` writes `filaire_physics.zip`.
2. In Blender (4.4 or later): Edit > Preferences > Get Extensions > Install
   from Disk, pick the zip.
3. File > Import > Universal Scene Description, as usual: every segment and
   connector gets its rigid body, every joint its constraint. Press Play.

On import it moves each body's origin to its centre of mass (Blender uses
the origin as centre of mass), makes its collision shape a compound of the
USD shapes (capsules, boxes and convex hulls rebuilt from the file), sets
mass, friction and small collision margins, turns the cable joints into
Generic Spring constraints with the USD drives' stiffness and damping
(translations locked; a coiled cord's axial spring kept) and the connectors'
fixed joints into Fixed constraints, revolute and prismatic joints (an FC plug's nut and
ferrule) into Generic Spring constraints free on their one axis, with its limits and drive, and runs the rigid body world at 4000
substeps per second for the light segments.

Without installing it, the same add-on runs as a script: this opens Blender on
a file, its physics set up.

```bash
filaire generate --preset usb_c
filaire blender-addon --out filaire_physics.py
blender -P filaire_physics.py -- output/usb_c/filaire_usb_c.usdc
```

Bullet takes a spring's rest position from the first frame, so in Blender a
slack cable keeps the shape it was generated in as its rest shape, where the
file and the other engines say straight.

## MuJoCo checks

`filaire sim-test output/<preset>` reads the OpenUSD files back (not the
generator's objects) and runs, on CPU:

| Check | What | Pass when |
|---|---|---|
| drop | the first cables, with their selected ends, lifted 1 cm and dropped for 3 s in their authored layout (a starting pose, not a resting one: [Limits](limits.md)) | finite, ground penetration below half the cable radius after the impact, all bodies slower than 5 cm/s at the end |
| sag | a sample of the cable clamped at one end, sagging ≈ 10 % of its length under its own weight; `E·I` read back from the joint drives | tip deflection within 5 % of `w L⁴ / (8 E I)` |
| coil | coiled cords: the coil hanging from its top | extension within 5 % of `W / (2 k)` |
| insertion | each plug pushed along its axis (5 N max) into the fixed receptacle and the receptacle on a cable, at 0°, 90° and 180°; contacts as hard as the Newton layer says (`mjc:solref`, 2 ms) | goes fully in at the angles its keying allows, stopped before 60 % of the depth at the others |
| off line | the same plugs, in the fixed receptacle, held 0.2 mm to a side with the tip leaning 1° further that way and turned by 1°, by a hand on springs (2000 N/m to its sides, 2 N·m/rad in its wrist); pushed with 5 N at most; from two opposite sides | goes fully in (95 % of the depth) |
| extraction | receptacles with a drawn extraction force: the plug, fully in, on a slide with that force as joint friction, pulled with a force rising to it in 5 s | breaks free (10 mm/s) within 5 % of the drawn force |
| lock | bayonets: pushed fully in, turned by the locking angle (0.05 N·m max), then pulled back with 5 N; and pulled without the turn | turned, stays more than 90 % in; not turned, comes out |
| latch | articulated plugs (LC, RJ45, DisplayPort, SATA): the housing on a free slide, its latch, release button (DisplayPort) and ferrule (LC) read from the file; pushed in (force rising to 15 N), let go in 0.3 s, drawn back with 2 N, pulled with up to 20 N (RJ45 and DisplayPort: their published latch strengths, 89 N and 49 N), then the latch pressed (30 mN·m; DisplayPort: its button pressed with 5 N) and pulled with 3 N; stiff contacts (0.5 ms) | latched within 0.2 mm of the mated position (RJ45: where 2 N draws it), the ferrule's spring (LC) within 5 % of the drawn force, held within 0.5 mm, out once pressed |
| play | the latched plugs (LC, RJ45, DisplayPort, SATA): seated in the fixed receptacle on a free joint, its moving parts on their joints, the mating axis horizontal and its top up, as a jack in a wall; a downward force of its own weight and that of 15 cm of its cable at 20 mm behind the mate frame for 1 s; stiff contacts (0.5 ms) | tilts no more than 1.5 × 2 c / L (c the cavity's clearance each side, L the housing's length in the receptacle) and stays in within 0.5 mm |
| push-pull | articulated push-pull plugs (SC): the inner housing on a free slide, its grip and ferrule and the adapter's two latch arms read from the files; the grip pushed in (up to 20 N), let go in 0.3 s, the housing pulled with up to 20 N, then the grip pulled with up to 15 N | latched within 0.2 mm, the ferrule's spring within 10 % of the drawn force, held within 0.5 mm, out by the grip |
| bayonet | articulated bayonet plugs (ST; BNC in its fixed jack and the one on a cable): the body on a free slide, its nut or sleeve and its ferrule read from the file; pushed in (20 N), the nut turned a quarter turn by a hand (a speed servo, 1 turn/s, torque capped at 0.05 N·m), let go in 0.3 s, pulled with 20 N, then pushed, the nut turned back and the plug pulled with 5 N; stiff contacts (0.5 ms) | coupled within 0.2 mm, the nut within 10° of a quarter turn, the ferrule's spring (if any) within 10 % of the drawn force, held within 0.5 mm, off once the nut is turned back |
| screw | articulated plugs (FC): the body on a slide ending at the mated position, the nut turned by a hand (a speed servo, 1.5 turn/s then 0.25 turn/s over the last 0.3 mm, torque capped at 0.05 N·m) while 1 N pushes; then the same torque the other way while 1 N pulls; stiff contacts (0.5 ms) | seats, the ferrule's spring within 5 % of the force drawn for it, comes off |

For speed, the drop test simulates the cable with at most 60 links (groups
of segments merged, springs in series, same `E·I`) and without the twist
hinge: in generalised coordinates a chain's mass matrix is dense and a step
costs the cube of its joints. Each joint gets an armature (added inertia)
and critical damping so that stiff, light links stay stable with a 1 ms
step; neither changes a static equilibrium, which is what the sag and coil
checks compare. An end's moving parts (an FC plug's nut and ferrule) are
child bodies of the end on their own joints, with the same kind of armature.

The screw check drives the nut as a hand would, at a speed with a capped
torque, not with a torque switched on and off: each switch-on spins the light
nut (1.8 g) up within a step and slams the thread, and stiff contacts then lock
a preload of hundreds of newtons that the same torque cannot undo. The seat is
the slide's end (the shoulder also meets the adapter's face), because a seat
made by contact alone locked the thread at random in MuJoCo; on an FC plug
screwed by hand, the ferrule's spring measures 3 % under the drawn force (the
contacts' compliance), within the check's 5 %.

The latch check lets go of the plug over 0.3 s, as a hand does: released at
once, the compressed spring throws the 0.7 g plug back at over 1 m/s and the
lug skips the window. MuJoCo's `MjSpec` reads a hinge's range in degrees, the
file in radians (as SI), so the checks convert it. In the checks, a sprung
latch's hinge gets an armature of 1e-8 kg·m²: an arm of a few tens of
milligrams otherwise chatters under the stiff contacts and lets its hook slip.

![Six cables dropped onto a steel frame, simulated in MuJoCo](https://raw.githubusercontent.com/drscaon/filaire/main/docs/images/drop.gif)

*Power cord, coiled handset cord, Cat 6, USB-C, 3.5 mm jack and M12 sensor
cable (1.5 m; the coiled cord 35 cm of coil), dropped together onto a steel
swing-set frame from different heights and in very different orientations
(flat or steep, across or along the beam, turned about their own axis). The
power cord and the coiled cord land across the beam and stay there, the coil
stretched by its own weight; the others hit an end first, glance off the beam
or a leg and pile up on the floor. Simulated in MuJoCo from the OpenUSD files
(rest shape straight, up to 60 links per cable, 0.5 ms step), rendered in
Blender:
[`scripts/drop_gif.py`](https://github.com/drscaon/filaire/blob/main/scripts/drop_gif.py).*

![A coiled handset cord pulled and let go, simulated in MuJoCo](https://raw.githubusercontent.com/drscaon/filaire/main/docs/images/coil.gif)

*A coiled handset cord hangs from its top plug, a gripper pulls the bottom
plug 45 cm down and lets go. Nothing is scripted after the release: the coil
springs back on its axial spring, cannot shorten past its touching turns,
bounces a few times and settles on its hanging length. Simulated in MuJoCo
from the OpenUSD file, rendered in Blender:
[`scripts/coil_gif.py`](https://github.com/drscaon/filaire/blob/main/scripts/coil_gif.py).*

### The rod against the coil itself

A coiled cord is a rod, not a helix, to stay light enough to simulate and
loadable by any engine that reads `UsdPhysics` joints. 25 cm of coil is 85 turns
of wire. The whole cord is 24 bodies as a rod; its coil alone would be 1,020, at
12 links per turn, and in MuJoCo a step costs about the cube of a chain's joints.

[`scripts/coil_model.py`](https://github.com/drscaon/filaire/blob/main/scripts/coil_model.py)
winds that chain, with the bending and twist of the bare wire at each joint and
nothing of the coil's formulas, and puts the same loads on both (MuJoCo 4.2.0,
28 December 2026, 2.8 mm wire on a coil of 8.5 mm):

| | The rod, against the coil itself |
|---|---|
| Pulled to 1.2, 2, 3 and 5 times its length | stretches 1 %, 4 %, 9 % and 21 % too far |
| Bent to a radius of 100, 50 and 30 mm, turns apart | stiffness within 1 % |
| Twisted by 10° per turn, either way | stiffness within 1 % |
| Bent to the same radii, turns touching | too soft: the coil has 1.6 to 1.7 times its stiffness |
| One MuJoCo step, on one CPU core | 0.2 ms, against about 3 s |

The turns come apart when the cord is pulled or hangs. In a cord at rest they
touch: it bends about its inner side, where the turns press on each other, and
has to open on the outer side, which the rod does not model.
[Limits](limits.md) lists the rest. A coil of 4 turns is compared on every
commit (`tests/test_sim.py`).

### Results

`filaire generate --preset <p> --count 3` (1 m cables, seed 1) then
`filaire sim-test output/<p> --cables 3`, one CPU core, MuJoCo 4.0.1
(November 2026, with the values of [Sources](sources.md)):

| Preset | Segments | `E·I` (N·m²) | Mass with ends (g) | Drop (max speed, penetration) | Stiffness check | Insertion |
|---|---|---|---|---|---|---|
| `power_c13` | 104 | 0.0049–0.0078 | 99–167 | 3/3 (0.003 m/s, 0.01 mm) | sag −0.8 % | C13 panel + inline, CEE 7/7 ✓ |
| `power_c7` | 104 | 0.00052–0.00083 | 49–67 | 3/3 (0.001 m/s, 0.00 mm) | sag −0.8 % | C7, Europlug ✓ |
| `dc_barrel` | 139 | 0.00016–0.00026 | 24–28 | 3/3 (0.001 m/s, 0.01 mm) | sag −0.8 % | three DC jacks ✓ |
| `usb_c` | 167 | 0.0005–0.00087 | 32–35 | 3/3 (0.007 m/s, 0.03 mm) | sag −0.8 % | USB-C panel + inline ✓ |
| `usb_a_to_c` | 175 | 0.00041–0.00071 | 30–32 | 3/3 (0.008 m/s, 0.02 mm) | sag −0.8 % | USB-A, USB-C ✓ |
| `usb_micro` | 190 | 0.00029–0.00051 | 27–28 | 3/3 (0.010 m/s, 0.02 mm) | sag −0.8 % | USB-A, Micro-B ✓ |
| `ethernet` | 123 | 0.0033–0.005 | 44–51 | 3/3 (0.005 m/s, 0.02 mm) | sag −0.8 % | RJ45 latched at 0.033 mm, held at 89 N (−0.20 mm), released when pressed; inline ✓; play 0.49° (allowed 0.74°) ✓ |
| `hdmi` | 91 | 0.011–0.018 | 87–93 | 3/3 (0.003 m/s, 0.02 mm) | sag −0.8 % | HDMI panel + inline ✓ |
| `audio_jack` | 190 | 0.00022–0.00039 | 20–22 | 3/3 (0.007 m/s, 0.02 mm) | sag −0.8 % | 3.5 mm panel + inline ✓ |
| `xlr_mic` | 111 | 0.0013–0.0024 | 134–137 | 3/3 (0.018 m/s, 0.01 mm) | sag −0.8 % | XLR3 panel + inline ✓ |
| `speaker_wire` | 111 | 0.00032–0.00056 | 39–40 | 3/3 (0.015 m/s, 0.02 mm) | sag −0.8 % | (stripped / cut ends) |
| `m12_sensor` | 148 | 0.001–0.0016 | 52–54 | 3/3 (0.009 m/s, 0.01 mm) | sag −0.8 % | M12 ✓ |
| `ribbon_idc` | 52 | 0.00011–0.00017 | 24–26 | 3/3 (0.004 m/s, 0.00 mm) | sag −0.8 % | IDC ✓ |
| `coiled_handset` | 66 | (coil) | 108–114 | 3/3 (0.001 m/s, 0.00 mm) | sag −0.8 % | RJ9 ✓ |
| `fiber_fc` | 222 | 0.00016–0.00028 | 20 | 2/2 (0.005 m/s, 0.01 mm) | sag −0.8 % | FC screwed on in 3.9 turns, spring −3.2 %, off ✓ |
| `fiber_lc` | 250 | 0.000031–0.000055 | 5.7–5.9 | 3/3 (0.003 m/s, 0.02 mm) | sag −0.8 % | LC latched at 0.042 mm, spring +0.1 %, held at 20 N, released ✓; play 0.68° (allowed 1.32°) ✓ |
| `fiber_sc` | 222 | 0.00016–0.00028 | 14.6–14.7 | 3/3 (0.004 m/s, 0.02 mm) | sag −0.8 % | SC latched at −0.032 mm by 2 arms, spring −7.0 %, held at 20 N, out by the grip ✓ |
| `fiber_st` | 222 | 0.00016–0.00028 | 20.6–20.8 | 2/2 (0.006 m/s, 0.007 mm) | sag −0.8 % | ST coupled at 0.0 mm, nut turned 90.5°, spring −3.3 %, held at 20 N, off ✓ |
| `displayport` | 91 | 0.011–0.018 | 74–76 | 2/2 (0.003 m/s, 0.003 mm) | sag −0.9 % | DisplayPort latched at 0.04 mm, held at 49 N (−0.03 mm), out by its button ✓; play 0.80° (allowed 1.21°) ✓ |
| `sata_data` | 79 | 0.00027–0.0005 (flat) | 24–25 | 2/2 (0.000 m/s, 0.001 mm) | sag −0.8 % | SATA latched at 0.014 mm, held at 20 N (−0.03 mm), out by its tab ✓; play 0.97° (allowed 1.47°) ✓ |

Every keyed connector was stopped at 90° and 180° (at most 12 % of its
depth, the IDC socket's flat face entering a little before its key meets the
header), every reversible one went in at 180°, the 3.5 mm jack at every
angle, like the DC barrels. The sag is 0.8 % under the linear beam formula for every cable: the
geometric nonlinearity of a 10 % deflection, the same for all since the
sample length is scaled to the stiffness. Generation takes 1–4 s per
preset (3 cables), the checks 15–45 s.

### Blender checks

`filaire blender-test output/<preset>` builds, for each tested cable, a scene
that references the cable file, keeps that cable (with its selected ends),
lifts it 2 cm and drops it on the ground, then simulates it in Blender
(Bullet) through the add-on, in its own process:

| Check | Pass when |
|---|---|
| joints hold | the two bodies of every joint meet within 0.5 mm at its anchor, the connectors' fixed joints included |
| at rest on the ground | no point more than 0.5 mm under the ground, every body slower than 5 cm/s after 1.5 s |

`--mode naive` imports the same scene the way one would by hand (File >
Import > USD, every mesh an active rigid body, the ground passive) and
reports how far neighbouring pieces drift apart.

`filaire generate --preset <p> --count 2` (1 m cables, seed 1), then
`filaire blender-test output/<p> --cables 2` and `--mode naive` on the
first cable, Blender 5.3 (`bpy`), one CPU core (November 2026, with the
values of [Sources](sources.md)):

| Preset | Through the add-on | Bodies | Widest joint gap (mm) | Lowest point (mm) | Rigid bodies by hand: pieces drifted apart (mm) | Time per cable (s) |
|---|---|---|---|---|---|---|
| `power_c13` | 2/2 | 106 | 0.005 | −0.07 | 134 | 25 |
| `power_c7` | 2/2 | 106 | 0.006 | −0.01 | 277 | 26 |
| `dc_barrel` | 2/2 | 141 | 0.008 | +0.04 | 214 | 40 |
| `usb_c` | 2/2 | 169 | 0.005 | +0.04 | 86 | 47 |
| `usb_a_to_c` | 2/2 | 177 | 0.005 | +0.04 | 28 | 48 |
| `usb_micro` | 2/2 | 192 | 0.006 | +0.05 | 24 | 52 |
| `ethernet` | 2/2 | 125 | 0.006 | +0.02 | 44 | 29 |
| `hdmi` | 2/2 | 93 | 0.002 | +0.02 | 70 | 20 |
| `audio_jack` | 2/2 | 192 | 0.006 | +0.04 | 49 | 54 |
| `xlr_mic` | 2/2 | 113 | 0.007 | −0.03 | 1625 | 23 |
| `speaker_wire` | 2/2 | 112 | < 0.001 | +0.08 | 10 | 24 |
| `m12_sensor` | 2/2 | 150 | 0.008 | +0.02 | 318 | 34 |
| `ribbon_idc` | 2/2 | 54 | < 0.001 | −0.08 | 1265 | 9 |
| `coiled_handset` | 2/2 | 68 | 0.098 (axial spring) | −0.09 | 5876 | 14 |

Through the add-on every cable holds together and comes to rest (a coiled
cord's joints stretch along its axial spring, by design). Set up by hand,
the pieces are independent: they spread over the floor, and where a heavy
connector or a coil's overlapping pieces push on them, they are thrown
metres away. The checks found a real defect of the first beta: on tight
curves the rigid segments, as long as the arc they stand for, overlapped
their neighbours by up to 0.4 mm at the joints; each segment now spans the
chord between its joints.

## Checking a preset against a real cable

A search of the literature (November 2026) found no measured bending
stiffness for USB, Ethernet, HDMI or power cords by type. What is published
sits in the same range as the presets (7.6e-6 to 2.2e-2 N·m²) but does not
calibrate any of them:

| Object | `E·I` (N·m²) | Source |
|---|---|---|
| Optical-fibre drop cable, fibre element | 8e-5 to 5e-4 | [US 6853782](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6853782) |
| Flexible cable in a robot manipulation study, 13 g/m | 2.7e-3 | [arXiv 2502.07509](https://arxiv.org/abs/2502.07509) |
| Ropes 11–12 mm, 37–41 g/m | 1.7e-2 to 4.7e-2 | [arXiv 2605.06323](https://arxiv.org/abs/2605.06323) |

A ruler is enough to measure a cable yourself (Peirce's cantilever test).
Straighten the cable, lay it on a table and slide it over the edge until
the line from the edge to the tip points 41.5° below horizontal. With `l`
the overhanging length and `m` the mass per metre:

```
E·I = m · g · (l / 2)³
```

Turn the cable half a turn and repeat, to average out the curl it keeps from
its coil. The overhang each preset predicts at its central modulus (weaker
bending axis for flat cables; the coiled cord is left out, the test needs a
straight cable):

| Preset | `E·I` (N·m²) | Mass (g/m) | Overhang at 41.5° (cm) |
|---|---|---|---|
| `power_c13` | 7.3e-03 | 65.0 | 45 |
| `power_c7` | 7.7e-04 | 36.0 | 26 |
| `dc_barrel` | 2.4e-04 | 19.5 | 22 |
| `usb_c` | 8.1e-04 | 25.0 | 30 |
| `usb_micro` | 4.7e-04 | 20.0 | 27 |
| `usb_a_to_c` | 6.6e-04 | 22.0 | 29 |
| `ethernet` | 4.7e-03 | 33.0 | 49 |
| `hdmi` | 1.7e-02 | 67.5 | 58 |
| `audio_jack` | 3.6e-04 | 16.0 | 26 |
| `xlr_mic` | 2.2e-03 | 48.0 | 33 |
| `speaker_wire` | 5.2e-04 | 37.0 | 23 |
| `m12_sensor` | 1.5e-03 | 32.0 | 34 |
| `ribbon_idc` | 1.6e-04 | 19.5 | 19 |
| `can_bus` | 2.2e-02 | 74.0 | 62 |
| `servo_lead` | 1.2e-05 | 6.8 | 11 |
| `jumper_wire` | 7.6e-06 | 2.6 | 13 |
| `battery_lead` | 4.4e-04 | 73.0 | 17 |
| `balance_lead` | 1.4e-05 | 20.5 | 8 |
| `bnc_coax` | 5.8e-03 | 38.0 | 50 |

If your cable overhangs a length `l'` instead, scale the modulus by
`(l' / l)³` with `--modulus`.
