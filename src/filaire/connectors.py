"""Connector catalogue and geometry: plugs, receptacles on a cable, fixed receptacles.

One description per connector family gives the cross-sections of the part
that enters (the *plug*), layer by layer from its tip. The matching
receptacle is **derived** from it: in each layer, the receptacle's solid is
its outline minus the plug's cross-section grown by the clearance. So the
two always mate, the plug's holes become the receptacle's pins or tongue,
and the plug's key becomes the receptacle's keyway.
A bayonet (BNC) is turned once fully in: its receptacle keeps clear of
everything the plug sweeps on the way, so its studs are what the plug's
slots never cover.

Two words, kept apart on purpose:

- *gender* is the contact gender of the standard: an IEC C13 is female
  (sockets) even though it is the part that enters the C14 inlet;
- *role* is geometric: the plug enters, the receptacle receives. A plug can
  have female contacts (C13, XLR female, M12 female, IDC socket).

Frames (metres):

- plug: origin on the mating plane (the stop face, where the plug's body
  begins); +Z is the insertion direction, out of the tip; the mating layers
  occupy 0 ≤ z ≤ depth, the body −length ≤ z ≤ 0 and the cable leaves at
  z = −length;
- receptacle: origin on its front face, +Z into the receptacle (the same
  direction as the plug's insertion); the cavity occupies 0 ≤ z ≤ depth.

When the plug is fully inserted, both origins and axes coincide (the
`mate_frame` of each part in the OpenUSD output).

Dimensions are in millimetres in this file. Values marked `approximate` are
orders of magnitude for simulation, not the drawings of the standard; the
`sources` list the published figures used where there are some.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from . import geometry2d as g2
from . import leadin
from .mesh3d import TriMesh, convex_prism_points, extrude, mass_properties, merge

MM = 1e-3


@dataclass
class Layer:
    t0: float  # distance from the plug tip where the layer starts (mm)
    t1: float  # ... and ends
    region: object  # shapely geometry in the face plane (mm)


@dataclass(frozen=True)
class Opening:
    """A receptacle's published opening (mm): its width (x) and height (y) across the plug's outline,
    each with its tolerance (below, above the nominal). The plug's outline is the spec's own."""

    width: float
    height: float
    width_tol: tuple = (0.0, 0.0)
    height_tol: tuple = (0.0, 0.0)
    source: str = ""  # key of filaire.sources.SOURCES


@dataclass(frozen=True)
class Mating:
    """A fixed receptacle's published mating forces (N) with a plug of its standard, each as (lowest,
    highest), None where the source gives no limit: insertion, extraction (a latching plug: with its
    latch pressed) and, for a latching plug, the least force its latch holds. The extraction force is
    drawn per receptacle when both its limits are published (draw_extraction)."""

    insertion: tuple = (None, None)
    extraction: tuple = (None, None)
    latched_min: float | None = None
    source: str = ""  # key of filaire.sources.SOURCES


@dataclass
class ConnectorSpec:
    key: str
    label: str
    standard: str
    gender: str  # contact gender of the cable-side part: male | female
    keying: str  # declared: none (any angle) | square (quarter turns) | reversible (0°, 180°) | keyed
    layers: list  # mating cross-sections of the plug, from its tip
    body: list  # plug body behind the mating plane: [(length mm, region), ...] from the plane back
    inline: tuple | None  # receptacle on a cable: (body length mm, outline)
    panel: tuple  # fixed receptacle: (block depth behind the cavity mm, front outline)
    clearance: float = 0.1  # mm, plug to receptacle: everywhere, or inside and at the tip with an opening
    # published receptacle opening: sets the clearance around the plug's outline, per axis
    opening: Opening | None = None
    density: float = 1400.0  # kg/m³, effective (plastic + metal parts)
    plug_name: str = ""  # display names (gender words of the standard)
    inline_name: str = ""
    panel_name: str = ""
    color: str = "#202020"  # body colour of the plug and inline receptacle (sRGB)
    shell: str = ""  # colour of the metal shell / mating part, "" = same as body
    # looks of the receptacles and plugs (visual only: the collision geometry does not change)
    socket_shell: str = ""  # wall around the cavity, SHELL_WALL thick; "" = the receptacle's body colour
    socket_insert: str = "#1d1f22"  # what stands inside the cavity: tongue, pins, contact insert
    insert_metal: bool = False  # ... in metal (pins) rather than plastic (tongue, insert)
    panel_color: str = "#2b2d31"  # the device face around a panel receptacle
    clear: bool = False  # mating part of the plug in clear plastic (modular plugs)
    # [(t0, t1, colour)], mm from the plug tip: insulator rings, insulated pin sleeves
    bands: list = field(default_factory=list)
    pin_layers: tuple = ()  # indices of mating layers that are bare metal pins (power plugs)
    plug_insert: str = ""  # plug face: colour of the insert inside a metal rim (XLR, M12)
    plug_rim: float = 1.0  # mm, width of that metal rim, from the outer boundary
    approximate: list = field(default_factory=list)  # dimensions that are not from a source
    sources: list = field(default_factory=list)
    # bayonet: once fully in, the plug is turned by this angle (degrees, counter-clockwise seen
    # from the receptacle) to lock; its receptacle then keeps clear of everything the plug sweeps
    twist: float = 0.0
    mating: Mating | None = None  # published mating forces of its fixed receptacle
    # a connector whose moving parts are bodies of their own (fc.py): its plug and fixed receptacle
    # come from that module; its layers above still describe the plug's cross-sections (keying)
    articulated: str = ""

    @property
    def depth(self) -> float:
        """Insertion depth (mm): length of the mating layers."""
        return max(layer.t1 for layer in self.layers)

    @property
    def body_length(self) -> float:
        return sum(length for length, _ in self.body)

    @property
    def outer_clearance(self) -> tuple[float, float]:
        """Clearance (mm) around the plug's outline, across its width and its height: from the
        published opening when there is one, else the spec's clearance."""
        if self.opening is None:
            return (self.clearance, self.clearance)
        w, h = _outline_size(self)
        return (round((self.opening.width - w) / 2, 6), round((self.opening.height - h) / 2, 6))

    def outer_clearance_range(self) -> tuple[tuple[float, float], tuple[float, float]]:
        """The same, at both ends of the published tolerance of the opening: ((lo, hi), (lo, hi))."""
        o = self.opening
        if o is None:
            return ((self.clearance,) * 2, (self.clearance,) * 2)
        w, h = _outline_size(self)
        return (
            (round((o.width - o.width_tol[0] - w) / 2, 6), round((o.width + o.width_tol[1] - w) / 2, 6)),
            (round((o.height - o.height_tol[0] - h) / 2, 6), round((o.height + o.height_tol[1] - h) / 2, 6)),
        )


def drawn_mating(spec: ConnectorSpec) -> bool:
    """Whether the receptacle's extraction force is published with both limits, to draw in."""
    m = spec.mating
    return m is not None and None not in m.extraction


def draw_extraction(spec: ConnectorSpec, rng) -> float:
    """A receptacle's extraction force (N), uniform over its published limits."""
    lo, hi = spec.mating.extraction
    return float(rng.uniform(lo, hi))


def toleranced(spec: ConnectorSpec) -> bool:
    """Whether the receptacle's published opening comes with a tolerance to draw in."""
    o = spec.opening
    return o is not None and any(o.width_tol + o.height_tol)


def opening_band(spec: ConnectorSpec) -> tuple[tuple[float, float], tuple[float, float]]:
    """The published opening's extremes (mm): ((width lo, hi), (height lo, hi))."""
    o = spec.opening
    return (
        (o.width - o.width_tol[0], o.width + o.width_tol[1]),
        (o.height - o.height_tol[0], o.height + o.height_tol[1]),
    )


def draw_opening(spec: ConnectorSpec, rng) -> tuple[float, float]:
    """A receptacle's opening (mm), width and height each uniform over its published tolerance."""
    (wlo, whi), (hlo, hhi) = opening_band(spec)
    return float(rng.uniform(wlo, whi)), float(rng.uniform(hlo, hhi))


def with_opening(spec: ConnectorSpec, opening: tuple[float, float] | None) -> ConnectorSpec:
    """The spec of one receptacle: its opening is the one given (mm), drawn for it; None: nominal."""
    if opening is None:
        return spec
    return replace(spec, opening=Opening(opening[0], opening[1], source=spec.opening.source))


def _outline_size(spec: ConnectorSpec) -> tuple[float, float]:
    """Width and height (mm) of the plug's mating outline: all its layers seen from the tip."""
    minx, miny, maxx, maxy = g2.union(*(layer.region for layer in spec.layers)).bounds
    return maxx - minx, maxy - miny


# ----------------------------------------------------------------- helpers


def _pins(diameter, positions):
    return g2.union(*(g2.circle(diameter, x, y) for x, y in positions))


def _holes(region, *holes):
    for h in holes:
        region = region.difference(h)
    return region


_METAL = "#b8bcc2"  # nickel-plated steel
_BLACK = "#1b1c1e"  # black thermoplastic (inlets, jacks, headers)
_WALL = "#ecebe6"  # white wiring-device plastic (wall sockets)
_GOLD = "#c9a13b"  # gold-plated contacts
SHELL_WALL = 0.6  # mm, visible wall of a metal receptacle shell around its cavity
METALS = {_METAL, _GOLD}

# ----------------------------------------------------------------- catalogue

