# Limits and roadmap

Everything Filaire does not do or has not verified, stated plainly, and what comes next.

Part of the [Filaire](../README.md) documentation.

## Limits

- **Flat cables lie flat.** A flat cable on the ground curves in its own
  plane, edgewise, about its stiff axis. A wide one (SATA, ribbon, balance
  lead: more than 10 times stiffer edgewise) is therefore never coiled, and
  its slack curves start with that edgewise bend in their springs.
- **A short cable is not coiled.** A loop and a half at the cable's smallest
  bending radius takes 0.4 m (a servo lead, a USB-C cable) to 0.8 m (a DB25
  one). A shorter cable is refused the layout, and lies slack where its preset
  would have drawn it.
- **A coiled cable keeps its whole coil.** It is at rest as it lies, like a
  cable that has taken the shape it was stored in. Dropped from 5 cm in PhysX,
  the 27 kinds that can be coiled, at two or three lengths each, move by 5 mm
  at most, and a 10 m microphone cable by 7 cm (the largest movement of a
  segment, the cable's own travel removed). A real cable keeps part of its
  coil, more or less with its jacket and the time it was stored, and opens a
  little when it is let go. No measured share was found, so none is modelled.
- **A slack layout is a starting pose, not a resting one.** The springs of a
  slack cable are at rest with the cable straight: it starts with its curve
  held in them and moves when simulated. Dropped for 3 s in MuJoCo (seed 3), a
  slack SATA cable moves by up to 9.5 cm and a slack ribbon by 4.7 cm (the
  largest movement of a segment, the cable's own travel removed). The drop
  check passes them (finite, at rest, not through the ground); it does not
  check that the layout is kept. A straight or a coiled cable is at rest from
  the first step.
- **Not calibrated.** The moduli are estimates; no cable's `E·I` was
  measured. Diameters and weights come from the datasheet of a common cable
  of each kind where one was found, and are estimates for the rest
  ([Sources](sources.md)). The sag check proves the export is consistent
  with the model, not that the model matches a real cable. See
  [Checking a preset against a real cable](physics.md#checking-a-preset-against-a-real-cable).
- **Approximate connectors.** See [Connectors](connectors.md#connectors): simplified
  outlines, no contacts; threads, latches and moving parts on eight families
  only (FC, LC, SC, ST, BNC, RJ45, DisplayPort, SATA); several dimensions not from a source. The clearance around the plug is published for four
  families and drawn within its tolerance for two (USB-C, USB-A, each from
  one manufacturer's drawing, the plug's own tolerance not included);
  elsewhere it is a fixed estimate. A real USB-A port takes up much of its 0.25 to 0.31 mm of
  play with spring tabs, which are not modelled: the plug sits looser here.
- **The FC plug's spring.** Its force when mated is the standard's range; its
  rate and travel are estimates, and the ferrule meets a rigid one (the other
  side's spring is not modelled). The seat in the screw check is the end of the
  plug's slide, not the contact alone (see [Physics](physics.md#mujoco-checks)).
  The LC plug's latch and the SC plug's grip and adapter arms, their geometry
  and springs, are estimates (the standards' figures that place them were not
  available). The SC check allows 10 % on the spring (the plug settles on the
  undercut catches). The ST plug's nut, body and adapter and its ferrule's
  force are estimates (the standard's public preview gives only the ferrule's
  diameter). The BNC's sleeve turns but does not slide: its wave spring and
  the detents at the end of its slots are not modelled. The RJ45 latch's
  geometry and spring are estimates; the coupler on a cable has no recess, so
  a plug in it is not latched. The DisplayPort and SATA latches' geometry and
  springs are estimates, and the SATA latch's strength (20 N in the check) has
  no public figure. A DisplayPort plug has no contacts or tongue slot: its
  shell is solid.
  In Blender, a fixed receptacle's latch arm is anchored to one of the
  receptacle's passive colliders.
- **How far off its line a plug may be.** The size of the lead-ins is an
  estimate ([Sources](sources.md#lead_in)). Pushed in at 2 cm/s with at most
  5 N by a hand that yields as a robot arm does, held up to 0.2 mm off to each
  side and up to 1° off about each axis, the 31 plugs that go in by a push
  alone do so: 742 pushes of 744 in the open-source PhysX SDK, at steps from
  1/60 to 1/1000 s. Up to 0.3 mm and 2° off, one push in four stops on the way,
  wedged by its tilt. The other four are turned or drawn in by a part of their
  own (FC, ST, BNC, SC). The wrong way round, plugs stay out. In Newton 1.9
  with MuJoCo Warp, at 1/1000 s, the 27 with no moving part go in held in line.
  Once in, 34 of 35 plugs stay in when pushed sideways (not SC, whose housing
  is a moving part).
- **MuJoCo's own contacts are too soft for connectors.** Its default (`solref`
  0.02 s) is for bodies of a kilogram: between a plug and its receptacle it
  gives 0.4 mm under 2 N, and with 5 N an RJ9, M8, Micro-B, servo or balance
  plug the wrong way round is pressed through its lead-in. Give the connectors'
  geoms `solref="0.002 1"` and `solimp="0.95 0.99 0.0002"`, the `mjc:solref` and
  `mjc:solimp` of the Newton layer: every plug the wrong way round is then
  stopped in its first 0.6 mm, or where its key begins (CEE 7/7, BNC).
- **Moving parts at work: MuJoCo, and the latches in PhysX.** Pushed in and
  pulled by that hand, the RJ45, SATA, DisplayPort and LC latches snap in and
  hold the pull they are given for (89, 20, 49 and 20 N) in the PhysX SDK, from
  steps of 1/120 s. The nuts, sleeves and ferrules of FC, ST, SC and BNC are
  checked in MuJoCo only. In Newton no moving part has been run: a gap in the
  checks, not a known limit of the files or of Newton.
- **Bending stiffness in Newton depends on its iterations.** Newton reads
  every preset (mass as the pack), but under XPBD a cable's sag depends on the
  solver's iteration count: a USB-C sample held flat at one end drops 13.4,
  5.1 and 3.4 mm at 5, 20 and 50 iterations, against 13.8 mm by beam theory,
  because XPBD does not carry its constraint multipliers across iterations. A
  limit of the solver, not of the file.
- **A coiled cord is a rod along its axis.** Its turns are in the visual mesh
  only. They do not catch on an edge or on each other, and nothing fits between
  them: the cord collides as a tube of the coil's outer diameter, which does not
  get thinner as it stretches. While the turns touch, in a cord at rest, a real
  coil has 1.6 to 1.7 times the rod's bending stiffness. Pulled far, the rod
  stretches too much, by 9 % at three times its length and 21 % at five, and its
  free end does not turn as a helix's does (about 1° per turn of coil at three
  times the length, 8° at five). Measured against the coil simulated turn by
  turn: [Physics](physics.md#the-rod-against-the-coil-itself).
- **Elastic.** No plastic set: a cable takes no other shape than the one it is
  generated at rest in. No initial tension in coiled cords, no knots.
- **PhysX: its open SDK on CPU, not Isaac Sim.** With their PhysX layer, 1 m
  cables of the thirty presets were dropped on the ground in the open-source
  PhysX SDK 5.13, built from its source and run on CPU by a small program that
  reads the file and its layer as NVIDIA's importer does
  ([Primvaria's PhysX check](https://github.com/drscaon/primvaria/blob/main/docs/trials/physx-sdk-cpu.md)).
  All thirty start in the pose of the file and stay finite at steps of 1/120,
  1/240 and 1/500 s; at 1/60 s three or four blow up (a DC barrel and a servo
  lead each time), none with `--max-segments 20`. Eight of them, held flat at one end,
  sag within 1 % of what the statics of their joints give, at steps from 1/60
  to 1/1000 s. Not run: Isaac Sim itself and PhysX on a GPU, where it also
  keeps at most 64 faces of a hull. PhysX ignores a joint's translations inside an articulation, so a coiled cord bends and twists there but does not
  stretch. Each cable is one articulation of up to 400 links, far longer than a
  robot's; `--max-segments` lowers the count.
- **Newton: which solver.** The same cables with 20 segments, two seeds, come to
  rest in Newton 1.9 with MuJoCo Warp, the default solver of Isaac Lab, at steps
  of 1/60, 1/120 and 1/240 s, when it is set to `solver="cg"`, `integrator=
  "implicitfast"` and `cone="elliptic"`. With Isaac Lab's defaults
  (`"newton"`, `"euler"`, `"pyramidal"`) 11 of the 30 do at 1/120 s and 18 at
  1/240 s: a connector lying on the ground touches it at tens to hundreds of
  points, too many for that solver in single precision.
- **Rest shape differs in Blender.** See [Blender](physics.md#blender): Bullet's
  springs rest in the first frame's pose, the generated one, for a slack cable
  too.
- **Visual per segment.** Each segment carries its piece of tube, so a
  simulated cable shows small creases at the joints when it bends.

## Roadmap

1. Calibration against measured bending stiffness (three-point bending or
   cantilever tests) for a few real cables per preset.
2. Plastic set, and a coil kept in part; tied bundles and hanks.
3. A PhysX test in Isaac Sim, and MJCF export with MuJoCo's cable plugin.
4. More connectors (Schuko and French sockets with their earth contacts,
   D-sub with its screws, M8) and snap-fit latches.
5. Insertion tasks: forces, misalignment tolerances, success labels.
