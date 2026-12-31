"""Generation of a set of cables from a preset, and of the matching fixed receptacles."""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from . import articulated
from .cable import Cable, build_cable, coil_of
from .catalog import PRESETS, end_connector
from .centerline import LAYOUTS, MIN_LOOPS
from .connectors import CONNECTORS, draw_extraction, draw_opening, drawn_mating, toleranced
from .contract import ENGINES
from .pack import write_pack

# independent random streams per cable, one per aspect: turning a variation off
# leaves the draws of the other aspects unchanged
_STREAMS = {
    "length": 0,
    "layout": 1,
    "shape": 2,
    "ends": 3,
    "color": 4,
    "stiffness": 5,
    "density": 6,
    "leads": 7,
    "clearance": 8,
    "mating": 9,
    "thread": 10,  # an articulated plug's thread clearance (aspect: clearance)
    "spring": 11,  # an articulated plug's spring force (aspect: mating)
}


@dataclass
class Variations:
    """Which aspects vary from one cable to the next (all on by default)."""

    length: bool = True  # nominal length drawn, actual length around it (off: first length, exact)
    layout: bool = True  # layout drawn from the preset (off: first layout)
    ends: bool = True  # end variants drawn (off: the first variant of each end)
    color: bool = True  # jacket colour drawn (off: first colour)
    stiffness: bool = True  # Young's modulus drawn in the preset's range (off: middle)
    density: bool = True  # linear density drawn in the range (off: middle)
    clearance: bool = True  # receptacle openings drawn in their published tolerance (off: nominal)
    mating: bool = True  # fixed receptacles' extraction force drawn in its published limits (off: middle)


@dataclass
class Scene:
    preset_key: str
    preset: dict
    cables: list
    seed: int
    variations: Variations = field(default_factory=Variations)

    @property
    def connectors(self) -> list[str]:
        """Connector families used by the cables' ends (every authored variant)."""
        out = []
        for c in self.cables:
            for side in c.ends.values():
                for variant in side:
                    key, _ = end_connector(variant)
                    if key and key not in out:
                        out.append(key)
        return out


def _rng(seed: int, index: int, stream: str) -> np.random.Generator:
    return np.random.default_rng([seed, index, _STREAMS[stream]])


def _weighted(rng, weights: dict):
    keys = list(weights)
    p = np.asarray([weights[k] for k in keys], float)
    return keys[int(rng.choice(len(keys), p=p / p.sum()))]


DEFAULT_LENGTH = 1.0  # m


def end_variants(preset_key: str, end: str, forced: str | None = None) -> list[str]:
    """Variants authored for one end: the preset's, a forced one, then cut and stripped."""
    out = list(PRESETS[preset_key]["ends"][end])
    for v in (forced, "cut", "stripped"):
        if v is not None and v not in out:
            out.append(v)
    return out


