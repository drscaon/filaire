"""A coiled cord's rod against the coil itself, wound turn by turn, in MuJoCo.

Development tool, not part of the package. Needs the dev extras; takes a few minutes:

    python scripts/coil_model.py

Filaire models a coiled cord along its axis, as a rod with the bending, twist
and axial springs of a helical spring. This script builds the coil that the rod
stands for: the wire of a `coiled_handset` cord as a chain of capsules on a
helix, each joint with the bending and twist of the bare wire. It knows nothing
of the coil's formulas. The first link is held, the last one takes the same load
as the rod, and the two results are set side by side:

- pulled along the axis, the far end free to turn;
- twisted, and bent by a moment, the turns apart;
- bent with the turns touching, as in a cord that nothing stretches;
- the time of one simulation step, for a whole cord and for its coil.

The table of "The rod against the coil itself" in docs/physics.md is this
script's output; tests/test_sim.py runs a short coil on every commit.
"""

from __future__ import annotations

import math
import tempfile
import time

import mujoco
import numpy as np
from pxr import Usd

from filaire import generate_scene, write_outputs
from filaire.sim.mujoco_model import cable_model
from filaire.sim.usd_reader import cable_paths, read_cable

COILED = 0.25  # m of coil, the preset's shortest cord
DAMPING_TIME = 0.03  # s, of the wire's joints: heavy, only the resting pose matters here


def cord():
    """A coiled handset cord as Filaire builds it."""
    return generate_scene("coiled_handset", count=1, length=COILED, layout="straight", seed=3).cables[0]


def helix(cable, turns: int, per_turn: int, dt: float = 1e-3, touching: bool = False):
    """(model, pitch): the coil's wire as a chain of capsules, its first link fixed to the world.

    touching: wound turn against turn, and each turn collides with the next; else the preset's
    pitch, and nothing collides."""
    coil = cable.coil
    ei, gj = coil["lead_stiffness"]  # of the bare wire
    wire = coil["wire"]
    pitch = wire if touching else coil["pitch"]
    t = np.arange(turns * per_turn + 1) * 2 * math.pi / per_turn
    r = coil["diameter"] / 2
    nodes = np.column_stack([r * np.cos(t), r * np.sin(t), -pitch * t / (2 * math.pi)])
    arc = math.hypot(math.pi * coil["diameter"], pitch) / per_turn

    spec = mujoco.MjSpec()  # not MJCF: its reader refuses a chain of more than 500 nested bodies
    spec.option.timestep = dt
    spec.option.integrator = mujoco.mjtIntegrator.mjINT_IMPLICITFAST
    spec.option.gravity = [0, 0, 0]
    body, origin = spec.worldbody, np.zeros(3)
    for i, (a, b) in enumerate(zip(nodes[:-1], nodes[1:], strict=True)):
        body = body.add_body(name=f"link{i}", pos=a - origin)
        x = (b - a) / np.linalg.norm(b - a)
        y = np.cross([0, 0, 1], x)
        y /= np.linalg.norm(y)
        if i:
            for axis, k in ((x, gj / arc), (y, ei / arc), (np.cross(x, y), ei / arc)):
                body.add_joint(axis=axis, stiffness=k, damping=k * DAMPING_TIME)
        body.add_geom(
            name=f"wire{i}",
            type=mujoco.mjtGeom.mjGEOM_CAPSULE,
            fromto=[0, 0, 0, *(b - a)],
            size=[wire / 2, 0, 0],
            mass=coil["wire_density"] * arc,
            contype=0,
            conaffinity=0,
        )
        origin = a
    body.add_site(name="axis", pos=[0, 0, nodes[-1][2]] - origin)  # the far end, on the coil's axis
    if touching:
        links = turns * per_turn
        for i in range(links):
            for j in range(i + per_turn - 1, min(i + per_turn + 2, links)):
                spec.add_pair(
                    geomname1=f"wire{i}",
                    geomname2=f"wire{j}",
                    condim=3,
                    friction=[0.3, 0.3, 0.005, 0.0001, 0.0001],
                    solref=[2 * dt, 1],  # hard: the turns sink about 0.01 mm into each other
                    solimp=[0.99, 0.999, 1e-4, 0.5, 2],
                )
    return spec.compile(), pitch


def _load(model, force=(0, 0, 0), torque=(0, 0, 0), seconds: float = 6.0):
    """The state at rest under a load on the coil's axis, applied over 0.2 s to the last link."""
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    site, last = model.site("axis").id, model.nbody - 1
    force, torque = np.array(force, float), np.array(torque, float)
    while data.time < seconds:
        before = data.site_xpos[site].copy(), data.xmat[last].copy()
        for _ in range(round(0.02 / model.opt.timestep)):
            ramp = min(1.0, data.time / 0.2)
            data.qfrc_applied[:] = 0
            mujoco.mj_applyFT(
                model, data, ramp * force, ramp * torque, data.site_xpos[site], last, data.qfrc_applied
            )
            mujoco.mj_step(model, data)
        turned = np.abs(data.xmat[last] - before[1]).max()
        if data.time > 0.3 and np.linalg.norm(data.site_xpos[site] - before[0]) < 1e-7 and turned < 1e-5:
            break
    if data.warning[mujoco.mjtWarning.mjWARN_BADQACC].number:
        raise RuntimeError("the coil became unstable: take a smaller time step")
    return data