_USB_C_PLUG = g2.stadium(8.25, 2.40).difference(g2.stadium(6.95, 1.00))
_USB_A_PLUG = g2.rect(12.0, 4.5).difference(g2.rect(11.2, 1.85, 0.0, 0.975))
_HDMI_PLUG = g2.chamfered_rect(13.9, 4.45, bottom=1.3).difference(g2.rect(10.9, 1.5, 0.0, 0.25))
# the housing and the envelope of its latch at rest (rj45.py), what an inline coupler keeps clear of
_RJ45_PLUG = g2.union(g2.rect(11.68, 6.60), g2.rect(4.2, 2.3, 0.0, 3.30 + 1.15))
_RJ9_PLUG = g2.union(g2.rect(7.70, 6.60), g2.rect(3.2, 1.6, 0.0, 3.9))
_C13_FACE = g2.chamfered_rect(24.0, 15.5, top=4.5)
_C13_HOLES = [g2.rect(2.4, 4.6, x, y) for x, y in ((-7.0, -2.0), (7.0, -2.0), (0.0, 2.0))]
_C7_FACE = g2.union(g2.circle(9.2, -4.3), g2.circle(9.2, 4.3), g2.rect(8.6, 7.4))
_XLR_INSERT = _holes(
    g2.circle(19.0),
    g2.rect(2.6, 2.4, 0.0, 9.5),
    *(g2.circle(2.2, x, y) for x, y in ((-4.4, 1.6), (4.4, 1.6), (0.0, -4.6))),
)
_M12_INSERT = _holes(
    g2.circle(10.0),
    g2.rect(1.6, 2.0, 0.0, 5.0),
    *(g2.circle(1.4, 2.5 * np.cos(a), 2.5 * np.sin(a)) for a in np.radians([45, 135, 225, 315])),
)
_M12_NUT = g2.circle(15.0).difference(g2.circle(12.6))
_IDC_HOLES = [g2.rect(1.0, 1.0, x, y) for x in (-5.08, -2.54, 0.0, 2.54, 5.08) for y in (-1.27, 1.27)]
_IDC_SOCKET = _holes(g2.union(g2.rect(15.0, 6.2), g2.rect(4.6, 1.2, 0.0, 3.6)), *_IDC_HOLES)
# Micro-B: trapezoid shell (chamfered lower corners), cavity for the receptacle's tongue near the top
_MICRO_B_PLUG = g2.chamfered_rect(6.80, 1.75, bottom=0.75).difference(g2.rect(5.6, 0.62, 0.0, 0.32))

# 0.1 in (2.54 mm) pin headers: 0.64 mm square posts; a socket's entry is the post plus the clearance
_PITCH = 2.54
_POST = 0.64
_ENTRY = _POST + 2 * 0.1


def _entries(xs, size=_ENTRY, y=0.0):
    return [g2.rect(size, size, x, y) for x in xs]


# servo lead: 3-way housing, polarised by a rib along one long side
_SERVO_HOUSING = g2.union(g2.rect(7.6, 2.6, 0.0, -0.3), g2.rect(1.6, 0.6, 0.0, 1.3))
_SERVO_SOCKET = _holes(_SERVO_HOUSING, *_entries([-_PITCH, 0.0, _PITCH], y=-0.3))
# jumper wire: one 2.54 mm square housing
_JUMPER_HOUSING = g2.rect(2.5, 2.5)
# battery plug (60 A class): two Ø3.5 mm bullets 7.2 mm apart, housing with two chamfered corners
_BATT_FRONT = g2.chamfered_rect(13.6, 6.4, top=1.6)
_BATT_SOCKET = _holes(_BATT_FRONT, g2.circle(3.7, -3.6), g2.circle(3.7, 3.6))
_BATT_OUTER = g2.chamfered_rect(15.8, 8.2, top=2.0)
# balance plug, 5-way 2.5 mm pitch: housing with two locking ribs on one side
_BAL_N, _BAL_PITCH = 5, 2.5
_BAL_W = _BAL_PITCH * (_BAL_N - 1) + 2.9
_BAL_HOUSING = g2.union(
    g2.rect(_BAL_W, 4.2, 0.0, -0.25),
    g2.rect(1.2, 0.6, -(_BAL_W / 2 - 1.8), 2.1),
    g2.rect(1.2, 0.6, _BAL_W / 2 - 1.8, 2.1),
)
_BAL_SOCKET = _holes(
    _BAL_HOUSING, *_entries([(k - (_BAL_N - 1) / 2) * _BAL_PITCH for k in range(_BAL_N)], y=-0.25)
)
# D-sub 9 (shell size E): the female insert goes into the male's D shell; 5 + 4 contacts
_DSUB_D = g2.trapezoid(16.30, 7.80, 10.0, r=1.0)
_DSUB_ROWS = [(x, 1.42) for x in (-5.54, -2.77, 0.0, 2.77, 5.54)]
_DSUB_ROWS += [(x, -1.42) for x in (-4.155, -1.385, 1.385, 4.155)]
_DSUB_SOCKET = _holes(_DSUB_D, *(g2.circle(1.2, x, y) for x, y in _DSUB_ROWS))
_DSUB_FLANGE = g2.rrect(30.81, 12.55, 1.0)
_DSUB_HOOD = g2.rrect(31.5, 15.5, 3.0)

# The D-sub family (MIL-DTL-24308 / IEC 60807-3): the same D, 10 degree sides, in every shell size,
# wider for more contacts. Per shell (mm): the female insert's width (its D goes into the male's shell),
# the male shell's width, the flange and the hood around it (the hood an estimate, as the DE-9's).
DSUB_SHELLS = {
    "E": dict(female=16.33, male=16.92, flange=30.81, holes=24.99, hood=31.5),
    "A": dict(female=24.66, male=25.25, flange=39.14, holes=33.32, hood=40.0),
    "B": dict(female=38.38, male=38.96, flange=53.04, holes=47.04, hood=54.0),
}
DSUB_HEIGHT = (7.80, 8.36)  # the female insert's D and the male shell's (all shells)
DSUB_PITCH, DSUB_ROWS = 2.77, 2.84  # standard density: contact pitch, row spacing
HD_PITCH, HD_ROWS = 2.29, 1.98  # high density (DE-15): three rows


def _dsub_rows(counts, pitch, rows, offsets):
    """Contact positions (mm), rows from the top: counts per row, each row centred then shifted by
    its offset (in pitches)."""
    ys = [rows * ((len(counts) - 1) / 2 - i) for i in range(len(counts))]
    return [
        (pitch * (j - (n - 1) / 2 + off), y)
        for n, y, off in zip(counts, ys, offsets, strict=True)
        for j in range(n)
    ]


def _dsub_female_insert(shell, contacts, hole):
    """A female D insert (the cable-side part of DE-9, DA-15, DB-25): the D, with a hole per contact."""
    d = g2.trapezoid(DSUB_SHELLS[shell]["female"], DSUB_HEIGHT[0], 10.0, r=1.0)
    return _holes(d, *(g2.circle(hole, x, y) for x, y in contacts))


def _dsub_male_shell(shell, contacts, pin, wall=0.3):
    """A male D (the cable-side part of a DE-15): the shell, a wall of `wall` around an empty D, and the
    pins standing in it."""
    w = DSUB_SHELLS[shell]["male"]
    outer = g2.trapezoid(w, DSUB_HEIGHT[1], 10.0, r=1.0)
    inner = g2.trapezoid(w - 2 * wall, DSUB_HEIGHT[1] - 2 * wall, 10.0, r=max(1.0 - wall, 0.1))
    return g2.union(outer.difference(inner), *(g2.circle(pin, x, y) for x, y in contacts))


_DA15 = _dsub_rows([8, 7], DSUB_PITCH, DSUB_ROWS, [0.0, 0.0])
_DB25 = _dsub_rows([13, 12], DSUB_PITCH, DSUB_ROWS, [0.0, 0.0])
_DE15 = _dsub_rows([5, 5, 5], HD_PITCH, HD_ROWS, [0.0, -0.5, 0.0])

# M8 (IEC 61076-2-104), A-coded, 3 or 4 contacts: the female cable connector's insert inside an M8 x 1
# coupling nut (SW9), as the M12's. The insert's layout is not public: estimates, marked approximate.
_M8_NUT = g2.circle(9.0).difference(g2.circle(8.2))


def _m8_insert(n):
    angles = [45, 135, 225, 315] if n == 4 else [45, 135, 270]  # 3 pins: 1, 3, 4 of the 4-pin layout
    return _holes(
        g2.circle(5.8),
        g2.rect(1.0, 1.2, 0.0, 2.9),
        *(g2.circle(1.1, 1.75 * np.cos(np.radians(a)), 1.75 * np.sin(np.radians(a))) for a in angles),
    )


_DSUB_SOURCES = [
    "female D 16.33 / 24.66 / 38.38, male shell 16.92 / 25.25 / 38.96, holes 24.99 / 33.32 / 47.04, flange "
    "30.81 / 39.14 / 53.04 (shells E, A, B): https://dtsheet.com/doc/1419327/d-subminiature",
    "2.77 mm pitch, 2.84 mm row spacing: https://dtsheet.com/doc/1419302/d-subminiature",
]


def _dsub_female(key, label, shell, contacts):
    s = DSUB_SHELLS[shell]
    flange = g2.rrect(s["flange"], 12.55, 1.0)
    hood = g2.rrect(s["hood"], 15.5, 3.0)
    return ConnectorSpec(
        key=key,
        label=f"D-sub {label}",
        standard=f"IEC 60807-3 / MIL-DTL-24308, shell size {shell}",
        gender="female",
        keying="keyed",
        layers=[Layer(0.0, 6.0, _dsub_female_insert(shell, contacts, 1.2))],
        body=[(1.0, flange), (32.0, hood)],
        inline=(35.0, hood),
        panel=(4.0, flange),
        clearance=0.1,
        density=2200.0,
        plug_name=f"{label} female (cable)",
        inline_name=f"{label} male (cable)",
        panel_name=f"{label} male (panel)",
        shell=_METAL,
        plug_insert=_BLACK,
        plug_rim=0.4,
        socket_shell=_METAL,
        socket_insert=_GOLD,
        insert_metal=True,
        color="#4a4d52",
        approximate=[
            f"hood {s['hood']:g} × 15.5 × 32",
            "contact holes Ø1.2",
            "engagement 6",
            "clearance 0.1",
        ],
        sources=_DSUB_SOURCES,
    )