def make_cable(
    preset_key: str,
    index: int,
    seed: int,
    var: Variations,
    layout: str | None = None,
    ends: dict | None = None,
    length: float | None = DEFAULT_LENGTH,
    max_segments: int = 400,
    color: str | None = None,
    youngs_modulus: float | None = None,
) -> Cable:
    """One cable. length in m (None: drawn from the preset's retail lengths), modulus in MPa."""
    pr = PRESETS[preset_key]
    options = {end: end_variants(preset_key, end, _known((ends or {}).get(end))) for end in ("a", "b")}
    lengths = pr["lengths"]
    if layout is not None and layout not in LAYOUTS:
        raise ValueError(f"unknown layout {layout!r}; choose from {', '.join(LAYOUTS)}")
    shortest = shortest_coil(preset_key, options)
    if layout == "coil":
        lengths = _coilable(preset_key, lengths, length, shortest)
    if length is not None:
        if length <= 0:
            raise ValueError(f"length must be positive, got {length}")
        nominal = actual = float(length)
    elif var.length:
        rng = _rng(seed, index, "length")
        nominal = float(_weighted(rng, lengths))
        k = 1.0 + pr["tolerance"] * float(np.clip(rng.standard_normal(), -2.5, 2.5))
        actual = nominal * k
    else:
        nominal = actual = float(next(iter(lengths)))

    if layout is None:
        layout = (
            _weighted(_rng(seed, index, "layout"), pr["layouts"]) if var.layout else next(iter(pr["layouts"]))
        )
        if layout == "coil" and nominal < shortest:
            layout = "slack"  # too short to coil: it lies as the others do

    selected = {}
    rng_ends = _rng(seed, index, "ends")
    for end in ("a", "b"):
        forced = (ends or {}).get(end)
        drawn = pr["ends"][end]
        pick = _weighted(rng_ends, drawn) if var.ends else next(iter(drawn))  # always drawn: same stream
        selected[end] = forced if forced is not None else pick

    if color is None:
        color = (
            pr["colors"][int(_rng(seed, index, "color").integers(len(pr["colors"])))]
            if var.color
            else pr["colors"][0]
        )
    e_lo, e_hi = pr["youngs_modulus"]
    if youngs_modulus is not None:
        E = float(youngs_modulus)
    else:
        E = _rng(seed, index, "stiffness").uniform(e_lo, e_hi) if var.stiffness else (e_lo + e_hi) / 2
    d_lo, d_hi = pr["linear_density"]
    rho = _rng(seed, index, "density").uniform(d_lo, d_hi) if var.density else (d_lo + d_hi) / 2

    leads = (0.0, 0.0)
    if "coil" in pr:  # straight wire between each plug and the coil, drawn per end
        l_lo, l_hi = pr["coil"]["leads"]
        leads = tuple(
            float(x) * 1e-3
            for x in (
                _rng(seed, index, "leads").uniform(l_lo, l_hi, 2) if var.length else ((l_lo + l_hi) / 2,) * 2
            )
        )

    # the opening of a receptacle on the cable, per end, uniform over its published tolerance
    openings = {}
    rng_clearance = _rng(seed, index, "clearance")
    for end in ("a", "b"):
        for variant in options[end]:
            key, role = end_connector(variant)
            if key and role == "inline" and toleranced(CONNECTORS[key]):
                drawn_opening = draw_opening(CONNECTORS[key], rng_clearance)  # always drawn: same stream
                if var.clearance:
                    openings[end] = drawn_opening

    # an articulated plug (FC, LC): its ferrule's spring force in the standard's range (mating aspect)
    # and, for a threaded one, its nut's thread clearance in the 6H band (clearance aspect), per end
    articulations = {}
    rng_thread, rng_spring = _rng(seed, index, "thread"), _rng(seed, index, "spring")
    for end in ("a", "b"):
        kinds = [CONNECTORS[k].articulated for k, _ in map(end_connector, options[end]) if k]
        kinds = [k for k in kinds if k in articulated.SPRUNG]  # only these draw anything
        if not kinds:
            continue
        u_thread, u_spring = float(rng_thread.uniform()), float(rng_spring.uniform())  # always drawn
        articulations[end] = articulated.draw(kinds[0], u_spring, u_thread, var.mating, var.clearance)

    return build_cable(
        name=f"{preset_key}_{index:03d}",
        preset_key=preset_key,
        index=index,
        length=actual,
        nominal_length=nominal,
        layout=layout,
        color=color,
        youngs_modulus=E * 1e6,
        linear_density=rho * 1e-3,
        selected=selected,
        end_options=options,
        rng_layout=_rng(seed, index, "shape"),
        max_segments=max_segments,
        coil_leads=leads,
        openings=openings,
        articulations=articulations,
    )


def all_end_variants() -> list[str]:
    """Every end variant Filaire can build: plugs, receptacles on a cable, cut, stripped."""
    out = []
    for key, spec in CONNECTORS.items():
        out.append(f"{key}_plug")
        if spec.inline is not None:
            out.append(f"{key}_inline")
    return out + ["cut", "stripped"]


def _known(variant: str | None) -> str | None:
    return variant if variant is None else check_end_variant(variant)


def check_end_variant(variant: str) -> str:
    if variant not in all_end_variants():
        raise ValueError(f"unknown end {variant!r}; choose from {', '.join(all_end_variants())}")
    return variant


def _footprint(c: Cable) -> tuple[np.ndarray, np.ndarray]:
    pts = [s.center for s in c.segments]
    for end in c.ends.values():
        for e in end.values():
            pts.append(e.origin)
    pts = np.asarray(pts)
    m = 0.06
    return pts.min(0)[:2] - m, pts.max(0)[:2] + m


EDGEWISE_MAX = 10.0  # a flat cable is coiled only if edgewise it is at most this much stiffer


