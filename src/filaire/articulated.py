"""The connector families whose moving parts are bodies of their own, behind one interface.

A family (ConnectorSpec.articulated) names its module: fc (a coupling nut screwed onto a thread, a
sprung ferrule), lc (a sprung latch, a sprung ferrule), sc (a sliding grip, a sprung ferrule, and
two sprung latch arms in its fixed receptacle), st (a bayonet coupling nut, a sprung ferrule) or
bnc (a bayonet coupling sleeve; no spring, and its jacks derived from the plug as before) or rj45
(a sprung latch tab; no ferrule, its fixed jack its own, its inline coupler derived) or sata (the
same on a SATA signal cable connector, its device connector its own) or dp (two sprung latch arms
and a release button that presses both, its receptacle its own).
What is drawn for a plug: the ferrule's spring force when mated, uniform over its standard's range
(aspect mating), and, for a threaded family, its nut's thread clearance in the 6H band (aspect
clearance); for a fixed receptacle, its thread clearance in the 6g band. The middle of each range
when the aspect is off.
"""

from __future__ import annotations

from . import bnc, dp, fc, lc, rj45, sata, sc, st, threads

MODULES = {"fc": fc, "lc": lc, "sc": sc, "st": st, "bnc": bnc, "rj45": rj45, "sata": sata, "dp": dp}
SPRUNG = {"fc", "lc", "sc", "st"}  # a sprung ferrule: its force when mated is drawn
SOCKETS = {
    "fc",
    "lc",
    "sc",
    "st",
    "rj45",
    "sata",
    "dp",
}  # a fixed receptacle of their own (the others: derived)
THREADED = {"fc"}


def spring_range(kind: str) -> tuple[float, float]:
    return MODULES[kind].SPRING_FORCE


def thread_range(kind: str, part: str) -> tuple[float, float]:
    """The clearance band (m, radial per side) of a threaded family's nut ('internal') or barrel
    ('external')."""
    m = MODULES[kind]
    return threads.clearance_range(part, m.PITCH, m.MAJOR)


def draw(kind: str, u_spring: float, u_thread: float, mating: bool = True, clearance: bool = True) -> dict:
    """What a plug of the family draws, from two uniform numbers (the middle when an aspect is off)."""
    if kind not in SPRUNG:
        return {}
    lo, hi = spring_range(kind)
    out = {"spring_force": lo + (u_spring if mating else 0.5) * (hi - lo)}
    if kind in THREADED:
        lo, hi = thread_range(kind, "internal")
        out["nut_clearance"] = lo + (u_thread if clearance else 0.5) * (hi - lo)
    return out


def nominal(kind: str) -> dict:
    return draw(kind, 0.5, 0.5)


def plug(kind: str, cable_color: str, drawn: dict) -> dict:
    """{"frame": (visuals, hulls, mass, com, inertia), "moving": [moving.MovingPart]}."""
    if kind == "fc":
        return fc.plug(cable_color, drawn["spring_force"], drawn["nut_clearance"])
    if kind not in SPRUNG:
        return MODULES[kind].plug(cable_color)
    return MODULES[kind].plug(cable_color, drawn["spring_force"])


def socket(kind: str, clearance: float | None = None) -> dict:
    """{"visuals", "hulls", "mass", "attrs", "moving"}: the fixed receptacle, with its own moving parts
    (moving.MovingPart, in its frame; the SC adapter's latch arms); clearance (m) for a threaded
    family, None for the middle of its band."""
    if kind == "fc":
        if clearance is None:
            lo, hi = thread_range(kind, "external")
            clearance = (lo + hi) / 2
        out = fc.adapter(clearance)
        out["attrs"] = {
            "filaire:threadClearance": float(clearance),
            "filaire:threadPitch": float(fc.PITCH),
            "filaire:threadMajorDiameter": float(fc.MAJOR),
        }
    else:
        out = MODULES[kind].adapter()
        out["attrs"] = {}
    out.setdefault("moving", [])
    return out