# BNC: the plug's coupling sleeve has two bayonet slots, an axial entry from its face then a
# quarter turn round; the jack's barrel carries two studs. Plug turned by +90° (seen from the
# jack) to lock. Diameters (mm): barrel 9.9, sleeve 10.1 inside, 14.5 outside, pin 1.35.
_BNC_SLOT = 2.4  # slot width, for studs of Ø2.1
_BNC_ENTRY = 90.0  # angle of the slots' entries (and of the studs)


def _annulus(d_out, d_in):
    return g2.circle(d_out).difference(g2.circle(d_in))


_BNC_SLEEVE = _annulus(14.5, 10.1)
_BNC_CROSS = g2.rotate(g2.rect(16.0, _BNC_SLOT), _BNC_ENTRY)  # both slots, across the axis
_BNC_ARC = g2.union(  # each slot's turn: from its entry, 90° clockwise in the plug's frame
    *(g2.rotate(g2.rect(16.0, _BNC_SLOT), _BNC_ENTRY - a) for a in np.linspace(0.0, 90.0, 46))
)
# the DisplayPort shell: 16.10 × 4.76 with one bottom corner cut (dp.py)
_DP_SHELL = g2.Polygon(
    [(-8.05 + 1.5, -2.38), (8.05, -2.38), (8.05, 2.38), (-8.05, 2.38), (-8.05, -2.38 + 1.5)]
)
# the SATA cable connector's face: the housing minus its cavity around the tongue and its L-shaped key
_SATA_FACE = g2.rect(10.0, 4.2).difference(
    g2.union(g2.rect(8.0, 1.2, 0.0, -0.5), g2.rect(0.9, 2.6, 4.25, 0.2))
)
_BNC_INNER = g2.circle(8.0)  # outer contact fingers and insulator, inside the jack's barrel
_BNC_FRONT = g2.union(_BNC_SLEEVE.difference(_BNC_CROSS), _annulus(8.0, 7.0), g2.circle(1.35))


def _barrel(key: str, od: float, bore: float, length: float, sizes_source: str, length_source: str):
    """A coaxial DC plug: a sleeve of outer diameter od around a bore of diameter bore.

    The derived jack gets its centre pin from the bore (bore minus twice the clearance), so a
    plug with a smaller bore cannot go onto a thicker pin, while a larger bore fits loosely, as
    on real 5.5 × 2.1 and 5.5 × 2.5 mm connectors.
    """
    return ConnectorSpec(
        key=key,
        label=f"DC barrel {od:g} × {bore:g} mm",
        standard="IEC 60130-10" if od == 5.5 else "EIAJ RC-5320A",
        gender="male",
        keying="none",
        layers=[Layer(0.0, length, g2.circle(od).difference(g2.circle(bore)))],
        body=[(6.0, g2.circle(od + 2.5)), (16.0, g2.circle(od + 4.5))],
        inline=(26.0, g2.circle(od + 5.5)),
        panel=(4.0, g2.rrect(od + 7.5, od + 7.5, 1.5)),
        clearance=0.05,
        plug_name=f"DC plug {od:g} × {bore:g}",
        inline_name=f"DC jack {od:g} × {bore:g} (extension)",
        panel_name=f"DC jack {od:g} × {bore:g}",
        shell=_METAL,
        socket_shell=_BLACK,
        socket_insert=_METAL,
        insert_metal=True,
        approximate=([] if length_source else [f"plug length {length:g}"]) + ["overmold and jack body"],
        sources=[f"{od:g} × {bore:g} mm: {sizes_source}"] + ([length_source] if length_source else []),
    )


_BARREL_SOURCE = "https://en.wikipedia.org/wiki/Coaxial_power_connector"

