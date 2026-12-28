# Limits and roadmap

Everything Filaire does not do or has not verified, stated plainly, and what comes next.

Part of the [Filaire](../README.md) documentation.

## Limits

- **Flat cables lie flat.** A flat cable on the ground curves in its own
  plane, edgewise, about its stiff axis. A wide one (SATA, ribbon, balance
  lead: more than 10 times stiffer edgewise) is therefore never coiled, and
  its slack curves start with that edgewise bend in their springs.
- **A layout is a starting pose, not a resting one.** Every joint's spring
  is at rest with the cable straight: a cable has no memory of how it was
  stored. A slack or coiled cable therefore starts with its curve held in its
  springs and moves when simulated. Dropped for 3 s in MuJoCo (seed 3), a
  coiled USB-C cable unwinds by up to 34 cm, a coiled servo lead by 42 cm, a
  slack SATA cable moves by up to 9.5 cm and a slack ribbon by 4.7 cm (the
  largest movement of a segment, the cable's own travel removed). The drop
  check passes them (finite, at rest, not through the ground); it does not
  check that the layout is kept. Use `--layout straight` for a cable at rest
  from the first step.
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
- **Moving parts not run in Newton yet.** The eight articulated connectors'
  latches, nuts, sleeves and springs are checked in MuJoCo only: Newton reads
  their bodies and joints with the rest of the cable, but no latching,
  screwing, bayonet or push-pull check runs there yet. This is a gap in the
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
- **Elastic, straight rest shape.** No plastic set (a real cable keeps its
  coils), no initial tension in coiled cords, no knots.
- **Isaac Sim not tested here.** The files follow the standard `UsdPhysics`
  schemas (rigid bodies, D6 joints with drives, articulation root, convex
  hulls), with the PhysX settings in a layer over each file; they are checked in MuJoCo and Blender
  but have not been loaded in Isaac Sim / PhysX (no NVIDIA GPU), where
  drive units and articulation behaviour may need adjusting. Each cable is
  one articulation of up to 400 links (213 bodies for a 1 m servo lead), far
  longer than a robot's. Isaac Sim once failed on articulations of more
  than 128 bodies, a bug
  [fixed in late 2023](https://forums.developer.nvidia.com/t/articulation-for-robot-with-large-number-of-meshes/272815);
  if a long cable is slow or unstable there, `--max-segments` lowers the
  count.
- **Rest shape differs in Blender.** See [Blender](physics.md#blender): Bullet's
  springs rest in the first frame's pose, the generated one.
- **Visual per segment.** Each segment carries its piece of tube, so a
  simulated cable shows small creases at the joints when it bends.

## Roadmap

1. Calibration against measured bending stiffness (three-point bending or
   cantilever tests) for a few real cables per preset.
2. Plastic set and pre-coiled rest shapes; tied bundles and hanks.
3. A PhysX test in Isaac Sim, and MJCF export with MuJoCo's cable plugin.
4. More connectors (Schuko and French sockets with their earth contacts,
   D-sub with its screws, M8) and snap-fit latches.
5. Insertion tasks: forces, misalignment tolerances, success labels.