def coils(profile: tuple) -> bool:
    """Whether a cable of this profile can lie coiled flat on the ground. A coil in the ground plane
    bends a flat cable edgewise, about its width: (width / thickness)² stiffer than flatwise. A SATA
    cable (8.4 × 1.6 mm, 28 times) coiled at 0.1 m holds about 0.2 N·m, which the friction of its
    20 g/m cannot hold: released, it springs straight at tens of m/s. A servo lead (3.2 × 1.05 mm,
    9 times) coils and stays stable in MuJoCo."""
    if profile[0] != "flat":
        return True
    n, pitch, thickness = profile[1:]
    return (n * pitch / thickness) ** 2 <= EDGEWISE_MAX


def shortest_coil(preset_key: str, options: dict | None = None) -> float:
    """The length in m from which a cable of this preset can lie coiled: what a loop and a half
    (centerline.MIN_LOOPS) takes at its tightest, with room for its ends. Infinite for a wide flat
    cable, which is never coiled (coils). options: the variants of each end, the preset's by default."""
    pr = PRESETS[preset_key]
    if not coils(pr["profile"]):
        return math.inf
    options = options or {end: end_variants(preset_key, end) for end in ("a", "b")}
    needed = coil_of(preset_key, options)[0].length(MIN_LOOPS)
    if "coil" in pr:  # a coiled cord's straight leads come on top of its length
        needed -= 2 * pr["coil"]["leads"][0] * 1e-3
    return needed


def _coilable(preset_key: str, lengths: dict, length: float | None, shortest: float) -> dict:
    """The retail lengths of a preset that can lie coiled; an error when the length asked for, or every
    retail length, is too short for it."""
    pr = PRESETS[preset_key]
    if math.isinf(shortest):
        raise ValueError(
            f"{preset_key} is a flat cable {pr['profile'][1] * pr['profile'][2]:g} mm wide: coiled flat on "
            "the ground it would be bent edgewise, about its stiff axis; choose straight or slack"
        )
    if length is not None:
        long_enough, given = lengths, f"{length:g} m"
        short = 0 < length < shortest
    else:
        long_enough = {x: w for x, w in lengths.items() if x >= shortest}
        given, short = f"{max(lengths):g} m, its longest in the shops,", not long_enough
    if short:
        raise ValueError(
            f"{preset_key}: {given} is too short to lie coiled, which takes "
            f"{math.ceil(shortest * 100) / 100:g} m; choose straight or slack, or a longer cable"
        )
    return long_enough


def _layout_rows(cables: list[Cable], row_width: float = 3.0) -> None:
    """Place the cables side by side in rows on the ground, without overlap."""
    x = y = row_h = 0.0
    for c in cables:
        lo, hi = _footprint(c)
        w, h = hi - lo
        if x > 0 and x + w > max(row_width, w):
            x, y, row_h = 0.0, y - row_h, 0.0
        c.position = (float(x - lo[0]), float(y - hi[1]), 0.0)
        x += w
        row_h = max(row_h, h)


def generate_scene(
    preset_key: str,
    count: int = 8,
    seed: int = 1,
    variations: Variations | None = None,
    layout: str | None = None,
    ends: dict | None = None,
    length: float | None = DEFAULT_LENGTH,
    max_segments: int = 400,
    color: str | None = None,
    youngs_modulus: float | None = None,
) -> Scene:
    """count cables of a preset, laid out side by side.

    length: m, 1 m by default; None draws the preset's retail lengths.
    ends: {"a": variant, "b": variant}, each end independently; any variant of
    `all_end_variants()`, not only the preset's.
    """
    if preset_key not in PRESETS:
        raise ValueError(f"unknown preset {preset_key!r}; choose from {', '.join(PRESETS)}")
    var = variations or Variations()
    cables = [
        make_cable(preset_key, i, seed, var, layout, ends, length, max_segments, color, youngs_modulus)
        for i in range(count)
    ]
    _layout_rows(cables)
    return Scene(preset_key, PRESETS[preset_key], cables, seed, var)


# ------------------------------------------------------------------ outputs

SOCKET_INDEX = 1_000_000  # the fixed receptacles draw from their own streams, past any cable's index


def socket_openings(keys: list[str], seed: int, var: Variations) -> dict:
    """The opening drawn for each fixed receptacle of a scene (mm, width and height), uniform over
    its published tolerance; families without one are not drawn."""
    out = {}
    for i, key in enumerate(keys):
        if toleranced(CONNECTORS[key]) and var.clearance:
            out[key] = draw_opening(CONNECTORS[key], _rng(seed, SOCKET_INDEX + i, "clearance"))
    return out