CONNECTORS: dict[str, ConnectorSpec] = {
    "usb_c": ConnectorSpec(
        key="usb_c",
        mating=Mating(insertion=(5.0, 20.0), extraction=(8.0, 20.0), source="usb_c_mating"),
        label="USB Type-C",
        standard="USB Type-C Cable and Connector Specification",
        gender="male",
        keying="reversible",
        layers=[Layer(0.0, 6.65, _USB_C_PLUG)],
        body=[(18.0, g2.rrect(12.0, 6.5, 2.5))],
        inline=(24.0, g2.rrect(13.0, 7.5, 2.5)),
        panel=(3.0, g2.rrect(22.0, 12.0, 1.5)),
        clearance=0.05,
        opening=Opening(8.34, 2.56, (0.02, 0.06), (0.04, 0.04), "usb_c_receptacle"),
        plug_name="USB-C plug",
        inline_name="USB-C receptacle (extension)",
        panel_name="USB-C port",
        shell=_METAL,
        socket_shell=_METAL,
        approximate=["plug inner cavity 6.95 × 1.00 (receptacle tongue)", "overmold 12 × 6.5 × 18"],
        sources=[
            "receptacle opening 8.34 × 2.56, plug insertion length ≈ 6.65: "
            "https://www.accesscomms.com.au/usb-connector-dimensions/",
            "receptacle opening 8.34 +0.06/−0.02 × 2.56 ± 0.04: GCT USB4900 drawing, "
            "https://www.mouser.lt/datasheet/3/1507/1/usb4900.pdf",
        ],
    ),
    "usb_a": ConnectorSpec(
        key="usb_a",
        mating=Mating(insertion=(None, 35.0), extraction=(10.0, 35.0), source="usb_a_mating"),
        label="USB Type-A",
        standard="USB 2.0 Specification (Standard-A)",
        gender="male",
        keying="keyed",
        layers=[Layer(0.0, 12.0, _USB_A_PLUG)],
        body=[(20.0, g2.rrect(16.0, 8.0, 2.0))],
        inline=None,
        panel=(3.0, g2.rrect(24.0, 14.0, 1.5)),
        clearance=0.08,
        opening=Opening(12.50, 5.12, (0.10, 0.10), (0.10, 0.10), "usb_a_interface"),
        plug_name="USB-A plug",
        panel_name="USB-A port",
        shell=_METAL,
        socket_shell=_METAL,
        approximate=["inner cavity (receptacle tongue) 11.2 × 1.85, upper half"],
        sources=[
            "plug body length ≈ 12: https://www.accesscomms.com.au/usb-connector-dimensions/",
            "plug shell 12.00 × 4.50, receptacle opening 12.50 × 5.12: Adam Tech USB-A drawings, "
            "https://dtsheet.com/doc/1419227/usb-connector",
            "receptacle opening 12.50 ± 0.10 × 5.12 ± 0.10: TE Connectivity 108-1586, "
            "https://en.eeworld.com.cn/datasheet/view/3886042.html",
        ],
    ),
    "hdmi_a": ConnectorSpec(
        key="hdmi_a",
        mating=Mating(insertion=(None, 44.1), extraction=(9.8, 38.2), source="hdmi_mating"),
        label="HDMI Type A",
        standard="HDMI Specification (Type A)",
        gender="male",
        keying="keyed",
        layers=[Layer(0.0, 9.5, _HDMI_PLUG)],
        body=[(22.0, g2.rrect(21.0, 11.0, 2.5))],
        inline=(30.0, g2.rrect(22.0, 12.0, 2.5)),
        panel=(3.0, g2.rrect(28.0, 14.0, 1.5)),
        clearance=0.05,
        opening=Opening(14.0, 4.55, source="hdmi_interface"),
        plug_name="HDMI plug",
        inline_name="HDMI receptacle (extension)",
        panel_name="HDMI port",
        shell=_METAL,
        socket_shell=_METAL,
        approximate=["bottom chamfers 1.3", "insertion depth 9.5", "inner cavity 10.9 × 1.5"],
        sources=["plug 13.9 × 4.45, receptacle 14 × 4.55: https://en.wikipedia.org/wiki/HDMI"],
    ),
    "rj45": ConnectorSpec(
        key="rj45",
        mating=Mating(insertion=(None, 22.0), extraction=(None, 9.8), latched_min=89.0, source="rj45_mating"),
        label="RJ45 (8P8C)",
        standard="IEC 60603-7 (8-way modular)",
        gender="male",
        keying="keyed",
        articulated="rj45",  # the latch on its own joint (rj45.py)
        layers=[Layer(0.0, 14.0, _RJ45_PLUG)],
        body=[(16.0, g2.rrect(13.0, 10.0, 2.0))],
        inline=(34.0, g2.rrect(17.0, 15.0, 1.5)),
        panel=(4.0, g2.rrect(17.0, 15.0, 1.0)),
        clearance=0.1,
        plug_name="RJ45 plug",
        inline_name="RJ45 coupler (inline)",
        panel_name="RJ45 jack",
        color="#d8dde3",
        socket_shell=_METAL,
        clear=True,
        approximate=[
            "latch 4.2 wide, 15 long, its spring and shoulder (rj45.py)",
            "insertion depth 14",
            "boot 13 × 10 × 16",
            "jack: bore, latch recess, back wall (rj45.py)",
        ],
        sources=[
            "plug 11.68 wide, 8.00 high with latch, 22.48 long; insertion height 6.60: "
            "https://en.wikipedia.org/wiki/Modular_connector",
        ],
    ),
    "rj9": ConnectorSpec(
        key="rj9",
        label="RJ9 (4P4C handset)",
        standard="4-way modular (handset)",
        gender="male",
        keying="keyed",
        layers=[Layer(0.0, 10.0, _RJ9_PLUG)],
        body=[(6.0, g2.rrect(8.5, 8.0, 1.5))],
        inline=None,
        panel=(4.0, g2.rrect(13.0, 13.0, 1.0)),
        clearance=0.1,
        plug_name="RJ9 plug",
        panel_name="RJ9 handset jack",
        clear=True,
        panel_color="#e6e6e2",
        color="#d8dde3",
        approximate=["height 6.60 (modular insertion height)", "latch", "insertion depth 10"],
        sources=["plug width 7.7: https://en.wikipedia.org/wiki/Modular_connector"],
    ),
    "jack35": ConnectorSpec(
        key="jack35",
        label="3.5 mm jack (TRS)",
        standard="IEC 60603-11 (3.5 mm)",
        gender="male",
        keying="none",
        layers=[Layer(0.0, 15.0, g2.circle(3.5))],
        body=[(18.0, g2.circle(6.0))],
        inline=(22.0, g2.circle(7.5)),
        panel=(3.0, g2.rrect(12.0, 12.0, 1.5)),
        clearance=0.05,
        opening=Opening(3.60, 3.60, source="jack35_socket"),
        plug_name="3.5 mm plug",
        inline_name="3.5 mm socket (extension)",
        panel_name="3.5 mm socket",
        socket_shell=_BLACK,
        bands=[(4.0, 5.5, _BLACK), (7.7, 9.2, _BLACK)],
        shell=_METAL,
        approximate=["overmold Ø6 × 18", "insulator rings at 4.0–5.5 and 7.7–9.2 from the tip"],
        sources=[
            "Ø3.5, length 15: https://en.wikipedia.org/wiki/Phone_connector_(audio)",
            "socket bore Ø3.60: Same Sky SJ3-35083D, "
            "https://www.digikey.com/en/products/detail/same-sky-formerly-cui-devices/SJ3-35083D-TR/24627981",
        ],
    ),
    "c13": ConnectorSpec(
        key="c13",
        mating=Mating(extraction=(None, 50.0), source="iec60320_withdrawal"),
        label="IEC 60320 C13 / C14",
        standard="IEC 60320-1",
        gender="female",
        keying="keyed",
        layers=[Layer(0.0, 13.0, _holes(_C13_FACE, *_C13_HOLES))],
        body=[(35.0, g2.rrect(27.0, 19.0, 3.0))],
        inline=(30.0, g2.rrect(30.0, 22.0, 3.0)),
        panel=(4.0, g2.rrect(31.0, 23.0, 2.0)),
        clearance=0.2,
        density=1300.0,
        plug_name="C13 connector",
        inline_name="C14 plug (extension)",
        panel_name="C14 inlet",
        panel_color=_BLACK,
        socket_insert=_METAL,
        insert_metal=True,
        approximate=["face 24.0 × 15.5 with 4.5 chamfers", "blade holes 2.4 × 4.6", "depth 13"],
        sources=["pin centres 14 mm across, 4 mm vertical offset: https://en.wikipedia.org/wiki/IEC_60320"],
    ),
    "c7": ConnectorSpec(
        key="c7",
        label="IEC 60320 C7 / C8 (figure-8)",
        standard="IEC 60320-1",
        gender="female",
        keying="reversible",
        layers=[Layer(0.0, 10.0, _holes(_C7_FACE, g2.circle(2.6, -4.3), g2.circle(2.6, 4.3)))],
        body=[(26.0, g2.rrect(20.0, 11.5, 4.0))],
        inline=None,
        panel=(3.0, g2.rrect(26.0, 16.0, 2.0)),
        clearance=0.2,
        density=1300.0,
        plug_name="C7 connector",
        panel_name="C8 inlet",
        panel_color=_BLACK,
        socket_insert=_METAL,
        insert_metal=True,
        approximate=["lobes Ø9.2", "pin holes Ø2.6"],
        sources=["pin centres 8.6 mm, C8 inlet 10 mm deep: https://en.wikipedia.org/wiki/IEC_60320"],
    ),
    "cee77": ConnectorSpec(
        key="cee77",
        label="CEE 7/7 mains plug (type E/F)",
        standard="CEE 7",
        gender="male",
        keying="reversible",
        layers=[
            Layer(0.0, 19.0, _pins(4.8, [(-9.5, 0.0), (9.5, 0.0)])),
            Layer(19.0, 34.0, g2.circle(36.0)),
        ],
        body=[(30.0, g2.rrect(40.0, 38.0, 12.0))],
        inline=None,
        panel=(6.0, g2.rrect(56.0, 56.0, 6.0)),
        clearance=0.3,
        density=1200.0,
        plug_name="CEE 7/7 plug",
        panel_name="Wall socket (simplified, no earth)",
        pin_layers=(0,),
        panel_color=_WALL,
        socket_insert=_METAL,
        insert_metal=True,
        approximate=["plug face Ø36", "socket without earth pin or clips", "grip 40 × 38 × 30"],
        sources=[
            "pins 4.8 × 19 mm, 19 mm apart; CEE 7/5 recess 15 mm deep: https://en.wikipedia.org/wiki/CEE_7",
        ],
    ),
    "cee716": ConnectorSpec(
        key="cee716",
        label="CEE 7/16 Europlug",
        standard="CEE 7",
        gender="male",
        keying="reversible",
        layers=[
            Layer(0.0, 19.0, _pins(4.0, [(-9.5, 0.0), (9.5, 0.0)])),
            Layer(19.0, 25.0, g2.stadium(35.0, 13.5)),
        ],
        body=[(24.0, g2.rrect(35.0, 15.0, 6.0))],
        inline=None,
        panel=(6.0, g2.rrect(50.0, 50.0, 6.0)),
        clearance=0.3,
        density=1200.0,
        plug_name="Europlug",
        panel_name="Europlug socket (simplified)",
        pin_layers=(0,),
        bands=[(9.0, 19.0, _BLACK)],
        panel_color=_WALL,
        approximate=["pins Ø4.0, parallel", "body 35 × 13.5", "recess 6"],
        sources=["pin length and spacing as CEE 7/6: https://en.wikipedia.org/wiki/CEE_7"],
    ),
    "xlr3": ConnectorSpec(
        key="xlr3",
        label="XLR 3-pin",
        standard="IEC 61076-2-103",
        gender="female",
        keying="keyed",
        layers=[Layer(0.0, 11.0, _XLR_INSERT)],
        body=[(42.0, g2.circle(20.5))],
        inline=(46.0, g2.circle(23.0)),
        panel=(6.0, g2.rrect(26.0, 31.0, 2.0)),
        clearance=0.2,
        density=2500.0,
        plug_name="XLR3 female (cable)",
        inline_name="XLR3 male (cable)",
        panel_name="XLR3 male (panel)",
        socket_insert=_METAL,
        insert_metal=True,
        plug_insert=_BLACK,
        plug_rim=1.0,
        socket_shell=_METAL,
        color="#2a2d31",
        shell=_METAL,
        approximate=["insert Ø19 with 2.6 key groove", "pin positions", "depth 11", "male shell Ø23"],
        sources=["no published dimensions found; IEC 61076-2-103 not consulted"],
    ),
    "m12a": ConnectorSpec(
        key="m12a",
        label="M12 A-coded 4-pin",
        standard="IEC 61076-2-101",
        gender="female",
        keying="keyed",
        layers=[Layer(0.0, 8.0, g2.union(_M12_INSERT, _M12_NUT))],
        body=[(12.0, g2.circle(15.0)), (30.0, g2.circle(13.0))],
        inline=None,
        panel=(4.0, g2.rrect(18.0, 18.0, 2.0)),
        clearance=0.15,
        density=2500.0,
        plug_name="M12 female (cable)",
        panel_name="M12 male (panel)",
        socket_insert=_METAL,
        insert_metal=True,
        plug_insert=_BLACK,
        plug_rim=1.2,
        socket_shell=_METAL,
        color="#3a3f45",
        shell=_METAL,
        approximate=["insert Ø10", "key 1.6", "pins on Ø5", "nut Ø15 / bore Ø12.6"],
        sources=["thread M12 × 1 (IEC 61076-2-101, not consulted)"],
    ),
    "usb_micro": ConnectorSpec(
        key="usb_micro",
        label="USB Micro-B",
        standard="USB 2.0 Specification (Micro-B)",
        gender="male",
        keying="keyed",
        layers=[Layer(0.0, 5.6, _MICRO_B_PLUG)],
        body=[(16.0, g2.rrect(10.5, 6.5, 2.0))],
        inline=None,
        panel=(3.0, g2.rrect(16.0, 10.0, 1.5)),
        clearance=0.05,
        plug_name="Micro-B plug",
        panel_name="Micro-B port",
        socket_shell=_METAL,
        shell=_METAL,
        approximate=[
            "plug 6.80 × 1.75 with 0.75 chamfers",
            "tongue cavity 5.6 × 0.62",
            "insertion depth 5.6",
        ],
        sources=["receptacle opening 6.85 × 1.8: https://www.accesscomms.com.au/usb-connector-dimensions/"],
    ),
    "dc5521": _barrel("dc5521", 5.5, 2.1, 9.5, f"IEC 60130-10 Type A, {_BARREL_SOURCE}", ""),
    "dc5525": _barrel("dc5525", 5.5, 2.5, 9.5, f"IEC 60130-10 Type A, {_BARREL_SOURCE}", ""),
    "dc4017": _barrel(
        "dc4017",
        4.0,
        1.7,
        9.5,
        f"EIAJ-02, {_BARREL_SOURCE}",
        f"barrel length 9.5 (EIAJ-02): {_BARREL_SOURCE}",
    ),
    "idc10": ConnectorSpec(
        key="idc10",
        label="IDC 2 × 5, 2.54 mm",
        standard="IDC ribbon socket, 0.1 in pitch",
        gender="female",
        keying="keyed",
        layers=[Layer(0.0, 6.0, _IDC_SOCKET)],
        body=[(7.0, g2.rect(15.0, 9.0))],
        inline=None,
        panel=(3.0, g2.rect(20.3, 8.85)),
        clearance=0.1,
        density=1300.0,
        plug_name="IDC socket 2×5",
        panel_name="Box header 2×5",
        socket_shell=_BLACK,
        socket_insert=_GOLD,
        insert_metal=True,
        color="#2b2b2b",
        approximate=["socket 15.0 × 6.2 with key 4.6", "box header 20.3 × 8.85", "depth 6"],
        sources=["2.54 mm pin pitch (0.1 in)"],
    ),
    # ------------------------------------------------------------ robotics
    "servo3": ConnectorSpec(
        key="servo3",
        label="Servo connector, 3-pin 2.54 mm",
        standard="3-way crimp housing, 0.1 in pitch (hobby servo)",
        gender="female",
        keying="keyed",
        layers=[Layer(0.0, 6.0, _SERVO_SOCKET)],
        body=[(8.5, _SERVO_HOUSING)],
        inline=(14.5, g2.rect(8.8, 4.2)),
        panel=(3.0, g2.rect(10.0, 5.0)),
        clearance=0.1,
        density=1300.0,
        plug_name="Servo plug (3 sockets)",
        inline_name="Servo extension (3 pins)",
        panel_name="Servo port (3 pins in a slot)",
        socket_insert=_GOLD,
        insert_metal=True,
        panel_color=_BLACK,
        color=_BLACK,
        approximate=["housing 7.6 × 2.6 with a 1.6 × 0.6 rib, 14.5 long", "receiver slot 10 × 5", "depth 6"],
        sources=[
            "2.54 mm (0.1 in) pitch, 1 × 3: https://www.pololu.com/product/1902/specs",
            "0.64 mm square posts: https://mantech.co.za/datasheets/products/XH-JST.pdf",
        ],
    ),
    "pin_m": ConnectorSpec(
        key="pin_m",
        label="Jumper pin, 2.54 mm (male)",
        standard="0.1 in pitch jumper wire",
        gender="male",
        keying="square",
        layers=[Layer(0.0, 6.0, g2.rect(_POST, _POST))],
        body=[(14.0, _JUMPER_HOUSING)],
        inline=(14.0, g2.rect(2.5, 2.5)),
        panel=(3.0, g2.rect(7.62, 7.62)),
        clearance=0.1,
        density=2500.0,
        plug_name="Jumper pin (male)",
        inline_name="Jumper socket (female)",
        panel_name="Breadboard contact",
        pin_layers=(0,),
        socket_insert=_GOLD,
        insert_metal=True,
        panel_color="#efefea",
        color=_BLACK,
        approximate=["housing 2.5 × 2.5 × 14", "pin 6 long", "breadboard block 7.62 square"],
        sources=["2.54 mm pitch, 0.64 mm square posts: https://mantech.co.za/datasheets/products/XH-JST.pdf"],
    ),
    "pin_f": ConnectorSpec(
        key="pin_f",
        label="Jumper socket, 2.54 mm (female)",
        standard="0.1 in pitch jumper wire",
        gender="female",
        keying="square",
        layers=[Layer(0.0, 6.0, _holes(_JUMPER_HOUSING, g2.rect(_ENTRY, _ENTRY)))],
        body=[(8.0, _JUMPER_HOUSING)],
        inline=None,
        # the header's plastic base: the socket covers it, only the post stands in the cavity
        panel=(2.5, g2.rect(2.54, 2.54)),
        clearance=0.1,
        density=1300.0,
        plug_name="Jumper socket (female)",
        panel_name="Header pin",
        socket_insert=_GOLD,
        insert_metal=True,
        panel_color=_BLACK,
        color=_BLACK,
        approximate=["housing 2.5 × 2.5 × 14", "post 6 above a 2.5 base"],
        sources=["2.54 mm pitch, 0.64 mm square posts: https://mantech.co.za/datasheets/products/XH-JST.pdf"],
    ),
    "batt35": ConnectorSpec(
        key="batt35",
        label="High-current DC plug, 3.5 mm bullets (60 A class)",
        standard="2-pole battery connector, 3.5 mm bullets, 7.2 mm pitch",
        gender="female",
        keying="keyed",
        layers=[Layer(0.0, 8.0, _BATT_SOCKET)],
        body=[(8.0, _BATT_OUTER)],
        inline=(17.0, _BATT_OUTER),
        panel=(4.0, g2.rrect(20.0, 12.0, 1.5)),
        clearance=0.1,
        density=2200.0,
        plug_name="Battery plug (female)",
        inline_name="Battery plug (male, lead)",
        panel_name="Battery plug (male, board)",
        socket_insert=_GOLD,
        insert_metal=True,
        panel_color=_BLACK,
        color="#e3b21f",
        approximate=[
            "front 13.6 × 6.4 with 1.6 chamfers, body 15.8 × 8.2 with 2.0 chamfers",
            "insertion depth 8",
        ],
        sources=["7.2 mm pitch: https://altronics.cl/uploads/XT-60.pdf", "3.5 mm bullets"],
    ),
    "bal5": ConnectorSpec(
        key="bal5",
        label="Balance connector, 5-pin 2.5 mm (4S)",
        standard="5-way wire-to-board housing, 2.5 mm pitch",
        gender="female",
        keying="keyed",
        layers=[Layer(0.0, 6.0, _BAL_SOCKET)],
        body=[(2.0, g2.rect(_BAL_W, 4.7, 0.0, 0.0))],
        inline=None,
        panel=(3.0, g2.rect(_BAL_PITCH * (_BAL_N - 1) + 4.9, 6.0)),
        clearance=0.1,
        density=1300.0,
        plug_name="Balance plug 5-pin",
        panel_name="Balance header 5-pin",
        socket_insert=_METAL,
        insert_metal=True,
        panel_color="#efe9d8",
        color="#efe9d8",
        approximate=[f"housing {_BAL_W:g} × 4.2 with two 1.2 ribs", "header depth 6", "insertion depth 6"],
        sources=[
            "header width 2.5 (n − 1) + 4.9, 0.64 mm posts: https://mantech.co.za/datasheets/products/XH-JST.pdf",
        ],
    ),
    "dsub9": ConnectorSpec(
        key="dsub9",
        label="D-sub 9 (DE-9)",
        standard="IEC 60807-3 / MIL-DTL-24308, shell size E",
        gender="female",
        keying="keyed",
        layers=[Layer(0.0, 6.0, _DSUB_SOCKET)],
        body=[(1.0, _DSUB_FLANGE), (32.0, _DSUB_HOOD)],
        inline=(35.0, _DSUB_HOOD),
        panel=(4.0, _DSUB_FLANGE),
        clearance=0.1,
        density=2200.0,
        plug_name="DE-9 female (cable)",
        inline_name="DE-9 male (cable)",
        panel_name="DE-9 male (panel)",
        shell=_METAL,
        plug_insert=_BLACK,
        plug_rim=0.4,
        socket_shell=_METAL,
        socket_insert=_GOLD,
        insert_metal=True,
        color="#4a4d52",
        approximate=[
            "female D 16.30 × 7.80 (male shell 16.92 × 8.36 less its wall)",
            "row spacing 2.84",
            "hood 31.5 × 15.5 × 32",
            "engagement 6",
        ],
        sources=[
            "male shell 16.92 × 8.36, flange 30.81 × 12.55: https://www.farnell.com/datasheets/2722993.pdf",
            "2.77 mm pitch: https://uk.rs-online.com/p/d-sub-connectors/2411334",
        ],
    ),
    # ------------------------------------------------------------ lab bench
    "dsub15": _dsub_female("dsub15", "DA-15", "A", _DA15),
    "dsub25": _dsub_female("dsub25", "DB-25", "B", _DB25),
    "de15": ConnectorSpec(
        key="de15",
        label="D-sub DE-15 (VGA, high density)",
        standard="IEC 60807-3 / MIL-DTL-24308, shell size E, three rows",
        gender="male",
        keying="keyed",
        layers=[Layer(0.0, 6.0, _dsub_male_shell("E", _DE15, 0.8))],
        body=[(1.0, g2.rrect(30.81, 12.55, 1.0)), (30.0, g2.rrect(31.5, 15.5, 3.0))],
        inline=(33.0, g2.rrect(31.5, 15.5, 3.0)),
        panel=(4.0, g2.rrect(30.81, 12.55, 1.0)),
        clearance=0.1,
        density=2200.0,
        plug_name="DE-15 male (cable)",
        inline_name="DE-15 female (cable)",
        panel_name="DE-15 female (panel)",
        shell=_METAL,
        plug_insert=_BLACK,
        plug_rim=0.4,
        socket_shell=_METAL,
        socket_insert=_BLACK,
        color="#1f2a44",
        approximate=["shell wall 0.3", "pins Ø0.8", "hood 31.5 × 15.5 × 30", "engagement 6", "clearance 0.1"],
        sources=[
            *_DSUB_SOURCES[:1],
            "high density: 15 contacts in shell E, 2.29 mm pitch, 1.98 mm row spacing: "
            "https://docs.rs-online.com/6a2b/A700000015406202.pdf",
        ],
    ),
    "m8a3": ConnectorSpec(
        key="m8a3",
        label="M8 A-coded 3-pin",
        standard="IEC 61076-2-104",
        gender="female",
        keying="keyed",
        layers=[Layer(0.0, 6.0, g2.union(_m8_insert(3), _M8_NUT))],
        body=[(10.0, g2.circle(10.0)), (20.0, g2.circle(8.5))],
        inline=None,
        panel=(4.0, g2.rrect(12.0, 12.0, 1.5)),
        clearance=0.1,
        density=2500.0,
        plug_name="M8 female (cable)",
        panel_name="M8 male (panel)",
        socket_insert=_METAL,
        insert_metal=True,
        plug_insert=_BLACK,
        plug_rim=0.4,
        socket_shell=_METAL,
        color="#3a3f45",
        shell=_METAL,
        approximate=["insert Ø5.8", "key 1.0", "pins on Ø3.5", "nut as a ring Ø9 / bore Ø8.2", "body Ø10"],
        sources=[
            "thread M8 × 1, nut SW9, IEC 61076-2-104: https://docs.rs-online.com/d63c/A700000016092333.pdf",
        ],
    ),
    "m8a4": ConnectorSpec(
        key="m8a4",
        label="M8 A-coded 4-pin",
        standard="IEC 61076-2-104",
        gender="female",
        keying="keyed",
        layers=[Layer(0.0, 6.0, g2.union(_m8_insert(4), _M8_NUT))],
        body=[(10.0, g2.circle(10.0)), (20.0, g2.circle(8.5))],
        inline=None,
        panel=(4.0, g2.rrect(12.0, 12.0, 1.5)),
        clearance=0.1,
        density=2500.0,
        plug_name="M8 female (cable)",
        panel_name="M8 male (panel)",
        socket_insert=_METAL,
        insert_metal=True,
        plug_insert=_BLACK,
        plug_rim=0.4,
        socket_shell=_METAL,
        color="#3a3f45",
        shell=_METAL,
        approximate=["insert Ø5.8", "key 1.0", "pins on Ø3.5", "nut as a ring Ø9 / bore Ø8.2", "body Ø10"],
        sources=[
            "thread M8 × 1, nut SW9, IEC 61076-2-104: https://docs.rs-online.com/d63c/A700000016092333.pdf",
        ],
    ),
    "bnc": ConnectorSpec(
        key="bnc",
        label="BNC (bayonet, 50 Ω)",
        standard="IEC 61169-8",
        gender="male",
        keying="reversible",
        twist=90.0,
        articulated="bnc",  # the sleeve turns on its own joint (bnc.py); the jacks are derived as before
        layers=[
            Layer(0.0, 4.95, _BNC_FRONT),  # slot entries; pin and outer contact
            Layer(4.95, 7.05, g2.union(_BNC_SLEEVE.difference(_BNC_ARC), _BNC_INNER)),  # the turn
            Layer(7.05, 9.2, g2.union(_BNC_SLEEVE, _BNC_INNER)),
            Layer(9.2, 9.8, g2.union(_annulus(15.2, 10.1), _BNC_INNER)),  # grip ridges
            Layer(9.8, 10.4, g2.union(_BNC_SLEEVE, _BNC_INNER)),
            Layer(10.4, 11.0, g2.union(_annulus(15.2, 10.1), _BNC_INNER)),
            Layer(11.0, 11.5, g2.union(_BNC_SLEEVE, _BNC_INNER)),
        ],
        body=[(8.0, g2.circle(8.6)), (14.0, g2.circle(7.2))],  # crimp ferrule, boot
        inline=(22.0, g2.circle(12.6)),
        panel=(3.0, g2.circle(12.6)),
        clearance=0.1,
        density=4500.0,
        plug_name="BNC plug (male)",
        inline_name="BNC jack (female, cable)",
        panel_name="BNC jack (female, panel)",
        shell=_METAL,
        socket_shell=_METAL,
        socket_insert=_METAL,
        insert_metal=True,
        panel_color=_METAL,
        color=_BLACK,
        approximate=[
            "studs Ø2.1, 5.5 from the jack's front, out to Ø12.6",
            "slot 2.4 wide, entry 4.95 deep",
            "barrel 9.9 × 11.5",
            "crimp ferrule Ø8.6 × 8, boot Ø7.2 × 14",
        ],
        sources=[
            "interface (barrel 9.78–9.91, sleeve ≥ 10.52 inside, pin 1.32–1.37, 1/4 turn): "
            "https://www.chipfind.net/static/pdf/amphenol/bnc_coaxial_connectors.pdf",
            "coupling nut Ø14.50: https://www.milestek.com/media/descriptions/productspecs/MTCN0001.pdf",
        ],
    ),
    "dp": ConnectorSpec(
        key="dp",
        mating=Mating(insertion=(None, 44.1), latched_min=49.0, source="dp_mating"),
        label="DisplayPort (standard, 20 positions, latching)",
        standard="VESA DisplayPort (standard connector)",
        gender="male",
        keying="keyed",
        articulated="dp",  # the latch arms and the release button on their own joints (dp.py)
        layers=[Layer(0.0, 8.5, _DP_SHELL)],
        body=[(2.0, _DP_SHELL), (28.0, g2.rrect(20.0, 8.0, 1.5))],  # shell, overmold
        inline=None,
        panel=(2.0, g2.rect(24.0, 12.0)),
        clearance=0.06,
        plug_name="DisplayPort plug (latching)",
        panel_name="DisplayPort receptacle (device)",
        shell=_METAL,
        socket_shell=_METAL,
        color=_BLACK,
        approximate=[
            "chamfer 1.5 at one bottom corner (the D shape)",
            "8.5 into the receptacle",
            "overmold 20 × 8 × 28",
            "latch arms 1.2 wide at ±5.55, their roots 12 behind the receptacle's face, hooks 0.9 high; "
            "their springs; the release button and its spring (dp.py)",
            "receptacle: shell walls 0.4, latch holes 1.8 × 2.2, its back (dp.py)",
        ],
        sources=[
            "shell 16.10 × 4.76: https://dtsheet.com/doc/1419298/display-port-and-mini-display-port",
            "two metal latches (left, right) in the plug: "
            "https://www.tti.com/content/dam/ttiinc/manufacturers/molex/doc/molex-displayport-interconnect-"
            "system-datasheet-specification.pdf",
        ],
    ),
    "sata": ConnectorSpec(
        key="sata",
        mating=Mating(insertion=(None, 45.0), extraction=(10.0, None), source="sata_mating"),
        label="SATA signal (7 positions, latching)",
        standard="Serial ATA (signal segment, 1.27 mm pitch)",
        gender="female",
        keying="keyed",
        articulated="sata",  # the latch spring on its own joint (sata.py)
        # the housing around the device's L-shaped tongue, what enters the device connector
        layers=[Layer(0.0, 7.0, _SATA_FACE)],
        body=[(6.6, g2.rect(10.0, 4.2)), (14.0, g2.rect(11.0, 5.0))],  # housing, overmold
        inline=None,
        panel=(3.6, g2.rect(16.0, 8.0)),
        clearance=0.06,
        plug_name="SATA cable connector (female, latching)",
        panel_name="SATA signal connector (device)",
        color=_BLACK,
        approximate=[
            "housing 10 × 4.2, 7 into the device connector; overmold 11 × 5 × 14",
            "tongue 7.8 × 1.0 with an L-shaped key 0.7 × 2.4 at one end",
            "latch spring 6 wide, 9 long, 0.3 thick, its root 1 mm behind the front; two shoulders "
            "1.2 wide, 0.8 high; its spring (sata.py)",
            "device connector: walls, top cover with two depressions, back wall (sata.py)",
            "latch strength 20 N in the check (no public figure found)",
        ],
        sources=[
            "pitch 1.27 (7 positions): https://docs.rs-online.com/5ea2/A700000013663725.pdf",
            "latch: a spring fixed at the front, shoulders up into depressions under the mating "
            "connector's top cover, a release tab pressed down: https://patents.google.com/patent/US7083459",
        ],
    ),
    "fc": ConnectorSpec(
        key="fc",
        label="FC/PC (fibre, screw-on)",
        standard="IEC 61754-13",
        gender="male",
        keying="keyed",
        articulated="fc",
        # the nose (Ø4) and its key, what enters the adapter's barrel; the ferrule and the nut,
        # bodies of their own, are not in these sections (fc.py)
        layers=[Layer(0.0, 2.0, g2.union(g2.circle(4.0), g2.rect(2.0, 0.65, 0.0, 2.275)))],
        body=[(1.0, g2.circle(6.4)), (8.0, g2.circle(6.4)), (31.0, g2.circle(6.8))],  # shoulder, body, boot
        inline=None,
        panel=(6.0, g2.rect(15.0, 15.0)),
        clearance=0.1,
        density=6000.0,
        plug_name="FC/PC plug",
        panel_name="FC adapter (device)",
        shell=_METAL,
        socket_shell=_METAL,
        color="#e8c62c",
        approximate=[
            "ferrule spring rate 10 N/mm and travel 1.5 mm (the standard gives the force when mated)",
            "ferrule length 10, nose Ø4 × 2 around Ø2.6, key 2.0 × 0.65 on it",
            "shoulder Ø6.4 × 1, body Ø6.4 × 8, boot Ø6.8 to Ø3.8 over 31",
            "nut 7 long, its thread 4 long, its lip bore Ø6.8",
            "adapter bore Ø4.2, keyway 60° wide and 2.5 deep, sleeve bore Ø2.53 from 2.6 deep",
            "adapter flange 15 × 15 × 4, device face 24 × 24 × 16",
        ],
        sources=[
            "thread M8 × 0.75, ferrule Ø2.5, key: https://en.wikipedia.org/wiki/Optical_fiber_connector",
            "ferrule force 7.8 to 11.8 N when mated (IEC 60874-19-1 / 61754-13), key width ≤ 2.14 mm: "
            "https://trigopi.com/wp-content/uploads/2024/10/FC_Connector_datasheet.pdf",
            "adapter 15 square, 15 long with a 4 mm flange, nut Ø9.7: fc_adapter_drawing (sources.py)",
        ],
    ),
    "lc": ConnectorSpec(
        key="lc",
        label="LC/PC (fibre, latching)",
        standard="IEC 61754-20",
        gender="male",
        keying="keyed",
        articulated="lc",
        # the housing (4.5 square) and the latch above it, what enters the adapter; the latch and
        # the ferrule, bodies of their own, are in lc.py
        layers=[Layer(0.0, 6.5, g2.union(g2.rect(4.5, 4.5), g2.rect(3.0, 1.2, 0.0, 2.85)))],
        body=[(10.0, g2.rect(4.5, 4.5)), (20.0, g2.circle(4.2))],  # housing, boot
        inline=None,
        panel=(6.0, g2.rect(9.0, 9.0)),
        clearance=0.05,
        density=1300.0,
        plug_name="LC/PC plug",
        panel_name="LC adapter (device)",
        color="#2a6ebb",
        approximate=[
            "housing 4.5 × 4.5 × 16.5, boot Ø4.2 to Ø2.6 over 20",
            "latch: hinge 5.5 from the mating plane on the housing's top, plate 3 × 0.5 × 8 at 0.09 rad, "
            "lug 2.4 wide, 0.75 high, 1 to 3 behind the hinge, its front a 1.4 mm ramp, its back leaning "
            "back 0.22 mm at its top; torsion spring 0.02 N m/rad",
            "ferrule spring rate 5 N/mm and travel 1.5 mm (the standard gives the force when mated)",
            "adapter bore 4.6 wide, 5.6 high, window 3 long, stop 7.2 in, optical plane 9 in",
            "device face 14 × 14",
        ],
        sources=[
            "ferrule Ø1.2485 to 1.2495, ferrule force 5.0 to 6.0 N when mated: lc_interface (sources.py)",
        ],
    ),
    "sc": ConnectorSpec(
        key="sc",
        label="SC/PC (fibre, push-pull)",
        standard="IEC 61754-4",
        gender="male",
        keying="keyed",
        articulated="sc",
        # the inner housing's front, then the grip (7.4 × 9.0) and its key: what enters the adapter;
        # the grip, the ferrule and the adapter's latch arms are bodies of their own (sc.py)
        layers=[
            Layer(0.0, 1.5, g2.rect(5.4, 5.4)),
            Layer(1.5, 8.0, g2.union(g2.rect(7.4, 9.0), g2.rect(2.0, 0.6, 0.0, 4.8))),
        ],
        body=[
            (8.0, g2.rect(7.4, 9.0)),
            (4.0, g2.rect(5.4, 5.4)),
            (28.0, g2.circle(6.0)),
        ],  # grip, housing, boot
        inline=None,
        panel=(6.0, g2.rect(12.8, 11.0)),
        clearance=0.05,
        density=1300.0,
        plug_name="SC/PC plug",
        panel_name="SC adapter (device)",
        color="#2a6ebb",
        approximate=[
            "inner housing 5.4 square, 20 long, recesses 4.4 wide from 4 to 6 whose catch leans back 25°, "
            "front chamfered from 7 to 8",
            "grip 7.4 × 9.0 × 14.5, 1.8 mm of travel, slots 3.8 wide from 3 to 6.5 with two bars 0.6 wide, "
            "key 2 × 0.6",
            "latch arms hinged 4.1 from the axis, 12 deep, torsion spring 0.25 N m/rad each; hooks 2.4 wide, "
            "catch 0.6, ears beside them",
            "ferrule spring rate 10 N/mm and travel 2 mm (the standard gives the force when mated)",
            "adapter bore 10.8 × 9.1, stop 8.6 in, optical plane 10 in; device face 16 × 16",
        ],
        sources=[
            "ferrule Ø2.5, ferrule force 7.8 to 11.8 N when mated: sc_interface (sources.py)",
        ],
    ),
    "st": ConnectorSpec(
        key="st",
        label="ST/PC (fibre, bayonet)",
        standard="IEC 61754-2 (BFOC/2.5)",
        gender="male",
        keying="keyed",
        articulated="st",
        # the nose (Ø4) and its key, what enters the barrel; the nut and the ferrule are bodies of
        # their own (st.py)
        layers=[Layer(0.0, 4.0, g2.union(g2.circle(4.0), g2.rect(1.1, 1.0, 2.25, 0.0)))],
        body=[(12.0, g2.circle(6.2)), (28.0, g2.circle(6.0))],  # body, boot
        inline=None,
        panel=(6.0, g2.rect(12.0, 12.0)),
        clearance=0.1,
        density=7900.0,
        plug_name="ST/PC plug",
        panel_name="ST adapter (device)",
        shell=_METAL,
        socket_shell=_METAL,
        color="#8c9096",
        approximate=[
            "ferrule force when mated 7.8 to 11.8 N: the FC and SC range, "
            "not in the standard's public preview",
            "ferrule spring rate 10 N/mm and travel 2 mm",
            "nose Ø4 × 4 with a key 1.0 × 0.55; body Ø6.2 × 12; boot Ø6 to Ø3.6 over 28",
            "coupling nut Ø9.6, bore Ø6.5, 7.5 long; "
            "slots 1.7 wide: entries, a quarter-turn arc, a 0.4 notch",
            "adapter barrel Ø6.2, bore Ø4.2, 8 long, keyway 1.2 wide; studs 1.5 square out to Ø8.4, 3 deep",
            "flange 12 square, 3 thick; device face 18 square",
        ],
        sources=["ferrule Ø2.5, bayonet coupling nut, spring-loaded ferrule: st_interface (sources.py)"],
    ),
}


