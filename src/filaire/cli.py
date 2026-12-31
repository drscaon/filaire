"""Command-line interface.

filaire list
filaire ends
filaire generate --preset usb_c [--count 6] [--seed 1] [--length 1 | --length preset]
                 [--end-a usb_c_plug] [--end-b stripped] [--layout straight|slack|coil]
                 [--color "#1c1c1c"] [--modulus 60] [--max-segments 400]
                 [--no-vary length,layout,ends,color,stiffness,density,clearance,mating | --nominal]
                 [--out output]
filaire preview output/usb_c
filaire connectors [--out connectors.png]
filaire sim-test output/usb_c [--cables 2] [--seconds 3]
filaire blender-test output/usb_c [--cables 1] [--mode setup|naive] [--blender /path/to/blender]
filaire blender-addon [--out filaire_physics.zip]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import textwrap
from pathlib import Path

from primvaria_contract import simready, usdz

from . import __version__
from .catalog import CATEGORIES, JACKETS, PRESETS
from .centerline import LAYOUTS
from .connectors import CONNECTORS, keying_of
from .contract import ENGINES, engine_list
from .generator import DEFAULT_LENGTH, Variations, all_end_variants, generate_scene, summarize, write_outputs

VARIATION_HELP = {
    "length": "with --length preset: retail length drawn, ± tolerance (off: first length, exact)",
    "layout": "layout drawn from the preset (off: first layout)",
    "ends": "end variants drawn from the preset (off: first variant of each end)",
    "color": "jacket colour drawn (off: first colour)",
    "stiffness": "Young's modulus drawn in the preset's range (off: middle)",
    "density": "linear density drawn in the preset's range (off: middle)",
    "clearance": "receptacle openings drawn in their published tolerance, thread clearances of "
    "articulated connectors (FC) in their fit class (off: nominal, middle)",
    "mating": "fixed receptacles' extraction force drawn in its published limits, spring force of an "
    "articulated plug (FC) in its standard's range (off: middle)",
}


# SimReady (PRV-66): a Filaire preset is an electrical cable, a fibre patch cord an optical fiber
# cable (Wikidata, checked by hand); sockets are fixtures of the scene, not props, and are left out.
SIMREADY = {"cable": ("electrical cable", "Q188447", (1.0, 0.0, 0.0))}
FIBRE = ("optical fiber cable", "Q197961", (1.0, 0.0, 0.0))
SIMREADY_PRESETS = {"fiber_fc": FIBRE, "fiber_lc": FIBRE, "fiber_sc": FIBRE, "fiber_st": FIBRE}


def _aspects(names):
    """The type of --no-vary: a comma-separated list of aspect names, each one known."""

    def parse(text: str) -> tuple:
        got = tuple(t.strip() for t in text.split(",") if t.strip())
        unknown = [t for t in got if t not in names]
        if unknown:
            raise argparse.ArgumentTypeError(
                f"unknown aspect {', '.join(unknown)}: expected some of {','.join(names)}"
            )
        return got

    return parse


def _generated(text: str) -> str:
    """The type of a generated folder or file named on the command line: it must exist."""
    if not Path(text).exists():
        raise argparse.ArgumentTypeError(f"{text} does not exist: 'filaire generate' writes it")
    return text


def _positive_int(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError(f"must be at least 1, got {value}")
    return value


def _positive_float(text: str) -> float:
    value = float(text)
    if value <= 0:
        raise argparse.ArgumentTypeError(f"must be positive, got {value}")
    return value


def _length(text: str):
    if text.strip().lower() == "preset":
        return None
    try:
        return _positive_float(text)
    except ValueError as e:
        raise argparse.ArgumentTypeError(f"a length in metres or 'preset', got {text!r}") from e


def _end(text: str) -> str:
    if text not in all_end_variants():
        raise argparse.ArgumentTypeError(f"unknown end {text!r}; see `filaire ends`")
    return text


def _color(text: str) -> str:
    if not re.fullmatch(r"#?[0-9a-fA-F]{6}", text):
        raise argparse.ArgumentTypeError(f"a hex colour such as #1c1c1c, got {text!r}")
    return "#" + text.lstrip("#").lower()


def _cmd_list(_args) -> int:
    for cat in CATEGORIES:
        print(cat)
        for k, p in PRESETS.items():
            if p["category"] != cat:
                continue
            ends = " | ".join(" / ".join(p["ends"][e]) for e in ("a", "b"))
            print(f"  {k:<15} {p['label']:<45} {ends}")
    print("Jackets")
    for k, j in JACKETS.items():
        print(f"  {k:<15} {j['label']:<8} friction {j['friction']}")
    return 0


def _cmd_ends(_args) -> int:
    print("Connector ends (any of them can go on either end of any cable):")
    for key, spec in CONNECTORS.items():
        inline = f"{key}_inline ({spec.inline_name})" if spec.inline else ""
        print(f"  {key + '_plug':<16} {spec.plug_name:<24} {spec.gender:<6} {keying_of(spec):<10} {inline}")
    print("Other ends:")
    print("  cut              clean cut")
    print("  stripped         jacket removed, cores out with bare copper tips")
    return 0


def _cmd_generate(args) -> int:
    simready.check_arguments(args)
    off = set(VARIATION_HELP) if args.nominal else set(args.no_vary)
    var = Variations(**{k: k not in off for k in VARIATION_HELP})
    ends = {k: v for k, v in (("a", args.end_a), ("b", args.end_b)) if v}
    scene = generate_scene(
        args.preset,
        args.count,
        args.seed,
        var,
        layout=args.layout,
        ends=ends,
        length=args.length,
        max_segments=args.max_segments,
        color=args.color,
        youngs_modulus=args.modulus,
    )
    out = write_outputs(scene, args.out, physics=args.physics, engines=args.engines)
    print(json.dumps(summarize(scene), indent=2, ensure_ascii=False))
    print(f"written to {out}")
    if args.usdz:
        for package in usdz.package_pack(out):
            print(f"package {package}")
    if args.simready:
        describe = simready.by_class(SIMREADY, SIMREADY_PRESETS)
        files = simready.export_pack(out, author=args.author, license=args.license, describe=describe)
        print(f"simready: {len(files)} assets in {Path(out) / 'simready'}")
    return 0


def _cmd_preview(args) -> int:
    from . import render

    for folder in args.folders:
        print(render.sheet(folder))
    return 0


def _cmd_connectors(args) -> int:
    from . import render

    print(render.connectors_sheet(args.out))
    return 0


def _cmd_sim_test(args) -> int:
    try:
        import mujoco  # noqa: F401
    except ImportError:
        print("the simulation test needs MuJoCo: pip install 'filaire[sim]'", file=sys.stderr)
        return 2
    from .sim.checks import run_folder

    report = run_folder(args.folder, cables=args.cables, seconds=args.seconds, out=args.out)
    return 0 if report["passed"] else 1


def _cmd_blender_test(args) -> int:
    from .blender.checks import blender_test

    try:
        report = blender_test(args.folder, args.cables, args.seconds, args.mode, args.blender)
    except RuntimeError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(f"{report['passed']}/{report['total']} passed (Blender, {args.mode})")
    if args.mode == "naive":
        return 0  # a comparison: rigid bodies set by hand are expected to come apart
    return 0 if report["passed"] == report["total"] else 1


def _cmd_blender_addon(args) -> int:
    from .blender import write_addon

    path = write_addon(args.out)
    print(path)
    print("Blender 4.4+: Edit > Preferences > Get Extensions > Install from Disk, then File > Import > USD")
    if str(path).endswith(".py"):
        print(f"or open Blender on a file, without installing: blender -P {path} -- file.usdc")
    return 0


GENERATE_EXAMPLES = (
    ("filaire generate", "6 USB-C cables, 1 m, the preset's ends, layouts and colours"),
    ("filaire generate --preset ethernet --count 10 --seed 3", "10 Ethernet cords, another draw"),
    ("filaire generate --preset hdmi --length preset --layout coil", "retail lengths, coiled on the floor"),
    ("filaire generate --preset usb_c --end-b usb_c_inline", "USB-C extension cords (filaire ends)"),
    (
        "filaire generate --preset power_c13 --no-vary color,ends",
        "first colour and ends; the rest still drawn",
    ),
)


def _generate_epilog() -> str:
    width = max(len(a) for a in VARIATION_HELP)
    aspects = "\n".join(
        textwrap.fill(h, 96, initial_indent=f"  {a:<{width}}  ", subsequent_indent=" " * (width + 4))
        for a, h in VARIATION_HELP.items()
    )
    examples = "\n".join(f"  {c}\n      {h}" for c, h in GENERATE_EXAMPLES)
    return (
        "aspects (--no-vary; each has its own random stream, so turning one off leaves the others):\n"
        f"{aspects}\n\n"
        "lists: 'filaire list' (presets), 'filaire ends' (end variants)\n\n"
        f"examples:\n{examples}\n\n"
        "documentation: https://github.com/drscaon/filaire/blob/main/docs/usage.md"
    )


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="filaire",
        description="Standard cable assets generator for Physical AI, exporting to OpenUSD.",
    )
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = ap.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="list cable presets and jackets").set_defaults(func=_cmd_list)
    sub.add_parser("ends", help="list the end variants (connectors, cut, stripped)").set_defaults(
        func=_cmd_ends
    )

    g = sub.add_parser(
        "generate",
        help="generate cables and an OpenUSD scene",
        description="Generate cables of one preset, their pack tables and an OpenUSD scene, in "
        "<out>/<preset>.",
        epilog=_generate_epilog(),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    g.add_argument(
        "--preset",
        default="usb_c",
        choices=sorted(PRESETS),
        metavar="PRESET",
        help="cable type (default: usb_c); 'filaire list' shows each preset",
    )
    g.add_argument(
        "--count", type=_positive_int, default=6, metavar="N", help="number of cables (default: 6)"
    )
    g.add_argument(
        "--seed",
        type=int,
        default=1,
        metavar="S",
        help="random seed: the same options and seed give the same cables (default: 1)",
    )
    g.add_argument(
        "--length",
        type=_length,
        default=DEFAULT_LENGTH,
        metavar="M",
        help="length of every cable in m, or 'preset' for the preset's retail lengths, ± their tolerance "
        "(default: 1)",
    )
    g.add_argument(
        "--end-a",
        type=_end,
        default=None,
        metavar="END",
        help="end variant of end A for every cable, any name 'filaire ends' lists, on any preset "
        "(default: the preset's draw)",
    )
    g.add_argument(
        "--end-b",
        type=_end,
        default=None,
        metavar="END",
        help="end variant of end B, independent of end A (default: the preset's draw)",
    )
    g.add_argument(
        "--layout",
        choices=LAYOUTS,
        default=None,
        help="how the cables lie: straight, slack (a random smooth curve) or coil (a flat coil on the "
        "floor; refused for a cable too short for a loop and a half, and for wide flat cables, which it "
        "would bend edgewise) (default: the preset's draw)",
    )
    g.add_argument(
        "--color",
        type=_color,
        default=None,
        metavar="#RRGGBB",
        help="jacket colour of every cable, #rrggbb, e.g. #1c1c1c (default: the preset's draw)",
    )
    g.add_argument(
        "--modulus",
        type=_positive_float,
        default=None,
        metavar="MPA",
        help="effective Young's modulus of every cable in MPa, which sets its bending stiffness "
        "(default: drawn per cable in the preset's range; 10 to 300 MPa over the presets)",
    )
    g.add_argument(
        "--max-segments",
        type=_positive_int,
        default=400,
        metavar="N",
        help="upper bound on the rigid segments of a cable; beyond it the segments get longer (default: 400)",
    )
    g.add_argument(
        "--out",
        default="output",
        metavar="DIR",
        help="output root folder; the pack goes in DIR/<preset> (default: output)",
    )
    g.add_argument(
        "--no-physics",
        dest="physics",
        action="store_false",
        help="visual assets only: no rigid bodies, colliders, joints, physics scene or ground",
    )
    g.add_argument(
        "--engines",
        type=engine_list,
        default=ENGINES,
        metavar="LIST",
        help=f"engine layers beside each file, comma-separated, or none (default: {','.join(ENGINES)})",
    )
    g.add_argument(
        "--usdz",
        action="store_true",
        help="also write the pack's file as one .usdz package, with what it depends on and its engine layers",
    )
    simready.add_arguments(g)
    g.add_argument(
        "--no-vary",
        metavar="ASPECTS",
        type=_aspects(tuple(VARIATION_HELP)),
        default=(),
        help="aspects that stay nominal, comma-separated, the others unchanged (list below)",
    )
    g.add_argument("--nominal", action="store_true", help="no aspect varies: the nominal cable")
    g.set_defaults(func=_cmd_generate)

    p = sub.add_parser("preview", help="top view of generated cables (needs matplotlib)")
    p.add_argument("folders", nargs="+", type=_generated, help="generated folders, output/<preset>")
    p.set_defaults(func=_cmd_preview)

    c = sub.add_parser("connectors", help="sheet of every plug face and its receptacle (needs matplotlib)")
    c.add_argument("--out", default="connectors.png")
    c.set_defaults(func=_cmd_connectors)

    s = sub.add_parser("sim-test", help="check the generated assets in MuJoCo (needs mujoco)")
    s.add_argument("folder", type=_generated, help="a generated folder, output/<preset>")
    s.add_argument(
        "--cables", type=_positive_int, default=2, help="cables dropped on the ground (default: 2)"
    )
    s.add_argument(
        "--seconds", type=_positive_float, default=3.0, help="simulated time of the drop (default: 3)"
    )
    s.add_argument("--out", default=None, help="report folder (default: <folder>/sim_test)")
    s.set_defaults(func=_cmd_sim_test)

    b = sub.add_parser(
        "blender-test", help="the drop check in Blender, through the add-on (needs bpy or Blender)"
    )
    b.add_argument("folder", type=_generated, help="a generated folder, output/<preset>")
    b.add_argument("--cables", type=_positive_int, default=1, help="cables dropped (default: 1)")
    b.add_argument("--seconds", type=_positive_float, default=1.5, help="simulated time (default: 1.5)")
    b.add_argument(
        "--mode",
        choices=("setup", "naive"),
        default="setup",
        help="setup: imported through the add-on (default); naive: every mesh a rigid body by hand",
    )
    b.add_argument("--blender", default=None, help="Blender executable (default: the bpy module, then PATH)")
    b.set_defaults(func=_cmd_blender_test)

    a = sub.add_parser("blender-addon", help="write the Blender add-on (physics set up on USD import)")
    a.add_argument("--out", default="filaire_physics.zip", help=".zip (extension) or .py (add-on or script)")
    a.set_defaults(func=_cmd_blender_addon)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    # A console that is not UTF-8 (cp1252 on Windows) has no diameter or ohm
    # sign: print "?" in its place instead of failing.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    try:
        return args.func(args)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
