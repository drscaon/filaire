# Connectors

The 24 connector families and their end variants: dimensions, sources, keying, and what is simplified.

Part of the [Filaire](../README.md) documentation.

## Connectors

![Every plug on its cable, 15 mm in front of its receptacle](https://raw.githubusercontent.com/drscaon/filaire/main/docs/images/plugs.jpg)

*The 24 connector families: each plug on a short piece of its cable, 15 mm
in front of the fixed receptacle derived from it (`sockets.usdc`), rendered
in Blender. The BNC plug is seen from the side, its bayonet slots in line with
the jack's studs.*

**Looks of the real parts.** Ports have a metal shell around their opening
(USB, HDMI, RJ45, XLR, M12) in a dark device face; power inlets are black
with metal pins, DC jacks black with a metal centre pin, the IDC header black
with gold pins, servo ports, jumper headers and D-sub panels with gold pins, the
breadboard white, and wall sockets white. The battery plug is yellow nylon, the
balance plug natural white. The BNC plug and jack are bare nickel-plated
metal, the plug with a black boot. Power plugs have bare metal pins
(the Europlug's with insulated sleeves), XLR and M12 plugs a black insert in
their metal rim, and male XLR and M12 receptacles metal pins. The tongue or
insert inside a receptacle has its own colour, the 3.5 mm plug its two
insulator rings, and RJ45 and RJ9 plugs are clear plastic (UsdPreviewSurface `opacity` and `ior`).
These looks are visual only: the same solids are cut by colour, so the
colliders, masses and insertion results do not depend on them.

| Family | Cable side (plug) | Contacts | Receptacle on a cable | Fixed receptacle | Keying | Depth |
|---|---|---|---|---|---|---|
| `usb_c` | USB-C plug | male | USB-C receptacle | USB-C port | reversible | 6.65 mm |
| `usb_a` | USB-A plug | male | | USB-A port | keyed | 12 mm |
| `usb_micro` | Micro-B plug | male | | Micro-B port | keyed | 5.6 mm |
| `hdmi_a` | HDMI plug | male | HDMI receptacle | HDMI port | keyed | 9.5 mm |
| `dp` | DisplayPort plug, **articulated** | male | | DisplayPort receptacle (device), **with latch holes** | keyed, **latching** | 8.5 mm |
| `sata` | SATA cable connector, **articulated** | female | | SATA signal connector (device), **with depressions** | keyed (L), **latching** | 7 mm |
| `rj45` | RJ45 plug, **articulated** | male | RJ45 coupler | RJ45 jack, **with a latch recess** | keyed, **latching** | 14 mm |
| `rj9` | RJ9 plug | male | | RJ9 handset jack | keyed | 10 mm |
| `jack35` | 3.5 mm plug | male | 3.5 mm socket | 3.5 mm socket | none | 15 mm |
| `c13` | C13 connector | **female** | C14 plug | C14 inlet | keyed | 13 mm |
| `c7` | C7 connector | **female** | | C8 inlet | reversible | 10 mm |
| `cee77` | CEE 7/7 plug | male | | wall socket (simplified) | reversible | 34 mm |
| `cee716` | Europlug | male | | Europlug socket (simplified) | reversible | 25 mm |
| `xlr3` | XLR3 female | **female** | XLR3 male | XLR3 male (panel) | keyed | 11 mm |
| `m12a` | M12 A-coded female | **female** | | M12 male (panel) | keyed | 8 mm |
| `idc10` | IDC socket 2 × 5 | **female** | | box header 2 × 5 | keyed | 6 mm |
| `dc5521`, `dc5525`, `dc4017` | DC plug 5.5 × 2.1, 5.5 × 2.5, 4.0 × 1.7 mm | male | DC jack | DC jack | none | 9.5 mm |
| `dsub9` | DE-9 female | **female** | DE-9 male | DE-9 male (panel) | keyed | 6 mm |
| `dsub15` | DA-15 female | **female** | DA-15 male | DA-15 male (panel) | keyed | 6 mm |
| `dsub25` | DB-25 female | **female** | DB-25 male | DB-25 male (panel) | keyed | 6 mm |
| `de15` | DE-15 male (VGA, three rows) | male | DE-15 female | DE-15 female (panel) | keyed | 6 mm |
| `m8a3`, `m8a4` | M8 A-coded female, 3 or 4 contacts | **female** | | M8 male (panel) | keyed | 6 mm |
| `servo3` | servo plug, 3 sockets 2.54 mm | **female** | servo extension (3 pins) | servo port (3 pins in a slot) | keyed | 6 mm |
| `pin_m` | jumper pin | male | jumper socket | breadboard contact | square | 6 mm |
| `pin_f` | jumper socket | **female** | | header pin | square | 6 mm |
| `batt35` | battery plug, 3.5 mm bullets (60 A class) | **female** | battery plug, male | battery plug, male (board) | keyed | 8 mm |
| `bal5` | balance plug 5-pin 2.5 mm | **female** | | balance header (charger, BMS) | keyed | 6 mm |
| `bnc` | BNC plug, 50 Ω, **articulated** | male | BNC jack | BNC jack (panel) | reversible, **bayonet: quarter turn to lock** | 11.5 mm |
| `fc` | FC/PC plug (fibre), **articulated** | male | | FC adapter (device) | keyed, **screwed on by its nut** | 2 mm |
| `lc` | LC/PC plug (fibre), **articulated** | male | | LC adapter (device) | keyed, **latching** | 6.5 mm |
| `sc` | SC/PC plug (fibre), **articulated** | male | | SC adapter (device), **with latch arms** | keyed, **push-pull** | 8 mm |
| `st` | ST/PC plug (fibre), **articulated** | male | | ST adapter (device) | keyed, **bayonet nut** | 4 mm |

**Gender and role are kept apart.** *Gender* is the contact gender of the
standard; *role* is geometric: the plug enters, the receptacle receives. An
IEC C13 has female contacts but enters the C14 inlet; an XLR3 female enters
the shell of the male. `filaire:contactGender` and `filaire:role` say both.

**The receptacle is derived from the plug.** Each plug is described by its
cross-sections, layer by layer from the tip (a CEE 7/7 plug: two pins, then
the round face that enters the socket's recess). In each layer, the
receptacle's solid is its outline minus the plug's cross-section grown by
the clearance (0.05–0.3 mm). Where a receptacle's opening is published
(USB-C, USB-A, HDMI Type A, 3.5 mm jack), the clearance around the plug's
outline comes from it, per axis: USB-C 0.045 mm across and 0.08 mm up and
down, USB-A 0.25 and 0.31 mm ([Sources](sources.md)); the tongue or pins
inside keep the family's own clearance, an estimate. The plug's holes become the receptacle's pins
or tongue, the plug's key becomes the keyway, and the two always mate. The
keying is then *found* by turning the plug in 15° steps and testing for
overlap, and a test checks it against the standard's.

**Lead-ins.** The front edges that guide a plug are bevelled, as on the real
parts: the plug's tip, the receptacle's mouth, the tongue and the pins inside.
A bevel is at most 0.5 mm wide and twice as deep as it is wide, less on a thin
wall (0.09 mm on a Micro-B shell). A plug and its receptacle together take in
an error of 0.3 to 1.3 mm at the mouth; with square edges, a plug 0.05 mm off
stopped on the receptacle's face. The size is an estimate
([Sources](sources.md#lead_in)), the same for every receptacle of a family.
`filaire sim-test` pushes each plug held 0.2 mm to a side and 1° askew.

The same test answers which plug goes into which receptacle across families
(`fits(plug, angle, socket=other)`). For the DC barrels it gives the real
behaviour: the derived jacks get a centre pin from the plug's bore, so a
5.5 × 2.5 mm plug goes loosely onto a 5.5 × 2.1 mm jack, while a 5.5 × 2.1 mm
plug is stopped by the thicker pin of a 5.5 × 2.5 mm jack.

![Plug faces and the receptacles derived from them](https://raw.githubusercontent.com/drscaon/filaire/main/docs/images/connectors.png)

*`filaire connectors`: the plug seen from its tip (left) and the fixed
receptacle seen from the front (right): opening in dark, pins and tongues in
light grey.*

Dimensions come from published figures where they could be found (USB-C
receptacle opening and insertion length, HDMI plug and receptacle, RJ45 and
RJ9 widths and heights, 3.5 mm diameter and length, CEE 7 pins and recess
depth, IEC 60320 pin spacing, Micro-B receptacle opening, DC barrel diameters
and the 4.0 × 1.7 mm barrel length, D-sub shell and flange and its 2.77 mm pitch,
2.54 mm and 2.5 mm header pitches and 0.64 mm posts, the battery plug's 7.2 mm
pitch, the BNC barrel, sleeve, pin and coupling nut diameters and its quarter
turn); the others (XLR, M12, IDC, C13 face, Micro-B chamfers, 5.5 mm barrel
length, servo, jumper, battery and balance housings, BNC studs and slots,
inner cavities, overmolds) are **approximate** and marked so in
[`connectors.py`](https://github.com/drscaon/filaire/blob/main/src/filaire/connectors.py), each with its sources. The
standards themselves were not consulted. Connectors are simplified: no
latches that move, no contacts inside the holes, no logos; only the FC, LC,
SC, ST, BNC, RJ45, DisplayPort and SATA connectors have threads, latches and moving parts (below).
Families that come from one maker's product line are given generic names
(battery plug, balance plug, jumper wire), with their geometry drawn from
public dimensions.

## Articulated connectors: the FC plug

When a part of a real connector moves, the asset has it as a body of its own on
a joint: otherwise a robot learning to plug it would learn something that
cannot happen. The FC fibre plug (IEC 61754-13) is the first:

- **body**: what the cable holds; its nose carries the key (2.0 mm, under the
  2.14 mm limit of an FC/PC key), its shoulder seats on the adapter's end face
  when the plug is fully on (the mate frame), then the body and the boot;
- **coupling nut** (`Nut`, `UsdPhysics.RevoluteJoint` about the mate frame's
  +Z): Ø9.7, knurled, with an internal M8 × 0.75 thread; a small dry friction
  on the body (`filaire:jointFriction`, 1 mN·m) so that it does not spin on by
  itself;
- **ferrule** (`Ferrule`, `UsdPhysics.PrismaticJoint` along +Z, a linear drive
  as its spring, target 0): Ø2.5, 1.5 mm of travel; free, it stands out so that
  when the plug is on, the spring gives the force drawn for it, 7.8 to 11.8 N
  (the standard's range when mated, `filaire:springForceMated`).

The fixed receptacle is an FC adapter in a device face: an external M8 × 0.75
thread on its barrel, a keyway, the alignment sleeve, and the other side's
ferrule standing at the optical plane, 7.5 mm in. Both threads are real: the
visual meshes carry the ISO 68-1 profile and the colliders are convex pieces,
one per 10° of helix, so the nut screws on in an engine that only collides
convex shapes. Their play is drawn in the usual commercial fit, a 6H nut on a
6g barrel (ISO 965-1, 15 to 65 µm per side and per part; the clearance aspect),
and the spring force in the standard's range (the mating aspect).

`filaire sim-test` screws the plug on by its nut, with a hand's capped torque
(50 mN·m), checks that it seats and that the spring gives the drawn force
within 5 %, then unscrews it with the same torque until it comes off
([Physics](physics.md)).

Approximate, and marked so in `connectors.py`: the spring's rate (10 N/mm) and
travel (the standard gives the force when mated, not the rate), the nose, body
and boot, the nut's length, the adapter's bore, keyway, sleeve and flange, the
device face. The ferrule meets a rigid ferrule on the other side (the other
plug's spring is not modelled), and the key's fit in the keyway is the
geometry's, with no published play.

## Articulated connectors: the LC plug

The LC fibre plug (IEC 61754-20) latches instead of screwing:

- **housing** (the body): 4.5 mm square, what the cable holds, with the boot;
- **latch** (`Latch`, `UsdPhysics.RevoluteJoint` about the housing's X axis
  through its hinge, near the housing's front; an angular drive, target 0, as
  its torsion spring): a lever whose lug has a ramp in front and a back face
  that leans back at its top, so that a pull lifts the lug into the window
  instead of pushing it out;
- **ferrule** (`Ferrule`, `UsdPhysics.PrismaticJoint` along +Z, a linear drive
  as its spring): Ø1.25; the latched position is where its spring gives the
  force drawn for it, 5.0 to 6.0 N (the standard's range when mated).

The fixed receptacle is an LC adapter in a device face: a square bore 0.05 mm
around the housing, with a channel above it for the latch only (the lever's
width and 0.3 mm each side), a window in its ceiling where the lug's back
face rests when the plug is latched (the mate frame's origin is then on the
adapter's front face), a stop 0.7 mm further in, the sleeve's end and the other
side's ferrule at the optical plane.

`filaire sim-test` pushes the plug in with a force rising to 15 N, lets go in
0.3 s (the spring pushes it back until the lug holds), pulls with up to 20 N
without pressing the latch, then presses it (30 mN·m on its hinge) and pulls
3 N: the plug must be latched within 0.2 mm, its spring within 5 % of the drawn
force, held within 0.5 mm, then out ([Physics](physics.md)).

Approximate, and marked so in `connectors.py`: the housing, the boot, the
latch's geometry and torsion spring, the ferrule spring's rate and travel, and
the adapter. The interface standard's figure that places the latch was not
available; only its ferrule's diameter and force are from a source.

## Articulated connectors: the SC plug and adapter

The SC fibre connector (IEC 61754-4) is push-pull, and its latches are in the
adapter:

- **inner housing** (the body): 5.4 mm square, what the cable holds; a recess
  in each side whose front wall is the catch, leaning back 25° toward the
  outside so that a pull on the cable draws the hooks in, not out;
- **grip** (`Grip`, `UsdPhysics.PrismaticJoint` along +Z, 1.8 mm between two
  stops, no spring): the outer housing, 7.4 × 9.0 mm with its key; a slot in
  each side for a hook, and two small bars across each slot's front;
- **ferrule** (`Ferrule`, prismatic, a linear drive as its spring): Ø2.5; mated,
  its force is drawn in 7.8 to 11.8 N (the standard's range);
- **latch arms** of the adapter (`Latch_R`, `Latch_L`,
  `UsdPhysics.RevoluteJoint` about Y at their deep end, jointed to the static
  receptacle; an angular drive as each one's torsion spring): pushed in, the
  inner housing's chamfer spreads them and their hooks drop into the recesses;
  pulled by the grip, the grip slides back first and its bars lift the hooks by
  their ears, so the plug comes out.

`filaire sim-test` pushes the grip in (up to 20 N), lets go in 0.3 s, pulls the
inner housing with up to 20 N, then pulls the grip with up to 15 N: the plug
must be latched within 0.2 mm, its spring within 10 % of the drawn force (the
plug settles a few hundredths of a millimetre back on the undercut catches,
and the contacts are compliant), held within 0.5 mm, then out by the grip
([Physics](physics.md)).

Approximate, and marked so in `connectors.py`: the housings, the grip, the
latch arms and their springs, the ferrule spring's rate and travel, and the
adapter; only the ferrule's diameter and force are from a source.

## Articulated connectors: the ST plug

The ST fibre plug (IEC 61754-2, BFOC/2.5) couples by a bayonet: its nut turns
a quarter turn over the adapter's two studs.

- **body** (what the cable holds): a Ø4 nose with a key at +X, then the body
  and the boot;
- **coupling nut** (`Nut`, `UsdPhysics.RevoluteJoint` about +Z, free, a little
  friction): Ø9.6 outside, Ø6.5 bore, 7.5 mm long; two slots, at ±Y, each an
  entry from the front, a quarter-turn arc, then a short notch at the arc's
  end that the stud is pushed back into by the ferrule's spring, which keeps
  the nut from turning back on its own (`filaire:bayonetTurn`, 90°);
- **ferrule** (`Ferrule`, prismatic, a linear drive as its spring): Ø2.5; mated,
  its force is drawn in 7.8 to 11.8 N, an estimate (the FC and SC range: the
  standard's public preview gives no force);
- the fixed **ST adapter**: a barrel with a keyway for the nose's key and two
  studs at ±Y, the other ferrule in a sleeve.

`filaire sim-test` pushes the plug in (20 N), turns the nut a quarter turn (a
speed servo, torque capped at 0.05 N·m), lets go in 0.3 s, pulls the plug with
20 N, then pushes it, turns the nut back and pulls it off with 5 N: the plug
must be coupled within 0.2 mm, the nut within 10° of a quarter turn, its spring
within 10 % of the drawn force, held within 0.5 mm, then off
([Physics](physics.md)).

Approximate, and marked so in `connectors.py`: the ferrule's force, its
spring's rate and travel, the nose, the body, the nut and its slots, and the
adapter; only the ferrule's diameter is from a source.

## Articulated connectors: the BNC plug

The BNC plug (IEC 61169-8) couples by a bayonet: its sleeve turns a quarter
turn over the jack's two studs while the rest of the plug stays still.

- **body** (what the cable holds): the pin, the outer contact and its
  insulator inside the sleeve (within Ø9), the crimp ferrule and the boot;
- **coupling sleeve** (`Sleeve`, `UsdPhysics.RevoluteJoint` about +Z, free, a
  little friction): the family's sleeve as before, outside Ø9: its two slots,
  each an axial entry and a quarter-turn arc, and its grip ridges
  (`filaire:bayonetTurn`, 90°).

The jacks, fixed (`sockets.usdc`) and on a cable, are derived from the whole
plug as before: they keep clear of everything it sweeps, pushed in then
turned, and their studs are what is left. `filaire sim-test` keeps its
insertion and lock checks (the sleeve held to the body) and adds, in each
jack, the sleeve on its joint turned by a hand: pushed in (20 N), turned a
quarter turn (0.05 N·m cap), let go, pulled with 20 N, then pushed, turned
back and pulled off with 5 N ([Physics](physics.md)).

Simplified: the sleeve's wave spring, which presses the studs into a detent
at the end of each arc, is not modelled; the sleeve only turns.

## Articulated connectors: the RJ45 plug

The RJ45 plug (8P8C, IEC 60603-7) latches into its jack:

- **housing** (the body): 11.68 × 6.60 mm, clear, 14 mm of it in the jack
  and 3 mm out, with the boot behind it;
- **latch** (`Latch`, `UsdPhysics.RevoluteJoint` about X at its root, near
  the housing's front, an angular drive as its spring): a tab 4.2 mm wide
  and 15 mm long, its tail outside the jack to be pressed, with a shoulder
  on top whose back face leans back, so that a pull draws it up into the
  recess, not out.

The fixed **RJ45 jack** (`sockets.usdc`) is the family's own: a bore the
housing's size, 0.06 mm around it (a jack's cavity is the plug's 11.68 ×
6.60 mm), with a channel above it for the latch only (the tab's width and
0.3 mm each side), the channel's ceiling pressing the shoulder
down on the way in, a recess (closed on top) the shoulder snaps up into, and a
back wall; it keeps the published mating forces (`filaire:insertionForceMax`,
`filaire:extractionForceMax`, `filaire:latchedExtractionForceMin`). The
**coupler** on a cable is still derived from the plug's sections, which hold
the latch at rest: it keeps clear of it and has no recess.

`filaire sim-test` pushes the plug in (up to 15 N), lets go, draws it back with
2 N to its shoulder, pulls it with the published latch strength (89 N), then
presses the tab (30 mN·m) and pulls with 3 N: the plug must be latched within
0.2 mm, held within 0.5 mm at 89 N, then out ([Physics](physics.md)). The
coupler is checked for insertion and keying with the latch held to the plug.

Approximate, and marked so in `connectors.py`: the latch's geometry and
spring, the jack, the boot; the housing's width and height and the latch
strength are from sources.

## Articulated connectors: the DisplayPort plug

The DisplayPort plug (standard size) latches into its receptacle:

- **shell and overmold** (the body): the shell 16.10 × 4.76 mm, D-shaped
  (one bottom corner cut), 8.5 mm of it in the receptacle;
- **latch arms** (`Latch_R`, `Latch_L`, `UsdPhysics.RevoluteJoint` about X at
  their back, in the overmold, an angular drive as each one's spring): each
  ends in a hook standing up through the top of the shell, a ramp in front
  and a back face leaning back, so that a pull draws it up into its hole;
- **release button** (`Button`, `UsdPhysics.PrismaticJoint` along Y in the
  overmold's top, a linear drive as its spring): its stem rests just above
  both arms and presses them down.

The fixed **DisplayPort receptacle** (`sockets.usdc`) is the family's own: its
shell around the plug with two latch holes in its top, and its back. It
carries the published forces: insertion 44.1 N at most, the latch holding
49.0 N at least.

`filaire sim-test` pushes the plug in (up to 15 N), lets go, draws it back
with 2 N, pulls it with 49 N, then presses the button with 5 N and pulls with
3 N: latched within 0.2 mm, held within 0.5 mm, then out
([Physics](physics.md)).

Approximate, and marked so in `connectors.py`: the chamfer, the arms, hooks
and button and their springs, the overmold and the receptacle; the shell's
size and the forces are from sources.

## Articulated connectors: the SATA cable connector

The SATA signal cable connector (7 positions, 1.27 mm pitch) is female: it
slides over the device connector's L-shaped tongue. A latching one carries a
metal latch spring on its top:

- **housing** (the body): 10 × 4.2 mm, 7 mm of it in the device connector,
  with the cavity around the tongue and its L-shaped key, and the overmold;
- **latch** (`Latch`, `UsdPhysics.RevoluteJoint` about X at its root, fixed
  at the housing's front, an angular drive as its spring): a thin plate whose
  tail behind is the release tab, with two shoulders on top pointing up, their
  back faces leaning back.

The fixed **SATA signal connector** (`sockets.usdc`) is the family's own: the
tongue with its key, the floor and walls 0.06 mm around the housing, the top
cover, down on the housing beside a channel for the latch (the plate's width
and 0.3 mm each side), with two depressions in the channel's ceiling that the
shoulders snap up into, and the back wall. It
carries the published forces: insertion 45 N at most, extraction 10 N at
least. The arrangement is that of a latching SATA connector (US 7083459 B1);
no public figure for the latch's strength was found, so the check pulls with
20 N, twice the least extraction force without a latch.

`filaire sim-test` pushes the connector in, lets go, draws it back with 2 N,
pulls it with 20 N, then presses the tab (30 mN·m) and pulls with 3 N:
latched within 0.2 mm, held within 0.5 mm, then out.

Approximate, and marked so in `connectors.py`: the housing, the tongue, the
latch and its spring, the device connector, and the strength; the pitch and
the forces are from sources.