# ----------------------------------------------------------- parts & meshes


@dataclass
class Part:
    """A prism: a plane region extruded along z, in the part's frame (metres)."""

    region: object  # shapely geometry, metres
    z0: float
    z1: float
    kind: str  # "mating" | "body"
    leads: tuple = ()  # the lead-ins of its front face (leadin.py), () where its edges are square
    front: str = "z1"  # which end that face is at: a plug's tip is at z1, a receptacle's mouth at z0

    @property
    def _ends(self) -> tuple[float, float]:  # back, front
        return (self.z0, self.z1) if self.front == "z1" else (self.z1, self.z0)

    def mesh(self) -> TriMesh:
        if self.leads:
            return leadin.mesh(self.region, *self._ends, self.leads)
        return extrude(self.region, self.z0, self.z1)

    def convex_hulls(self) -> list[np.ndarray]:
        if self.leads:
            pieces = leadin.split(self.region, self.leads)
            return [leadin.prism(p, *self._ends, self.leads) for p in pieces]
        return [convex_prism_points(p, self.z0, self.z1) for p in g2.convex_parts(self.region)]


def _scale(region):
    from shapely import affinity

    return affinity.scale(region, MM, MM, origin=(0, 0))


def _steps_out(inner, outer) -> bool:
    """Whether a section is wider than another all around, by a lead-in at least: a step with edges
    of its own, not the same wall going on."""
    return outer.contains(inner.buffer(leadin.SIZE / MM))


