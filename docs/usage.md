# Usage in depth

Every option of `filaire generate` and the preset list. The same options, with the aspects
and examples, are in `filaire generate --help`; `filaire list` describes the presets and
`filaire ends` lists the end variants.

Part of the [Filaire](../README.md) documentation.

## Options of `filaire generate`

| Option | Default | Effect |
|---|---|---|
| `--preset` | `usb_c` | cable type (table below) |
| `--count N`, `--seed S` | 6, 1 | number of cables, random seed; same options and seed give the same cables |
| `--length L` | `1` | length in m of every cable; `preset` draws the preset's retail lengths (± tolerance) |
| `--end-a V`, `--end-b V` | preset's draw | end variant of each end, independently: any `filaire ends` entry, on any cable |
| `--layout` | preset's draw | `straight`, `slack` (random smooth curve) or `coil` (a flat coil on the floor, of three loops when the cable is long enough, at rest as it lies; refused for a cable too short for a loop and a half, 0.4 to 0.8 m depending on the cable, and for flat cables more than 10 times stiffer edgewise, such as SATA and ribbon, which it would bend about their stiff axis) |
| `--color "#rrggbb"` | preset's draw | jacket colour of every cable |
| `--modulus E` | preset's draw | effective Young's modulus of the cable in MPa (sets the stiffness) |
| `--max-segments N` | 400 | upper bound on the rigid segments per cable (longer segments beyond it); for training a robot, see [Cables for training](#cables-for-training) |
| `--out DIR` | `output` | output root folder: the pack is written in `DIR/<preset>` |
| `--no-physics` | | visual assets only: no rigid bodies, colliders, joints, physics scene or ground |
| `--engines LIST` | `physx,omniphysics,newton` | engine layers written beside each file with physics, comma-separated, or `none`; Filaire writes the PhysX and Newton ones, see [Newton layer](openusd.md#newton-layer) |
| `--usdz` / `primvaria_contract.usdz.package(file)` | off | also write the pack's files (cables, sockets) as one `.usdz` package: the file as root layer, the textures and files it references inside, its engine layers beside it in the package (`<name>.usdz[<name>_newton.usda]`); the pack's tables do not list packages |
| `--simready --author NAME --license ID` | off | also export each distinct asset of the pack alone in NVIDIA's SimReady layout (profile Robotics-Prop 5.0.0, the asset check of Isaac Sim) in `<out>/simready/<asset>/`: the asset at the origin, its textures, metadata `<asset>.json` (author, licence, category and Wikidata code, mass, extents), a thumbnail; refused without author and licence, which the export does not invent (each cable; sockets are fixtures of the scene and are left out) |
| `--no-vary ASPECTS` | | aspects that stay nominal, comma-separated, the others unchanged: `length`, `layout`, `ends`, `color`, `stiffness`, `density`, `clearance`, `mating` |
| `--nominal` | | no aspect varies |

Each random aspect has its own stream: turning one off or forcing it leaves
the others as they were (same layouts with plain colours, same colours with
other ends…).

## Cables for training

By default a segment is one and a half times as long as the cable is wide, from
4 to 20 mm, with at most 400 per cable: the cable bends smoothly and drapes over
small edges, and a simulator that moves it by its joints pays for every one. MuJoCo's cost grows with the cube of
their number. To train a policy, ask for fewer:

```bash
filaire generate --preset usb_c --length 0.5 --layout straight --max-segments 20
```

The bending stiffness, the weight and the connectors stay the same; only the
curve gets coarser (segments of 2.5 cm here). A 1 m USB-C cable falling on the
ground, on one core of a small virtual machine:

| Segments | MuJoCo, converted with `primvaria mjcf`, step 0.1 ms | PhysX SDK, step 1/120 s |
|---|---|---|
| 167 (default) | 720 times slower than real time | 7 times faster |
| 60 | 25 times slower | 17 times faster |
| 20 | 1.3 times slower | 90 times faster |

For a batch in Isaac Lab, where every environment holds a different cable, the
cables must have the same links: fix the length (`--length`), the number of
segments and the ends (`--end-a`, `--end-b` or `--no-vary ends`). Isaac Lab
starts every joint at zero, whatever the file says, so generate them with
`--layout straight`.

## Presets

| Category | Preset | Cross-section | End A | End B (default draw) |
|---|---|---|---|---|
| Power | `power_c13` | round Ø6.4 mm, 3 cores | C13 | CEE 7/7 plug, C14 (extension), stripped |
| | `power_c7` | figure-8, 2 × Ø3.2 mm | C7 | Europlug, stripped |
| | `dc_barrel` | figure-8, 2 × Ø2.4 mm | DC plug 5.5 × 2.1, 5.5 × 2.5 or 4.0 × 1.7 | stripped, cut, DC jack (extension) |
| Data | `usb_c` | round Ø4.0 mm | USB-C plug | USB-C plug, USB-C receptacle (extension) |
| | `usb_a_to_c` | round Ø3.8 mm | USB-A plug | USB-C plug |
| | `usb_micro` | round Ø3.5 mm | USB-A plug | Micro-B plug |
| | `ethernet` | round Ø5.4 mm, 4 pairs | RJ45 plug (articulated: sprung latch) | RJ45 plug, RJ45 coupler |
| | `hdmi` | round Ø7.3 mm | HDMI plug | HDMI plug, HDMI receptacle (extension) |
| | `vga` | round Ø9.0 mm, three coax lines | DE-15 male | DE-15 male, DE-15 female (extension) |
| | `displayport` | round Ø7.3 mm | DisplayPort plug (articulated: latch arms and release button) | DisplayPort plug |
| | `sata_data` | flat 7 × 1.2 mm, 1.6 mm thick (twinax) | SATA cable connector (articulated: latch spring) | SATA cable connector |
| | `db25` | round Ø8.4 mm, shielded, 25 cores | DB-25 female | DB-25 female, DB-25 male (extension) |
| Audio | `audio_jack` | round Ø3.5 mm | 3.5 mm plug | 3.5 mm plug, 3.5 mm socket (extension) |
| | `xlr_mic` | round Ø6.0 mm | XLR3 female | XLR3 male |
| | `speaker_wire` | figure-8, 2 × Ø3.0 mm | stripped, cut | stripped, cut |
| Industrial | `m12_sensor` | round Ø4.5 mm, PUR | M12 female | stripped, cut |
| | `m8_sensor` | round Ø4.5 mm, PUR | M8 female, 4 or 3 contacts | stripped, cut |
| | `da15` | round Ø6.9 mm, shielded, 15 cores | DA-15 female | stripped, cut |
| | `ribbon_idc` | flat, 10 × 1.27 mm, wire 1 red | IDC socket 2 × 5 | IDC socket, cut |
| | `can_bus` | round Ø8.4 mm, PUR, shielded | DE-9 female | DE-9 female, DE-9 male (extension), stripped |
| Robotics | `servo_lead` | flat, 3 × 1.05 mm: brown, red, orange (or black, red, white) | servo plug (3 sockets) | servo extension (3 pins), cut, stripped |
| | `jumper_wire` | round Ø1.3 mm | jumper pin or socket | jumper pin, jumper socket |
| | `battery_lead` | figure-8, 2 × Ø4.0 mm silicone, red and black | battery plug, female (3.5 mm bullets) | stripped, battery plug male (extension) |
| | `balance_lead` | flat, 5 × 1.2 mm silicone, black and 4 red | balance plug 5-pin 2.5 mm (4S) | stripped, cut |
| Lab | `bnc_coax` | round Ø4.95 mm (RG-58), stiff | BNC plug (articulated: coupling sleeve) | BNC plug, BNC jack (extension), stripped |
| Telephone | `coiled_handset` | coil Ø8.5 mm of Ø2.8 mm wire, straight 4–8 cm leads | RJ9 plug | RJ9 plug |
| Fibre optics | `fiber_fc` | round Ø3 mm simplex, LSZH | FC/PC plug (articulated: nut and sprung ferrule) | FC/PC plug |
| | `fiber_lc` | round Ø2 mm simplex, LSZH | LC/PC plug (articulated: latch and sprung ferrule) | LC/PC plug |
| | `fiber_sc` | round Ø3 mm simplex, LSZH | SC/PC plug (articulated: grip and sprung ferrule; the adapter's arms too) | SC/PC plug |
| | `fiber_st` | round Ø3 mm simplex, LSZH | ST/PC plug (articulated: bayonet nut and sprung ferrule) | ST/PC plug |

Every cable also carries `cut` and `stripped` variants on both ends, and any
other variant forced with `--end-a` / `--end-b`. Diameters and densities
(2–164 g/m) come from the datasheets of common cables of each kind where one
was found, and are estimates otherwise; the moduli (10–300 MPa, drawn per
cable) are estimates for every preset. Each value and its source:
[Sources](sources.md).

![The 30 presets, one cable each](https://raw.githubusercontent.com/drscaon/filaire/main/docs/images/presets.jpg)

*Each preset with its usual ends (the first variant of each end), 40 cm
long (shorter for the ribbon, the robot leads and the jumper wire; 25 cm of coil for the
coiled cord), rendered in Blender. Flat and figure-8 cables keep a colour per wire
(the `stripes` of a preset).*
