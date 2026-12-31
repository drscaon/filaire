"""One cable: cross-section, physical properties, rigid segments, ends.

Physics model (engine-neutral, written to OpenUSD with UsdPhysics):

- the cable is a chain of N rigid segments of length L along its centre
  line; segment frames have x along the cable, y across its width (the
  profile's u axis, horizontal when the cable lies flat) and z = x × y;
- consecutive segments are linked by a joint at their common end point,
  with three rotational springs: twist about x (G·J / L), bending about y
  (E·I_y / L) and about z (E·I_z / L), the discrete form of a Kirchhoff rod;
  the rest shape is straight, or the coil itself for a cable that lies coiled;
- the springs have a damping of stiffness × `DAMPING_TIME`;
- a coiled cord is modelled along its axis (the coil is in the visual
  mesh only): the springs are those of a helical spring seen as a rod
  (Wahl's close-coiled spring formulas), plus an axial spring per joint that
  lets the coil stretch.

All lengths in metres, masses in kilograms, stiffness in SI units.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from functools import cache

import numpy as np
from scipy.spatial.transform import Rotation

from . import articulated
from . import centerline as cl
from . import geometry2d as g2
from .catalog import POISSON, PRESETS, end_connector
from .connectors import (
    CONNECTORS,
    MM,
    Part,
    part_mesh,
    plug_looks,
    plug_parts,
    receptacle_looks,
    receptacle_parts,
    with_opening,
)
from .mesh3d import TriMesh, mass_properties, merge, submesh, sweep

DAMPING_TIME = 0.01  # s: joint damping = stiffness × DAMPING_TIME
UP = np.array([0.0, 0.0, 1.0])
COPPER = "#c47a3d"
STRIP_INSULATION = 0.012  # m of insulated core out of the jacket
STRIP_COPPER = 0.006  # m of bare copper after it
BEND = 4  # × the width: the smallest radius a coil bends a cable to, unless its preset gives one


# ------------------------------------------------------------- cross-section


def profile_region(profile: tuple):
    """Cross-section in metres: x across the width, y across the height."""
    kind = profile[0]
    if kind == "round":
        return g2.circle(profile[1] * MM)
    if kind == "figure8":
        d = profile[1] * MM
        return g2.union(g2.circle(d, -d / 2), g2.circle(d, d / 2), g2.rect(d, 0.55 * d))
    if kind == "flat":
        n, pitch, t = profile[1:]
        return g2.stadium(n * pitch * MM, t * MM)
    raise ValueError(f"unknown profile {kind!r}")


def section(profile: tuple) -> dict:
    """Area, second moments and torsion constant of the cross-section (m², m⁴)."""
    region = profile_region(profile)
    s = g2.section_properties(region)
    kind = profile[0]
    if kind == "round":
        r = profile[1] * MM / 2
        j = math.pi * r**4 / 2
    elif kind == "figure8":
        r = profile[1] * MM / 2
        j = 2 * math.pi * r**4 / 2  # two cores twisting side by side, order of magnitude
    else:
        b, t = s["width"], s["height"]
        j = b * t**3 / 3 * (1 - 0.63 * t / b)  # thin rectangle (Roark)
    return {
        "area": s["area"],
        "Iy": s["Iuu"],  # bending about the width axis (the soft axis of a flat cable)
        "Iz": s["Ivv"],
        "J": j,
        "width": s["width"],
        "height": s["height"],
    }


def _ring(profile: tuple, segments: int = 16) -> np.ndarray:
    """Profile outline for the visual tube, counter-clockwise (m)."""
    kind = profile[0]
    if kind == "round":
        r = profile[1] * MM / 2
        a = np.linspace(0, 2 * math.pi, segments, endpoint=False)
        return np.c_[r * np.cos(a), r * np.sin(a)]
    region = profile_region(profile).simplify(0.02 * profile_region(profile).bounds[3])
    ring = g2.ring_points(region)
    # vertices on the boundaries between side-by-side wires, so that each face of the tube lies
    # on one wire and takes its colour (stripes): a flat cable's top is otherwise one wide face
    cores, _ = _core_layout(profile, profile[1] if kind == "flat" else 2)
    cuts = (cores[1:, 0] + cores[:-1, 0]) / 2
    out = []
    for p, q in zip(ring, np.roll(ring, -1, axis=0), strict=True):
        out.append(p)
        ts = sorted((x - p[0]) / (q[0] - p[0]) for x in cuts if (p[0] - x) * (q[0] - x) < 0)
        out += [p + t * (q - p) for t in ts if 1e-6 < t < 1 - 1e-6]
    return np.array(out)


# ----------------------------------------------------------------- the cable


@dataclass
class End:
    """One variant of one end of the cable, in its own frame."""

    variant: str
    connector: str | None
    role: str  # plug | inline | cut | stripped
    rotation: np.ndarray  # frame in cable coordinates (columns = axes)
    origin: np.ndarray
    visuals: list = field(default_factory=list)  # [(TriMesh, colour, kind)]
    hulls: list = field(default_factory=list)  # convex point sets (frame coordinates)
    mass: float = 0.0
    com: np.ndarray = field(default_factory=lambda: np.zeros(3))
    inertia: np.ndarray = field(default_factory=lambda: np.zeros((3, 3)))
    opening: tuple | None = None  # a receptacle's opening drawn for it (mm), None: nominal
    # parts that move on joints of their own (moving.MovingPart: a coupling nut, a sprung ferrule),
    # in the end's frame at rest; the Body above is the part the cable holds
    moving: list = field(default_factory=list)
    drawn: dict = field(default_factory=dict)  # what was drawn for an articulated plug (articulated.py)


@dataclass
class Segment:
    center: np.ndarray
    rotation: np.ndarray  # columns: x along the cable, y across, z up-ish
    length: float
    visual: TriMesh
    lead: bool = False  # straight wire at a coiled cord's end (no coil around it)


@dataclass
class Cable:
    name: str
    preset_key: str
    index: int
    length: float  # m, of the cable between its ends (axis length for a coiled cord)
    nominal_length: float
    layout: str
    color: str
    jacket: str
    profile: tuple
    section: dict
    youngs_modulus: float  # Pa, effective
    shear_modulus: float
    linear_density: float  # kg/m along the axis
    bending_stiffness: tuple  # (E·I_y, E·I_z) N·m², of the rod model
    torsional_stiffness: float  # N·m²
    axial_stiffness: float | None  # N/m of the whole coil (coiled cords), else None
    coil: dict | None
    segments: list
    ends: dict  # {"a": {variant: End}, "b": {...}}
    selected: dict  # {"a": variant, "b": variant}
    position: tuple = (0.0, 0.0, 0.0)
    stripes: tuple | None = None  # jacket colour of each wire, across the width (flat, figure-8)
    # {"a" | "b": (width, height) mm}: the opening drawn for an end's receptacle on the cable
    openings: dict = field(default_factory=dict)
    # {"a" | "b": {name: value}}: what was drawn for an end's articulated plug (articulated.py)
    articulations: dict = field(default_factory=dict)

    def jacket_pieces(self, mesh: TriMesh) -> list[tuple[TriMesh, str]]:
        """A segment's tube (in the segment's frame) by colour: one piece per wire colour when the
        cable has stripes (a servo lead's brown, red and orange wires), else the whole tube."""
        if not self.stripes or not len(mesh.faces) or self.coil:
            return [(mesh, self.color)]
        return stripe_pieces(mesh, self.profile, self.stripes)

    @property
    def segment_length(self) -> float:
        """Nominal segment length: the cable's length over its segment count (the springs use it)."""
        return self.length / len(self.segments)

    @property
    def joint_stiffness(self) -> dict:
        """Per-joint spring constants: twist, bend_y, bend_z (N·m/rad), axial (N/m).
        For a coiled cord, those of the coil; see joint_stiffness_at for its straight leads."""
        L = self.segment_length
        out = {
            "twist": self.torsional_stiffness / L,
            "bend_y": self.bending_stiffness[0] / L,
            "bend_z": self.bending_stiffness[1] / L,
        }
        if self.axial_stiffness is not None:
            out["axial"] = self.axial_stiffness * (len(self.segments) - 1)
        return out

    def joint_stiffness_at(self, i: int) -> dict:
        """Spring constants of joint i (between segments i and i + 1). In a coiled cord's straight
        lead the joint bends and twists like the bare wire, and does not stretch (no axial key)."""
        if not (self.coil and self.segments[i].lead and self.segments[i + 1].lead):
            return self.joint_stiffness
        L = self.segment_length
        ei, gj = self.coil["lead_stiffness"]
        return {"twist": gj / L, "bend_y": ei / L, "bend_z": ei / L}

    @property
    def rest_shape(self) -> str:
        """The shape the springs hold: "coiled" for a coiled cable, which has taken the shape it was
        stored in, "straight" for the others."""
        return "coiled" if self.layout == "coil" else "straight"

    def rest_frames(self, i: int) -> tuple[np.ndarray, np.ndarray]:
        """Joint i's frame in each of its two segments: the springs are at rest where they coincide.
        Along the segments when the cable is at rest straight; halfway between the two segments as
        they lie when it is at rest coiled."""
        if self.rest_shape == "straight":
            return np.eye(3), np.eye(3)
        r0, r1 = self.segments[i].rotation, self.segments[i + 1].rotation
        turn = Rotation.from_matrix(r0.T @ r1).as_rotvec()
        middle = r0 @ Rotation.from_rotvec(turn / 2).as_matrix()
        return r0.T @ middle, r1.T @ middle

    def axial_range(self) -> tuple[float, float] | None:
        """Travel of a coil joint along the axis, m: a close-coiled cord does not compress (its
        turns touch at rest) and stretches at most until its wire is straight."""
        if not self.coil:
            return None
        return 0.0, self.segment_length * (self.coil["wire_per_axis"] - 1.0)

    def segment_density(self, seg: Segment) -> float:
        """Mass per metre along the segment: the bare wire in a lead, the coil elsewhere."""
        return self.coil["wire_density"] if self.coil and seg.lead else self.linear_density

    def segment_radius(self, seg: Segment) -> float:
        """Collision radius of a round segment (coil or lead) or of a round cable."""
        if self.coil:
            return self.coil["wire"] / 2 if seg.lead else (self.coil["diameter"] + self.coil["wire"]) / 2
        return self.section["width"] / 2

    @property
    def mass(self) -> float:
        return float(sum(self.segment_density(sg) for sg in self.segments) * self.segment_length)

    def end_mass(self, end: str) -> float:
        e = self.ends[end][self.selected[end]]
        return e.mass + sum(m.mass for m in e.moving)


def _segment_length(width: float, length: float, max_segments: int) -> float:
    L = min(max(1.5 * width, 0.004), 0.02)
    return max(L, length / max_segments)


def _height_profile(s: np.ndarray, length: float, r: float, h_a: float, h_b: float) -> np.ndarray:
    """Cable centre height: on the ground, rising smoothly to the connectors' axes at the ends."""
    ramp = min(0.08, length / 3)

    def smooth(x):
        x = np.clip(x, 0.0, 1.0)
        return x * x * (3 - 2 * x)

    return r + (h_a - r) * smooth(1 - s / ramp) + (h_b - r) * smooth(1 - (length - s) / ramp)


def _frame(z_axis: np.ndarray) -> np.ndarray:
    """Right-handed frame with the given z axis and y as close to up as possible."""
    z = z_axis / np.linalg.norm(z_axis)
    x = np.cross(UP, z)
    if np.linalg.norm(x) < 1e-6:
        x = np.array([1.0, 0.0, 0.0])
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    return np.c_[x, y, z]


def _hex_to_rgb(color: str) -> tuple:
    c = color.lstrip("#")
    return tuple(int(c[i : i + 2], 16) / 255 for i in (0, 2, 4))


def connector_end(
    variant: str,
    cable_color: str,
    opening: tuple[float, float] | None = None,
    articulation: dict | None = None,
) -> End:
    """Geometry of a connector variant in its own frame (origin on the mating plane).

    opening: a receptacle's opening (mm, width and height), drawn for it; None: the nominal one.
    articulation: for an articulated plug, what was drawn for it (articulated.py: spring_force N,
    nut_clearance m); None: the middle of each range."""
    key, role = end_connector(variant)
    spec = with_opening(CONNECTORS[key], opening if role == "inline" else None)
    if spec.articulated and role == "plug":
        return _articulated_end(variant, key, spec.articulated, cable_color, articulation)
    parts = plug_parts(spec) if role == "plug" else receptacle_parts(spec, "inline")
    # visuals by colour and look (metal, plastic, clear); the colliders below come from `parts`
    looks = plug_looks(spec) if role == "plug" else receptacle_looks(spec, "inline")
    groups: dict = {}
    for part, color, look in looks:
        groups.setdefault((color, look), []).append(part)
    visuals = [(part_mesh(sel), color, look) for (color, look), sel in groups.items()]
    hulls = [h for p in parts for h in p.convex_hulls()]
    mp = mass_properties(part_mesh(parts), spec.density)
    return End(
        variant,
        key,
        role,
        np.eye(3),
        np.zeros(3),
        visuals,
        hulls,
        mp["mass"],
        mp["com"],
        mp["inertia"],
        opening if role == "inline" else None,
    )


def _articulated_end(variant: str, key: str, kind: str, cable_color: str, articulation: dict | None) -> End:
    drawn = dict(articulation or articulated.nominal(kind))
    parts = articulated.plug(kind, cable_color, drawn)
    visuals, hulls, mass, com, inertia = parts["frame"]
    return End(
        variant,
        key,
        "plug",
        np.eye(3),
        np.zeros(3),
        visuals,
        hulls,
        mass,
        com,
        inertia,
        None,
        parts["moving"],
        drawn,
    )


def _core_layout(profile: tuple, n: int) -> tuple[np.ndarray, float]:
    """Positions (n, 2) and diameter of the cores in the cross-section (m)."""
    kind = profile[0]
    if kind == "flat":
        _, count, pitch, _t = profile
        x = (np.arange(count) - (count - 1) / 2) * pitch * MM
        return np.c_[x, np.zeros(count)], 0.8 * pitch * MM
    if kind == "figure8":
        d = profile[1] * MM
        return np.array([[-d / 2, 0.0], [d / 2, 0.0]]), 0.55 * d
    d = profile[1] * MM
    if n == 1:
        return np.zeros((1, 2)), 0.5 * d
    rc = 0.27 * d if n <= 4 else 0.3 * d
    a = np.linspace(0, 2 * math.pi, n, endpoint=False) + math.pi / 2
    dc = min(0.85 * 2 * rc * math.sin(math.pi / n), 0.42 * d)
    return np.c_[rc * np.cos(a), rc * np.sin(a)], dc


def stripe_pieces(mesh: TriMesh, profile: tuple, stripes) -> list[tuple[TriMesh, str]]:
    """Split a piece of tube, in its segment's frame (y across the width), by the wire each face
    belongs to: the nearest core across the width."""
    cores, _ = _core_layout(profile, len(stripes))
    y = mesh.points[mesh.faces].mean(axis=1)[:, 1]
    wire = np.abs(y[:, None] - cores[None, :, 0]).argmin(axis=1)
    out = []
    for color in dict.fromkeys(stripes):
        mask = np.isin(wire, [k for k, c in enumerate(stripes) if c == color])
        if mask.any():
            out.append((submesh(mesh, mask), color))
    return out


def stripped_end(profile: tuple, colors: list) -> End:
    pos, dc = _core_layout(profile, len(colors))
    visuals, regions = [], []
    for (x, y), color in zip(pos, colors, strict=False):
        ins = g2.circle(dc, x, y)
        cu = g2.circle(0.55 * dc, x, y)
        visuals.append((Part(ins, 0.0, STRIP_INSULATION, "body").mesh(), color, "core"))
        visuals.append(
            (Part(cu, STRIP_INSULATION, STRIP_INSULATION + STRIP_COPPER, "body").mesh(), COPPER, "copper")
        )
        regions.append(ins)
    hull_region = g2.union(*regions).convex_hull
    part = Part(hull_region, 0.0, STRIP_INSULATION + STRIP_COPPER, "body")
    mp = mass_properties(merge([v[0] for v in visuals]), 3000.0)
    return End(
        "stripped",
        None,
        "stripped",
        np.eye(3),
        np.zeros(3),
        visuals,
        part.convex_hulls(),
        mp["mass"],
        mp["com"],
        mp["inertia"],
    )


def _end_height(end: End) -> float:
    """Height of the frame origin above the ground when the end lies flat (y up)."""
    meshes = _end_meshes(end)
    lo = min(v.bounds[0][1] for v in meshes) if meshes else 0.0
    return -lo + 0.0005


def build_cable(
    name: str,
    preset_key: str,
    index: int,
    length: float,
    nominal_length: float,
    layout: str,
    color: str,
    youngs_modulus: float,
    linear_density: float,
    selected: dict,
    end_options: dict,
    rng_layout: np.random.Generator,
    max_segments: int = 400,
    coil_length: float | None = None,
    coil_leads: tuple = (0.0, 0.0),
    openings: dict | None = None,
    articulations: dict | None = None,
) -> Cable:
    pr = PRESETS[preset_key]
    stripes = pr.get("stripes", {}).get(color)
    profile = pr["profile"]
    sec = section(profile)
    width = sec["width"]
    E = youngs_modulus
    G = E / (2 * (1 + POISSON))
    coil_info = None

    if "coil" in pr:
        # coiled cord: the rod is the coil's axis
        d = profile[1] * MM
        D = pr["coil"]["diameter"] * MM  # mean coil diameter
        p = pr["coil"]["pitch"] * d
        coiled = coil_length if coil_length is not None else length
        turns = coiled / p
        Iw, Jw = sec["Iy"], sec["J"]
        bend = 2 * E * Iw * p / (math.pi * D * (2 + POISSON))
        twist = E * Iw * p / (math.pi * D)
        axial = 4 * G * Jw / (math.pi * D**3 * turns)
        wire_per_axis = math.hypot(math.pi * D, p) / p
        rho = linear_density * wire_per_axis
        coil_info = {
            "diameter": D,
            "pitch": p,
            "turns": turns,
            "wire": d,
            "coiled_length": coiled,
            "wire_density": linear_density,
            "lead_stiffness": (E * Iw, G * Jw),  # the bare wire: E·I, G·J
            "wire_per_axis": wire_per_axis,
        }
        bending, torsion, axial_k = (bend, bend), twist, axial
        # straight leads at both ends, as on a real handset cord (snapped to whole segments below)
        cable_len = coiled + coil_leads[0] + coil_leads[1]
        tube_width = D + d
    else:
        bending = (E * sec["Iy"], E * sec["Iz"])
        torsion = G * sec["J"]
        axial_k = None
        rho = linear_density
        cable_len = length
        tube_width = width

    L_seg = _segment_length(tube_width, cable_len, max_segments)
    n_seg = max(2, int(round(cable_len / L_seg)))
    L_seg = cable_len / n_seg
    lead_n = (0, 0)
    if coil_info:
        lead_n = tuple(int(round(x / L_seg)) if x > 0 else 0 for x in coil_leads)
        coil_info["leads"] = (lead_n[0] * L_seg, lead_n[1] * L_seg)
        coil_info["wire_length"] = coiled * wire_per_axis + sum(coil_info["leads"])

    # ----- ends (every variant, for the variant sets)
    ends: dict = {"a": {}, "b": {}}
    for end in ("a", "b"):
        for variant in end_options[end]:
            key, role = end_connector(variant)
            if key:
                ends[end][variant] = connector_end(
                    variant, color, (openings or {}).get(end), (articulations or {}).get(end)
                )
            elif role == "stripped":
                ends[end][variant] = stripped_end(profile, pr["conductors"])
            else:
                ends[end][variant] = End("cut", None, "cut", np.eye(3), np.zeros(3))

    # ----- centre line in the ground plane
    step = min(L_seg / 4, max(width / 2, 0.002))
    min_radius = max(6 * tube_width, 0.03)
    if layout == "straight":
        xy = cl.straight(cable_len, step)
    elif layout == "slack":
        xy = cl.slack(cable_len, step, rng_layout, min_radius)
    elif layout == "coil":
        tight, bend, loose = coil_of(preset_key, end_options)
        shape = cl.coil_for(cable_len, bend, tight, loose)
        if shape.loops(cable_len) < 1:
            raise ValueError(f"{preset_key}: {cable_len:g} m is too short to lie coiled")
        xy = cl.coil(cable_len, step, shape)
    else:
        raise ValueError(f"unknown layout {layout!r}; choose from {', '.join(cl.LAYOUTS)}")
    xy = cl.fit_length(xy, cable_len)
    s = cl.arc_length(xy)

    radius = tube_width / 2 if coil_info else sec["height"] / 2
    h_a = max(radius, *(_end_height(e) for e in ends["a"].values() if e.visuals), radius)
    h_b = max(radius, *(_end_height(e) for e in ends["b"].values() if e.visuals), radius)
    z = _height_profile(s, cable_len, radius, h_a, h_b)
    path = np.c_[xy, z]

    # ----- segments: joints at equal arc length along the path
    s_joint = np.linspace(0.0, cable_len, n_seg + 1)
    joints = np.c_[[np.interp(s_joint, s, path[:, k]) for k in range(3)]].T
    tangent = cl.tangents(path)
    normal = np.cross(UP, tangent)
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)

    ring = _ring(profile)
    if coil_info:
        helix, helix_s, helix_n = _helix(path, s, coil_info)
        wire_ring = _ring(("round", coil_info["wire"] / MM), 10)

    segments = []
    for i in range(n_seg):
        p0, p1 = joints[i], joints[i + 1]
        x = (p1 - p0) / np.linalg.norm(p1 - p0)
        y = np.cross(UP, x)
        y /= np.linalg.norm(y)
        zz = np.cross(x, y)
        R = np.c_[x, y, zz]
        c = 0.5 * (p0 + p1)
        if coil_info:
            idx = np.flatnonzero((helix_s >= s_joint[i] - 1e-12) & (helix_s <= s_joint[i + 1] + 1e-12))
            idx = np.arange(max(idx[0] - 1, 0), min(idx[-1] + 2, len(helix_s)))  # overlap: no gap at joints
            pts, nrm = helix[idx], helix_n[idx]
            prof = wire_ring
        else:
            m = (s > s_joint[i] + 1e-12) & (s < s_joint[i + 1] - 1e-12)
            pts = np.vstack([p0, path[m], p1])
            # the curve's own frame at the shared joint points: neighbouring pieces meet exactly
            n0 = _interp_rows(s_joint[i], s, normal)
            n1 = _interp_rows(s_joint[i + 1], s, normal)
            nrm = np.vstack([n0, normal[m], n1])
            prof = ring
        mesh = sweep(prof, pts, nrm) if len(pts) >= 2 else TriMesh.empty()
        # the rigid segment spans the chord between its two joints (a little shorter than the arc
        # on a curve), so that neighbouring segments meet exactly at their joint
        lead = i < lead_n[0] or i >= n_seg - lead_n[1]
        segments.append(
            Segment(
                c,
                R,
                float(np.linalg.norm(p1 - p0)),
                mesh.transformed(R.T, -R.T @ c),
                bool(coil_info) and lead,
            )
        )

    # ----- place the ends: plug Z out of the cable, inline receptacle Z into it
    for end, idx, sign in (("a", 0, -1.0), ("b", -1, 1.0)):
        p = path[idx]
        t_out = sign * tangent[idx]
        t_out = t_out / np.linalg.norm(t_out)
        for e in ends[end].values():
            if e.role == "plug":
                e.rotation = _frame(t_out)
                e.origin = p + t_out * CONNECTORS[e.connector].body_length * MM
            elif e.role == "inline":
                spec = CONNECTORS[e.connector]
                total = max(spec.inline[0], spec.depth + 3.0) * MM
                e.rotation = _frame(-t_out)
                e.origin = p + t_out * total
            else:
                e.rotation = _frame(t_out)
                e.origin = p.copy()

    return Cable(
        name=name,
        preset_key=preset_key,
        index=index,
        length=cable_len,
        nominal_length=nominal_length,
        layout=layout,
        color=color,
        jacket=pr["jacket"],
        profile=profile,
        section=sec,
        youngs_modulus=E,
        shear_modulus=G,
        linear_density=rho,
        bending_stiffness=bending,
        torsional_stiffness=torsion,
        axial_stiffness=axial_k,
        coil=coil_info,
        segments=segments,
        ends=ends,
        selected=selected,
        stripes=tuple(stripes) if stripes else None,
        openings=dict(openings or {}),
        articulations=dict(articulations or {}),
    )