def plug_parts(spec: ConnectorSpec) -> list[Part]:
    d = spec.depth
    parts = []
    for i, layer in enumerate(spec.layers):
        region = _scale(layer.region)
        guides = i == 0 or (not spec.twist and _steps_out(spec.layers[i - 1].region, layer.region))
        leads = leadin.leads(region, (layer.t1 - layer.t0) * MM) if guides else ()
        parts.append(Part(region, (d - layer.t1) * MM, (d - layer.t0) * MM, "mating", leads))
    z = 0.0
    for length, region in spec.body:
        parts.append(Part(_scale(region), (z - length) * MM, z * MM, "body"))
        z -= length
    return parts


TWIST_STEP = 2.0  # degrees between the sampled positions of a bayonet's turn


def _receptacle_cavity(spec: ConnectorSpec, layer) -> object:
    """The cavity a receptacle keeps clear at the depth of one plug layer: the layer grown by the
    clearance and, for a bayonet, swept through the locking turn made at full depth."""
    if not spec.twist:
        return cavity(spec, layer.region)
    key = (spec.key, layer.t0, layer.t1, spec.twist, spec.clearance)
    if key not in _SWEPT:
        steps = max(2, int(math.ceil(abs(spec.twist) / TWIST_STEP)) + 1)
        region = g2.union(*(g2.rotate(layer.region, a) for a in np.linspace(0.0, spec.twist, steps)))
        # simplified: the turned copies of a round outline leave many near-duplicate vertices
        _SWEPT[key] = _cavity(region.simplify(0.01), spec.clearance)
    return _SWEPT[key]