def _turned(model, data) -> np.ndarray:
    """The rotation of the last link since the coil at rest, as a vector (its angle its length)."""
    rest = mujoco.MjData(model)
    mujoco.mj_forward(model, rest)
    last = model.nbody - 1
    quat, back, turn = np.zeros(4), np.zeros(4), np.zeros(3)
    mujoco.mju_negQuat(back, rest.xquat[last])
    mujoco.mju_mulQuat(quat, data.xquat[last], back)
    mujoco.mju_quat2Vel(turn, quat, 1.0)
    return turn


def _joints(model, per_turn: int) -> float:
    """Turns of the coil that bend: the first link is held, so there is a joint less than links."""
    return model.njnt / 3 / per_turn


def stretch(cable, times: float, turns: int = 8, per_turn: int = 24) -> dict:
    """Pull with the force that takes the rod to `times` its length."""
    model, pitch = helix(cable, turns, per_turn)
    rest = turns * pitch
    whole = cable.coil["coiled_length"] / cable.coil["pitch"]  # turns of the cord's coil
    k = cable.axial_stiffness * whole / _joints(model, per_turn)
    data = _load(model, force=(0, 0, -k * rest * (times - 1)))
    return {
        "rod": times,
        "coil": float(-data.site("axis").xpos[2] / rest),
        "turned_deg_per_turn": math.degrees(_turned(model, data)[2]) / turns,
    }


def twist(cable, degrees: float, turns: int = 6, per_turn: int = 12) -> dict:
    """Twist about the axis with the torque that turns the rod by `degrees` per turn of coil."""
    model, pitch = helix(cable, turns, per_turn)
    rod = math.radians(degrees) * _joints(model, per_turn)
    torque = cable.torsional_stiffness * rod / (pitch * _joints(model, per_turn))
    return {"rod": rod, "coil": float(_turned(model, _load(model, torque=(0, 0, torque)))[2])}


def bend(cable, radius: float, turns: int = 6, per_turn: int = 12, touching: bool = False) -> dict:
    """Bend with the moment that gives the rod this radius, m."""
    model, pitch = helix(cable, turns, per_turn, dt=2e-4 if touching else 1e-3, touching=touching)
    torque = (0, cable.bending_stiffness[0] / radius, 0)
    data = _load(model, torque=torque, seconds=1.0 if touching else 6.0)
    angle = float(np.linalg.norm(_turned(model, data)))
    return {"rod": pitch * _joints(model, per_turn) / radius, "coil": angle}


def step_time(model, data, steps: int) -> float:
    """Seconds of one simulation step."""
    mujoco.mj_step(model, data)
    t = time.perf_counter()
    mujoco.mj_step(model, data, steps)
    return (time.perf_counter() - t) / steps


def main() -> None:
    cable = cord()
    coil = cable.coil
    wire_mm, coil_mm = coil["wire"] * 1e3, coil["diameter"] * 1e3
    print(f"MuJoCo {mujoco.__version__}, wire of {wire_mm:.1f} mm on a coil of {coil_mm:.1f} mm")
    print("\npulled")
    for times in (1.2, 2, 3, 5):
        r = stretch(cable, times)
        print(
            f"  rod {times} times its length, coil {r['coil']:.3f}: the rod stretches "
            f"{(times - 1) / (r['coil'] - 1) - 1:+.1%}; the coil's free end turns by "
            f"{r['turned_deg_per_turn']:+.1f} degrees per turn"
        )
    print("\ntwisted and bent: how many times as stiff as the rod the coil is")
    for degrees in (-10, 10):
        r = twist(cable, degrees)
        print(f"  twisted by {degrees:+} degrees per turn: {r['rod'] / r['coil']:.2f}")
    for touching in (False, True):
        for radius in (0.1, 0.05, 0.03):
            r = bend(cable, radius, touching=touching)
            what = "touching" if touching else "apart"
            print(f"  bent to {radius * 1e3:.0f} mm, turns {what}: {r['rod'] / r['coil']:.2f}")
    print("\none step")
    with tempfile.TemporaryDirectory() as tmp:
        folder = write_outputs(generate_scene("coiled_handset", count=1, length=COILED, seed=3), tmp)
        stage = Usd.Stage.Open(str(folder / "filaire_coiled_handset.usdc"))
        model, init = cable_model(read_cable(stage, cable_paths(stage)[0]))
    data = mujoco.MjData(model)
    init(data)
    rod = step_time(model, data, 500)
    print(f"  the whole cord as a rod: {model.nbody - 1} bodies, {rod * 1e3:.2f} ms")
    model, _ = helix(cable, round(coil["turns"]), 12)
    wire = step_time(model, mujoco.MjData(model), 2)
    print(f"  its coil, {round(coil['turns'])} turns of 12 links: {model.nbody - 1} bodies, {wire:.2f} s")


if __name__ == "__main__":
    main()