def _interp_rows(x: float, xs: np.ndarray, rows: np.ndarray) -> np.ndarray:
    v = np.array([np.interp(x, xs, rows[:, k]) for k in range(rows.shape[1])])
    return v / np.linalg.norm(v)


def _end_meshes(end: End) -> list:
    """Every visual mesh of an end, its moving parts' included."""
    return [v[0] for v in end.visuals] + [v[0] for m in end.moving for v in m.visuals]


@cache
def _end_size(variant: str, preset_key: str) -> tuple[float, float]:
    """(length, width) of one end variant, straight out of the cable, m."""
    key, role = end_connector(variant)
    if key:
        end = connector_end(variant, "#000000")
    elif role == "stripped":
        end = stripped_end(PRESETS[preset_key]["profile"], PRESETS[preset_key]["conductors"])
    else:
        return 0.0, 0.0
    return _end_extent(end), _end_width(end)


def coil_of(preset_key: str, end_options: dict) -> tuple[cl.Coil, float, float]:
    """The tightest coil of a preset's cable with any of these ends, its bending radius and the radius
    of the loops of a long cable (m)."""
    pr = PRESETS[preset_key]
    width = section(pr["profile"])["width"]
    if "coil" in pr:  # a coiled cord: the tube its turns fill
        width = (pr["coil"]["diameter"] + pr["profile"][1]) * MM
    bend = max(pr["bend"] * MM if "bend" in pr else BEND * width, cl.MIN_BEND)
    sizes = {end: [_end_size(v, preset_key) for v in end_options[end]] for end in ("a", "b")}
    longest = max(length for end in sizes.values() for length, _ in end)
    loose = max(0.07, 12 * width, 1.3 * longest)
    return cl.tightest_coil(width, bend, sizes["a"], sizes["b"]), bend, loose