_SWEPT: dict = {}  # swept cavities of the bayonets, computed once


def receptacle_parts(spec: ConnectorSpec, mount: str = "panel") -> list[Part]:
    """The derived receptacle: outline minus the plug grown by the clearance, layer by layer.
    A bayonet's studs come out of it: what its plug never sweeps, pushed in and turned.

    mount = "panel": a block (device face, wall socket, inlet) of depth
    cavity + spec.panel[0]; mount = "inline": a receptacle body on a cable,
    spec.inline[0] long, the cable leaving at z = length.
    """
    if mount == "panel":
        back, outline = spec.panel
        total = spec.depth + back
    elif mount == "inline":
        if spec.inline is None:
            raise ValueError(f"{spec.key} has no receptacle on a cable")
        total, outline = spec.inline
        total = max(total, spec.depth + 3.0)
    else:
        raise ValueError(f"unknown mount {mount!r}")
    d, c = spec.depth, spec.clearance
    parts = []
    cavities = [_receptacle_cavity(spec, layer) for layer in spec.layers]
    for i, (layer, hollow) in enumerate(zip(spec.layers, cavities, strict=True)):
        solid = _scale(outline.difference(hollow))
        z0, z1 = d - layer.t1, d - layer.t0
        if layer.t0 == 0.0:
            z1 += c  # the cavity goes on past the plug tip by the clearance
        mouth = i + 1 == len(cavities)
        guides = mouth or (not spec.twist and _steps_out(hollow, cavities[i + 1]))
        leads = leadin.leads(solid, (z1 - z0) * MM, _scale(outline)) if guides else ()
        parts.append(Part(solid, z0 * MM, z1 * MM, "mating", leads, "z0"))
    parts.append(Part(_scale(outline), (d + c) * MM, total * MM, "body"))
    return [p for p in parts if not p.region.is_empty and p.z1 > p.z0]