def socket_extractions(keys: list[str], seed: int, var: Variations) -> dict:
    """The extraction force drawn for each fixed receptacle of a scene (N), uniform over its published
    limits (the middle when the mating aspect is off); families without both limits are not drawn."""
    out = {}
    for i, key in enumerate(keys):
        spec = CONNECTORS[key]
        if drawn_mating(spec):
            force = draw_extraction(spec, _rng(seed, SOCKET_INDEX + i, "mating"))  # always drawn: same stream
            out[key] = force if var.mating else sum(spec.mating.extraction) / 2
    return out


def socket_threads(keys: list[str], seed: int, var: Variations) -> dict:
    """The thread clearance drawn for each articulated fixed receptacle (m, radial per side), in the
    6g band of an external thread (the middle when the clearance aspect is off)."""
    out = {}
    for i, key in enumerate(keys):
        kind = CONNECTORS[key].articulated
        if kind in articulated.THREADED:
            u = float(_rng(seed, SOCKET_INDEX + i, "thread").uniform())  # always drawn: same stream
            lo, hi = articulated.thread_range(kind, "external")
            out[key] = lo + (u if var.clearance else 0.5) * (hi - lo)
    return out


def summarize(scene: Scene) -> dict:
    cs = scene.cables
    masses = np.array([c.mass + c.end_mass("a") + c.end_mass("b") for c in cs])
    ei = np.array([c.bending_stiffness[0] for c in cs])
    return {
        "preset": scene.preset_key,
        "label": scene.preset["label"],
        "count": len(cs),
        "seed": scene.seed,
        "variations": asdict(scene.variations),
        "layouts": dict(Counter(c.layout for c in cs)),
        "end_a": dict(Counter(c.selected["a"] for c in cs)),
        "end_b": dict(Counter(c.selected["b"] for c in cs)),
        "colors": dict(Counter(c.color for c in cs)),
        "length_m": {
            "min": round(float(min(c.length for c in cs)), 3),
            "max": round(float(max(c.length for c in cs)), 3),
        },
        "mass_g": {"min": round(float(masses.min()) * 1e3, 1), "max": round(float(masses.max()) * 1e3, 1)},
        "bending_stiffness_nm2": {"min": float(f"{ei.min():.4g}"), "max": float(f"{ei.max():.4g}")},
        "segments": {"min": min(len(c.segments) for c in cs), "max": max(len(c.segments) for c in cs)},
        "connectors": scene.connectors,
    }


def write_outputs(
    scene: Scene, out_root: str | Path = "output", physics: bool = True, engines=ENGINES
) -> Path:
    """Write the OpenUSD files and the pack's table and manifest (instances.csv,
    manifest.json) under out_root/<preset>.

    physics=False writes visual assets only: no rigid bodies, colliders, joints, physics
    materials, physics scene or ground (the cables keep their filaire:* attributes).
    engines: the engine layers written beside each file with physics, among ENGINES (contract,
    section 9); Filaire writes "physx" and "newton", and has nothing for "omniphysics"."""
    from . import newton, physx
    from .usd_export import export_cables, export_sockets

    unknown = set(engines) - set(ENGINES)
    if unknown:
        raise ValueError(f"unknown engine {sorted(unknown)[0]!r}; expected some of {', '.join(ENGINES)}")

    out = Path(out_root) / scene.preset_key
    out.mkdir(parents=True, exist_ok=True)
    files = [export_cables(out / f"filaire_{scene.preset_key}.usdc", scene, physics=physics)]
    if scene.connectors:
        openings = socket_openings(scene.connectors, scene.seed, scene.variations)
        extractions = socket_extractions(scene.connectors, scene.seed, scene.variations)
        files.append(
            export_sockets(
                out / "sockets.usdc",
                scene.connectors,
                physics,
                scene.seed,
                openings,
                extractions,
                scene.variations.mating,
                socket_threads(scene.connectors, scene.seed, scene.variations),
                scene.variations.clearance,
            )
        )
    for file in files:  # what only one engine reads: a layer over each file (physx.py, newton.py)
        for name, module in (("physx", physx), ("newton", newton)):
            if physics and name in engines:
                module.write_overlay(file)
            else:
                module.overlay_path(file).unlink(missing_ok=True)
    # instances.csv (one row per cable and per socket, read back from the files) and manifest.json
    aspects = [name for name, on in asdict(scene.variations).items() if on]
    extra = {c.name: {"jacket": c.jacket} for c in scene.cables}
    write_pack(out, scene.preset_key, scene.seed, aspects, summary=summarize(scene), extra=extra)
    return out
