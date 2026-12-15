"""The BNC plug (IEC 61169-8) with its moving part articulated: the bayonet coupling sleeve.

A BNC plug couples to its jack by a quarter turn of its sleeve. The jack's barrel carries two studs;
the sleeve has two slots, each an axial entry from its front and a quarter-turn arc at its far end.
Pushed in, the studs run down the entries; the sleeve is turned a quarter turn and the studs run
along the arcs, which hold the plug in. The body (the pin, the outer contact and its insulator, the
crimp ferrule, the boot) does not turn with it. So the plug is two rigid bodies:

- the body: what the cable holds, the contacts inside the sleeve, the crimp ferrule, the boot;
- the coupling sleeve (`Sleeve`): a revolute joint about the plug's +Z, slotted, with its grip
  ridges.

The geometry is the family's (connectors.py, `bnc`): its layers, cut at a diameter between the
contacts (Ø8) and the sleeve's bore (Ø10.1), give the body's part and the sleeve's. The jacks (the
fixed one of `sockets.usdc` and the one on a cable) are derived from the whole plug as before: they
keep clear of everything the plug sweeps, pushed in then turned.

Simplified: the sleeve's wave spring (it presses the studs into a detent at the arc's end) is not
modelled: the sleeve only turns, and a little joint friction keeps it where it is turned.

Frames as everywhere in Filaire (connectors.py): the mate frame's origin on the jack's front face
when the plug is in, +Z the insertion direction. Lengths in metres.
"""

from __future__ import annotations

from dataclasses import replace

from . import geometry2d as g2
from .connectors import CONNECTORS, Layer, part_mesh, plug_looks, plug_parts
from .moving import MovingPart, props

SLEEVE_FRICTION = 1e-3  # N m, the joint friction that keeps the sleeve where it is turned
SLEEVE_DAMPING = 1e-5  # N m s/rad, numerical
CUT = 9.0  # mm: the diameter between the contacts (Ø8) and the sleeve's bore (Ø10.1)


def _split(spec):
    """The family's spec cut in two: the body's (inside CUT, with the crimp ferrule and boot) and the
    sleeve's (outside CUT, no body)."""
    inside = g2.circle(CUT)
    body = [Layer(la.t0, la.t1, la.region.intersection(inside)) for la in spec.layers]
    sleeve = [Layer(la.t0, la.t1, la.region.difference(inside)) for la in spec.layers]
    body = [la for la in body if not la.region.is_empty]
    sleeve = [la for la in sleeve if not la.region.is_empty]
    return replace(spec, layers=body), replace(spec, layers=sleeve, body=[])


def _visuals(spec, cable_color: str | None):
    groups: dict = {}
    for part, color, look in plug_looks(spec):
        groups.setdefault((color, look), []).append(part)
    return [(part_mesh(sel), color, look) for (color, look), sel in groups.items()]


def plug(cable_color: str, spring_force: float | None = None) -> dict:
    """The BNC plug: {"frame": (visuals, hulls, mass, com, inertia), "moving": [sleeve]}."""
    spec = CONNECTORS["bnc"]
    body_spec, sleeve_spec = _split(spec)
    body_parts = plug_parts(body_spec)
    m, c, i = props([part_mesh(body_parts)], spec.density)
    hulls = [h for p in body_parts for h in p.convex_hulls()]
    frame = (_visuals(body_spec, cable_color), hulls, m, c, i)

    sleeve_parts = plug_parts(sleeve_spec)
    m, c, i = props([part_mesh(sleeve_parts)], spec.density)
    sleeve = MovingPart(
        "Sleeve",
        "revolute",
        _visuals(sleeve_spec, cable_color),
        [h for p in sleeve_parts for h in p.convex_hulls()],
        m,
        c,
        i,
        damping=SLEEVE_DAMPING,
        friction=SLEEVE_FRICTION,
        attrs={"filaire:bayonetTurn": float(spec.twist)},
    )
    return {"frame": frame, "moving": [sleeve]}