def _split_cavity_region(solid, cavity, outline, wall):
    """A receptacle layer (outline minus cavity) in three: the shell wall around the cavity, the
    face beyond it, and the islands standing inside the cavity (tongue, pins, insert)."""
    from shapely.geometry import MultiPolygon

    polys = list(solid.geoms) if isinstance(solid, MultiPolygon) else [solid]
    rim = outline.exterior
    outer = [q for q in polys if q.distance(rim) < 1e-6]
    inner = [q for q in polys if q.distance(rim) >= 1e-6]
    outer = g2.union(*outer) if outer else None
    ring = outer.intersection(cavity.buffer(wall)) if outer is not None else None
    face = outer.difference(cavity.buffer(wall)) if outer is not None else None
    islands = g2.union(*inner) if inner else None
    return ring, face, islands


def receptacle_looks(spec: ConnectorSpec, mount: str = "panel") -> list[tuple]:
    """Visual pieces of a receptacle, [(Part, colour, look)], look in {"metal", "plastic"}.

    Visual only: the same solid as receptacle_parts, cut by colour (shell wall, device face,
    tongue or pins, body). The colliders come from receptacle_parts.
    """
    body_color = spec.panel_color if mount == "panel" else spec.color
    shell = spec.socket_shell or body_color
    _, outline = spec.panel if mount == "panel" else spec.inline
    d = spec.depth
    out = []

    def add(region, z0, z1, color, look, leads=()):
        if region is not None and not region.is_empty and z1 > z0:
            out.append((Part(_scale(region), z0 * MM, z1 * MM, "look", leads, "z0"), color, look))

    for p in receptacle_parts(spec, mount):
        z0, z1 = p.z0 / MM, p.z1 / MM
        if p.kind == "body":
            add(outline, z0, z1, body_color, "plastic")
            continue
        layer = next(la for la in spec.layers if abs((d - la.t1) - z0) < 1e-9)
        cavity = _receptacle_cavity(spec, layer)
        solid = outline.difference(cavity)
        ring, face, islands = _split_cavity_region(solid, cavity, outline, SHELL_WALL)
        add(ring, z0, z1, shell, "metal" if shell in METALS else "plastic", p.leads)
        add(face, z0, z1, body_color, "plastic", p.leads)
        add(islands, z0, z1, spec.socket_insert, "metal" if spec.insert_metal else "plastic", p.leads)
    return out


def plug_looks(spec: ConnectorSpec) -> list[tuple]:
    """Visual pieces of a plug, [(Part, colour, look)], look in {"metal", "plastic", "clear"}.

    The mating part in the shell colour (metal) or clear plastic, cut into bands where the
    spec has some (the insulator rings of a jack plug); the body behind in the body colour.
    """
    d = spec.depth
    mating = spec.shell or spec.color
    look = "clear" if spec.clear else ("metal" if mating in METALS else "plastic")
    out = []
    # plug_parts gives the mating layers first, in the spec's order
    for index, p in enumerate(plug_parts(spec)):
        if p.kind == "body":
            out.append((p, spec.color, "plastic"))
            continue
        color0, look0 = (_METAL, "metal") if index in spec.pin_layers else (mating, look)
        if index in spec.pin_layers or not spec.plug_insert:
            pieces = [(p.region, color0, look0)]
        else:  # a metal rim around an insulating insert
            from shapely.geometry import Polygon

            envelope = g2.union(*[Polygon(q.exterior) for q in _polygons(p.region)])
            core = envelope.buffer(-spec.plug_rim * MM)
            pieces = [
                (p.region.difference(core), color0, look0),
                (p.region.intersection(core), spec.plug_insert, "plastic"),
            ]
        # p spans tip distances t in [d - z1, d - z0]; cut it at the bands
        t_lo, t_hi = d - p.z1 / MM, d - p.z0 / MM
        cuts = sorted({t_lo, t_hi, *[t for b in spec.bands for t in b[:2] if t_lo < t < t_hi]})
        for a, b in zip(cuts, cuts[1:], strict=False):
            band = next((bd for bd in spec.bands if bd[0] <= a and b <= bd[1]), None)
            for region, color, lk in pieces:
                if region.is_empty:
                    continue
                if band:
                    color, lk = band[2], "plastic"
                leads = p.leads if a == t_lo else ()  # the band at the tip has the tip's edges
                out.append((Part(region, (d - b) * MM, (d - a) * MM, "look", leads), color, lk))
    return out


def _polygons(region):
    from shapely.geometry import MultiPolygon

    return list(region.geoms) if isinstance(region, MultiPolygon) else [region]


def part_mesh(parts: list[Part]) -> TriMesh:
    return merge([p.mesh() for p in parts])


def mass_of(parts: list[Part], density: float) -> dict:
    return mass_properties(part_mesh(parts), density)


def fits(
    spec: ConnectorSpec,
    angle_deg: float,
    mount: str = "panel",
    tol: float = 1e-9,
    socket: ConnectorSpec | None = None,
) -> bool:
    """Does the plug, turned by angle about the insertion axis, enter the receptacle fully?

    Plane test, layer by layer: the turned plug cross-section must not overlap
    the receptacle's solid at any depth it goes through. `socket` tests the plug
    of `spec` against the receptacle of another family (a 5.5 × 2.5 plug in a
    5.5 × 2.1 jack); by default the receptacle is the plug's own.
    """
    socket = socket or spec
    outline = socket.panel[1] if mount == "panel" else socket.inline[1]
    solids = [outline.difference(_receptacle_cavity(socket, other)) for other in socket.layers]
    for layer in spec.layers:
        turned = g2.rotate(layer.region, angle_deg)
        # every receptacle layer the turned plug layer passes through on its way in
        for other, solid in zip(socket.layers, solids, strict=True):
            if other.t1 <= layer.t0 + 1e-12:
                continue
            if turned.intersection(solid).area > tol:
                return False
    return True


def locked(spec: ConnectorSpec, mount: str = "panel", tol: float = 1e-9) -> bool:
    """A bayonet, pushed in and turned: can it no longer come straight out? Each plug layer,
    turned by the twist, meets the receptacle's solid at some depth it would pass on its way out."""
    if not spec.twist:
        return False
    outline = spec.panel[1] if mount == "panel" else spec.inline[1]
    for layer in spec.layers:
        turned = g2.rotate(layer.region, spec.twist)
        for other in spec.layers:
            if other.t0 < layer.t1 - 1e-12:
                continue  # on the way out a layer only passes the depths nearer the front
            solid = outline.difference(_receptacle_cavity(spec, other))
            if turned.intersection(solid).area > tol:
                return True
    return False


def _cavity(region, clearance: float):
    return region.buffer(clearance, quad_segs=g2.QUAD_SEGS, join_style="mitre")


def cavity(spec: ConnectorSpec, region):
    """What a receptacle keeps clear around a plug cross-section: the outline grown by the outer
    clearance (per axis when the opening is published), what stands inside the plug (its holes:
    the receptacle's tongue or pins) shrunk by the spec's clearance."""
    cx, cy = spec.outer_clearance
    if cx == cy == spec.clearance:
        return _cavity(region, spec.clearance)
    from shapely.geometry import Polygon

    polys = list(region.geoms) if hasattr(region, "geoms") else [region]
    out = g2.union(*(_grow(Polygon(p.exterior), cx, cy) for p in polys))
    for p in polys:
        for hole in p.interiors:
            out = out.difference(_cavity(Polygon(hole), -spec.clearance))
    return out


def _grow(poly, cx: float, cy: float):
    """A polygon grown by cx along x and cy along y (mitred: straight edges move by exactly that)."""
    if cx == cy:
        return _cavity(poly, cx)
    from shapely import affinity

    k = cy / cx
    squeezed = affinity.scale(poly, 1.0, 1.0 / k, origin=(0, 0))
    return affinity.scale(_cavity(squeezed, cx), 1.0, k, origin=(0, 0))


def admissible_angles(spec: ConnectorSpec, step: float = 15.0) -> list[float]:
    return [a for a in np.arange(0.0, 360.0, step) if fits(spec, float(a))]


def keying_of(spec: ConnectorSpec) -> str:
    """Keying found from the geometry: none (any angle), square (every quarter turn),
    reversible (0° and 180°) or keyed (one orientation)."""
    angles = admissible_angles(spec)
    if len(angles) == int(360 / 15):
        return "none"
    if 90.0 in angles and 180.0 in angles:
        return "square"
    if 180.0 in angles:
        return "reversible"
    return "keyed"