def _end_width(end: End) -> float:
    meshes = _end_meshes(end)
    if not meshes:
        return 0.0
    return max(v.bounds[1][0] for v in meshes) - min(v.bounds[0][0] for v in meshes)


def _end_extent(end: End) -> float:
    meshes = _end_meshes(end)
    if not meshes:
        return 0.0
    return max(v.bounds[1][2] for v in meshes) - min(v.bounds[0][2] for v in meshes)


def _helix(path: np.ndarray, s: np.ndarray, coil: dict):
    """Wire centre line of a coiled cord around its axis path, with arc length along the axis.
    In the straight leads at the ends the wire runs on the axis; the coil opens out of it over
    about one coil diameter (a smooth step of the radius)."""
    R0 = coil["diameter"] / 2
    p = coil["pitch"]
    per_turn = 24
    n = max(int(s[-1] / p * per_turn), 8)
    sa = np.linspace(0.0, s[-1], n + 1)
    axis = np.c_[[np.interp(sa, s, path[:, k]) for k in range(3)]].T
    t = cl.tangents(axis)
    u = np.cross(UP, t)
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    v = np.cross(t, u)
    phi = 2 * math.pi * sa / p
    radial = np.cos(phi)[:, None] * u + np.sin(phi)[:, None] * v
    la, lb = coil.get("leads", (0.0, 0.0))
    ramp = coil["diameter"] * 1.2
    w = np.ones(len(sa))
    for start, x in ((la, sa), (lb, s[-1] - sa)):
        if start > 0:
            t = np.clip((x - start) / ramp, 0.0, 1.0)
            w = np.minimum(w, t * t * (3 - 2 * t))
    pts = axis + (R0 * w)[:, None] * radial
    # the wire's own frame: turning with the coil, steady along a straight lead (no screw look)
    frame = w[:, None] * radial + (1 - w)[:, None] * v
    frame /= np.linalg.norm(frame, axis=1, keepdims=True)
    return pts, sa, frame


def cable_color_rgb(color: str) -> tuple:
    return _hex_to_rgb(color)
