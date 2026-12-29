"""Simulation checks in MuJoCo, on CPU, read from the OpenUSD files.

- **drop**: each tested cable, with its selected ends, is lifted 2 cm and
  dropped on the ground in its authored layout; it must stay finite, not go
  through the ground and come to rest.
- **sag** (straight cables): a sample of the cable is clamped at one end and
  sags under its own weight; the tip deflection is compared with the
  cantilever beam w L⁴ / (8 E I), E I read back from the joint springs in
  the file. The sample length is chosen for a deflection of about 10 % of
  its length, where the linear beam formula holds.
- **coil** (coiled cords): a coil hangs from its top; its extension is
  compared with W / (2 k) for a spring of stiffness k loaded by its own
  weight W.
- **insertion**: for every connector family of the scene, the plug read
  from the cable file is pushed into the fixed receptacle read from
  `sockets.usdc` (and into the receptacle on a cable, when the family has
  one), at 0°, 90° and 180° about the insertion axis. It must go in fully at
  the angles its keying allows and be stopped at the others.
- **off line** (the same plugs, in the fixed receptacle): held by a hand on
  springs 0.2 mm to a side, 1° askew and turned by 1°, the plug must go in all
  the same: its lead-in and the receptacle's bring it back (off_line_check).
- **extraction** (fixed receptacles with a drawn extraction force): the plug,
  fully in, sits on a slide whose joint friction is the receptacle's
  `filaire:extractionForce`; a pull rising by 2 N/s must not move it before
  that force, and must draw it out within 5 % of it.
- **play** (latched plugs: LC, RJ45, DisplayPort, SATA): seated in the fixed
  receptacle on a free joint, a horizontal jack, with the weight of the plug
  and of 15 cm of its cable at its back; it must tilt no more than its
  cavity's clearance allows (play_check).
"""

from __future__ import annotations

import json
import math
from dataclasses import replace
from pathlib import Path

import mujoco
import numpy as np
from pxr import Usd

from .. import dp, lc, rj45, sata
from ..newton import CONTACT
from .mujoco_model import add_hulls, cable_model, chain_model, coarsen
from .usd_reader import cable_paths, end_options, read_cable, read_sockets

G = 9.81
EXPECTED = {"none": {0, 90, 180}, "square": {0, 90, 180}, "reversible": {0, 180}, "keyed": {0}}


def _finite(data) -> bool:
    """The simulation stayed finite. MuJoCo resets the state when its accelerations blow up and
    carries on, so a finite end state alone can hide an instability: its warning counter is read too."""
    return bool(np.isfinite(data.qpos).all()) and data.warning[mujoco.mjtWarning.mjWARN_BADQACC].number == 0


# ------------------------------------------------------------------ drop


def drop_check(cable, seconds: float = 3.0, max_links: int | None = 60) -> dict:
    full = len(cable.segments)
    if max_links:
        cable = coarsen(cable, max_links)
    model, init = cable_model(cable)
    data = mujoco.MjData(model)
    init(data)
    steps = int(seconds / model.opt.timestep)
    min_dist = 0.0
    for i in range(steps):
        mujoco.mj_step(model, data)
        if not np.isfinite(data.qpos).all():
            break
        if i >= steps // 2:  # resting contact, after the impact
            for c in data.contact[: data.ncon]:
                if c.geom1 == 0 or c.geom2 == 0:  # the ground plane
                    min_dist = min(min_dist, c.dist)
    finite = _finite(data)
    speed = float(np.abs(data.cvel[1:, 3:]).max()) if finite else math.inf
    heights = data.xpos[1 : 1 + len(cable.segments), 2] if finite else np.array([math.nan])
    radius = cable.segments[0].capsule[0] if cable.segments[0].capsule else cable.segments[0].box[2] / 2
    ok = finite and speed < 0.05 and -min_dist < 0.5 * radius
    return {
        "cable": cable.name,
        "ends": cable.variants,
        "segments": full,
        "links_simulated": len(cable.segments),
        "seconds": seconds,
        "finite": finite,
        "max_speed_end": round(speed, 4),
        "max_ground_penetration_mm": round(-min_dist * 1e3, 3),
        "mean_height_mm": round(float(np.mean(heights)) * 1e3, 2),
        "passed": bool(ok),
    }


# ------------------------------------------------------------- sag / coil


def _settle(model, data, seconds: float, max_seconds: float = 60.0):
    """Simulate at least `seconds`, then until every joint speed is below 1e-6."""
    while data.time < seconds or (np.abs(data.qvel).max() > 1e-6 and data.time < max_seconds):
        mujoco.mj_step(model, data)


def sag_check(cable, links: int = 40) -> dict:
    seg = cable.segments[0]
    L_seg = seg.capsule[1] if seg.capsule else seg.box[0]
    radius = seg.capsule[0] if seg.capsule else seg.box[2] / 2
    w = seg.mass / L_seg * G  # N/m
    j = cable.joints[0]
    EI = j.stiffness["rotY"] * L_seg  # bending in the vertical plane, cable lying flat
    GJ = j.stiffness["rotX"] * L_seg
    L = (0.8 * EI / w) ** (1 / 3)  # tip deflection ≈ 10 % of L
    dl = L / (links + 0.5)
    model = chain_model(links, dl, w / G * dl, radius, EI / dl, GJ / dl, offset=dl / 2)
    data = mujoco.MjData(model)
    _settle(model, data, 4.0)
    tip = data.xpos[-1] + data.xmat[-1].reshape(3, 3) @ np.array([dl / 2, 0, 0])
    sim = float(-tip[2])
    beam = w * L**4 / (8 * EI)
    # same chain, small-angle theory: hinge j (at x_j) turns by M_j / k
    x = dl / 2 + np.arange(links) * dl
    centers = x + dl / 2
    discrete = float(sum(w * dl * (centers[centers > xj] - xj).sum() / (EI / dl) * (L - xj) for xj in x))
    err = sim / beam - 1
    return {
        "cable": cable.name,
        "bending_stiffness_nm2": float(f"{EI:.4g}"),
        "sample_length_m": round(L, 4),
        "tip_deflection_mm": round(sim * 1e3, 2),
        "beam_theory_mm": round(beam * 1e3, 2),
        "discrete_theory_mm": round(discrete * 1e3, 2),
        "error": round(float(err), 4),
        "passed": bool(abs(err) < 0.05),
    }


def coil_check(cable) -> dict:
    # the coil only: its joints stretch; the straight leads at the ends do not
    coil_joints = [i for i, j in enumerate(cable.joints) if j.free_axial]
    n = len(coil_joints) + 1
    seg = cable.segments[coil_joints[len(coil_joints) // 2]]
    j0 = cable.joints[coil_joints[0]]
    L_seg = seg.capsule[1]
    k_j = j0.stiffness["transX"]
    model = chain_model(
        n,
        L_seg,
        seg.mass,
        seg.capsule[0],
        j0.stiffness["rotY"],
        j0.stiffness["rotX"],
        vertical=True,
        k_axial=k_j,
    )
    data = mujoco.MjData(model)
    _settle(model, data, 6.0)
    ext = float(sum(data.qpos[model.joint(f"s{i}").qposadr[0]] for i in range(n)))
    W = seg.mass * n * G
    k_total = k_j / n  # n slides in series (the first one at the top support)
    theory = W / (2 * k_total) * (n + 1) / n  # exact for n lumped links
    err = ext / theory - 1
    return {
        "cable": cable.name,
        "coil_stiffness_n_per_m": float(f"{k_total:.4g}"),
        "weight_n": round(W, 4),
        "extension_mm": round(ext * 1e3, 2),
        "spring_theory_mm": round(theory * 1e3, 2),
        "error": round(float(err), 4),
        "passed": bool(abs(err) < 0.05),
    }


def stiffness_check(cable) -> dict:
    """The coil of a coiled cord (coil_check), the sag of any other cable (sag_check). The coil is
    looked for along the whole cord: its first and last joints are its straight leads', which do not
    stretch."""
    return coil_check(cable) if any(j.free_axial for j in cable.joints) else sag_check(cable)


# -------------------------------------------------------------- insertion


def _pushing(contact: dict = CONTACT):
    """A scene without gravity to push a plug in, its contacts as hard as the file's Newton layer says.
    MuJoCo's own are for bodies of a kilogram: they give half a millimetre under 5 N, and a plug the
    wrong way round is pressed through its lead-in."""
    spec = mujoco.MjSpec()
    spec.option.timestep = 1e-4
    spec.option.gravity = [0, 0, 0]
    spec.default.geom.solref = list(contact["mjc:solref"])
    spec.default.geom.solimp = list(contact["mjc:solimp"])
    return spec


def _pusher(spec, joint: str, stiffness: float, damping: float, force: float) -> None:
    """A position drive on a sliding joint, of at most `force` N."""
    act = spec.add_actuator(name="push", target=joint, trntype=mujoco.mjtTrn.mjTRN_JOINT)
    act.gaintype = mujoco.mjtGain.mjGAIN_FIXED
    act.biastype = mujoco.mjtBias.mjBIAS_AFFINE
    act.gainprm[0] = stiffness
    act.biasprm[1] = -stiffness
    act.biasprm[2] = -damping
    act.forcelimited = True
    act.forcerange = [-force, force]


def _push(model, data, joint: str, depth: float, seconds: float) -> float:
    """Drive the plug from 2 mm in front of the receptacle to its full depth; how deep its tip went
    past the front face (m)."""
    start = -(depth + 0.002)
    q = model.joint(joint).qposadr[0]
    data.qpos[q] = start
    steps = int(seconds / model.opt.timestep)
    for i in range(steps):
        data.ctrl[0] = start + (0.0005 - start) * min(1.0, 1.25 * i / steps)
        mujoco.mj_step(model, data)
    return float(data.qpos[q] - start - 0.002)


def insertion_check(plug, receptacle_hulls, depth: float, angle_deg: float, seconds: float = 1.0) -> dict:
    """Push a plug along its axis into a receptacle; both in the mate frame (origins coincide when in)."""
    spec = _pushing()
    add_hulls(spec, spec.worldbody, receptacle_hulls, "rec", 0.3, (0.8, 0.8, 0.8, 1))
    a = math.radians(angle_deg)
    b = spec.worldbody.add_body(name="plug", pos=[0, 0, 0], quat=[math.cos(a / 2), 0, 0, math.sin(a / 2)])
    b.add_joint(name="slide", type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0, 0, 1], damping=2.0)
    b.explicitinertial = True
    b.ipos = [0, 0, 0]
    b.iquat = [1, 0, 0, 0]
    b.mass = max(plug.mass, 1e-3)
    b.inertia = list(np.maximum(plug.inertia, 1e-9))
    add_hulls(spec, b, plug.hulls, "plug", 0.3)
    _pusher(spec, "slide", 2000.0, 0.0, 5.0)
    model = spec.compile()
    data = mujoco.MjData(model)
    reached = _push(model, data, "slide", depth, seconds)
    return {
        "angle": angle_deg,
        "depth_reached_mm": round(reached * 1e3, 3),
        "fraction": round(reached / depth, 3),
    }


OFF_LINE = (2e-4, 1.0)  # m to a side and degrees askew, about where a robot puts a plug it sees
HAND = (0.5, 1e-3)  # kg, kg m²: the hand of off_line_check
HAND_SPRINGS = (2000.0, 2.0)  # N/m to its sides, N m/rad in its wrist


def off_line_check(plug, receptacle_hulls, depth: float, side_deg: float, seconds: float = 1.0) -> dict:
    """The push of insertion_check with the plug off its line: a hand holds it OFF_LINE to the side
    `side_deg`, its tip leaning further that way, and turned by as much about its axis. The hand
    gives on springs; without lead-ins the plug stops on the receptacle's face."""
    spec = _pushing()
    add_hulls(spec, spec.worldbody, receptacle_hulls, "rec", 0.3, (0.8, 0.8, 0.8, 1))
    away, askew = OFF_LINE[0], math.radians(OFF_LINE[1])
    a = math.radians(side_deg)
    c, s = math.cos(a), math.sin(a)
    (mass, inertia), (k, k_wrist) = HAND, HAND_SPRINGS
    hand = spec.worldbody.add_body(name="hand", pos=[away * c, away * s, 0])
    _explicit(hand, mass, [inertia] * 3)
    slide, ball = mujoco.mjtJoint.mjJNT_SLIDE, mujoco.mjtJoint.mjJNT_BALL
    damping = 2 * math.sqrt(k * mass)
    hand.add_joint(name="x", type=slide, axis=[1, 0, 0], stiffness=k, damping=damping)
    hand.add_joint(name="y", type=slide, axis=[0, 1, 0], stiffness=k, damping=damping)
    hand.add_joint(name="slide", type=slide, axis=[0, 0, 1])
    turn = np.array([-s, c, 1.0]) * askew  # the tip leans towards the side, and the plug is turned
    quat = np.zeros(4)
    mujoco.mju_axisAngle2Quat(quat, turn / np.linalg.norm(turn), float(np.linalg.norm(turn)))
    b = hand.add_body(name="plug", pos=[0, 0, 0], quat=list(quat))
    b.add_joint(name="wrist", type=ball, stiffness=k_wrist, damping=2 * math.sqrt(k_wrist * inertia))
    _explicit(b, max(plug.mass, 1e-3), [inertia] * 3)
    add_hulls(spec, b, plug.hulls, "plug", 0.3)
    _pusher(spec, "slide", 2000.0, damping, 5.0)
    model = spec.compile()
    data = mujoco.MjData(model)
    reached = _push(model, data, "slide", depth, seconds)
    return {
        "side": side_deg,
        "depth_reached_mm": round(reached * 1e3, 3),
        "fraction": round(reached / depth, 3),
        "passed": bool(reached / depth >= 0.95),
    }


def extraction_check(plug, receptacle_hulls, force: float, seconds: float = 5.0) -> dict:
    """Pull a fully inserted plug out of its receptacle with a force rising to the drawn one in the
    given seconds; the slide
    out carries the receptacle's extraction force as joint friction (MuJoCo frictionloss): the plug
    must stay in until the pull reaches it, and break free (10 mm/s) once it does (docs/physics.md)."""
    rate = force / seconds
    spec = mujoco.MjSpec()
    spec.option.timestep = 1e-4
    spec.option.gravity = [0, 0, 0]
    add_hulls(spec, spec.worldbody, receptacle_hulls, "rec", 0.3, (0.8, 0.8, 0.8, 1))
    b = spec.worldbody.add_body(name="plug", pos=[0, 0, 0])
    j = b.add_joint(name="slide", type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0, 0, 1])
    j.frictionloss = force
    # a stiff, nearly hard friction constraint: MuJoCo's default one lets the plug creep out under
    # a fraction of the force (docs/physics.md)
    j.solref_friction = [2e-4, 1.0]
    j.solimp_friction = [0.9999, 0.9999, 0.001, 0.5, 2.0]
    b.explicitinertial = True
    b.ipos = [0, 0, 0]
    b.iquat = [1, 0, 0, 0]
    b.mass = max(plug.mass, 1e-3)
    b.inertia = list(np.maximum(plug.inertia, 1e-9))
    add_hulls(spec, b, plug.hulls, "plug", 0.3)
    act = spec.add_actuator(name="pull", target="slide", trntype=mujoco.mjtTrn.mjTRN_JOINT)
    act.gaintype = mujoco.mjtGain.mjGAIN_FIXED
    act.gainprm[0] = 1.0  # a force, in N, along +z: out of the receptacle is -z
    model = spec.compile()
    data = mujoco.MjData(model)
    q = model.joint("slide").qposadr[0]
    data.qpos[q] = -0.0003  # in, 0.3 mm short of the stop: no contact force to start with
    released = None
    for i in range(int(1.5 * force / rate / model.opt.timestep)):
        pull = rate * i * model.opt.timestep
        data.ctrl[0] = -pull
        mujoco.mj_step(model, data)
        if data.qvel[q] < -0.01:  # breaks free: out at 10 mm/s
            released = pull
            break
    error = None if released is None else released / force - 1
    return {
        "force_n": round(force, 3),
        "released_at_n": None if released is None else round(released, 3),
        "error": None if error is None else round(error, 4),
        "passed": error is not None and abs(error) <= 0.05,
    }


def _moving_parts(spec, body, plug, prefix: str = "") -> dict:
    """The plug's moving parts as child bodies on their own joints (axis, anchor, limits, spring,
    damping, dry friction as read from the file); {kind: (joint name, MovingJoint)}."""
    names = {}
    for m in plug.moving:
        c = body.add_body(name=prefix + m.body.name.lower(), pos=[0, 0, 0])
        kind = mujoco.mjtJoint.mjJNT_HINGE if m.kind == "revolute" else mujoco.mjtJoint.mjJNT_SLIDE
        j = c.add_joint(
            name=f"{c.name}_joint",
            type=kind,
            axis=list(m.axis),
            pos=list(m.anchor),
            stiffness=m.stiffness,
            damping=m.damping,
            # a latch arm weighs a few tens of milligrams: an armature keeps it from chattering under
            # stiff contacts (MuJoCo, 0.1 ms steps); it changes no static equilibrium
            armature=1e-8 if m.kind == "revolute" and m.stiffness > 0 else 0.0,
        )
        j.frictionloss = m.friction
        if m.limits is not None:
            j.limited = mujoco.mjtLimited.mjLIMITED_TRUE
            # MjSpec reads a hinge's range in degrees (its compiler's default)
            j.range = [math.degrees(x) for x in m.limits] if m.kind == "revolute" else list(m.limits)
            j.solref_limit = [5e-4, 1.0]
            j.solimp_limit = [0.95, 0.99, 1e-4, 0.5, 2.0]
        names.setdefault(m.kind, (j.name, m))
        _explicit(c, m.body.mass, m.body.inertia)
        add_hulls(spec, c, m.body.mate_hulls, c.name, 0.15)
    return names


def bayonet_check(plug, receptacle_hulls, torque: float = 0.05) -> dict:
    """Couple an articulated bayonet plug (ST, BNC) by its nut or sleeve: push, turn a quarter turn,
    let go; pull; then push, turn back and pull it off. A plug with no sprung ferrule (BNC) is held by
    its slots alone; the spring is checked only where there is one.

    The plug's body sits on a slide along the mate frame's axis (its key in the keyway keeps it from
    turning); its nut and ferrule are read from the file. The nut is turned by a hand (a speed servo,
    1 turn/s, its torque capped) while 20 N pushes the body in. Let go, the ferrule's spring pushes the
    plug back until the studs sit in the nut's notches: it must then be coupled within 0.2 mm of the
    mated position, the nut turned by its bayonet's angle within 10°, the spring within 10 % of the
    force drawn for it; pulled with 20 N, it must stay within 0.5 mm; pushed, turned back and pulled,
    it must come off."""
    spec = mujoco.MjSpec()
    spec.option.timestep = 1e-4
    spec.option.gravity = [0, 0, 0]
    spec.option.cone = mujoco.mjtCone.mjCONE_ELLIPTIC
    spec.option.impratio = 10
    spec.default.geom.solref = [5e-4, 1.0]
    spec.default.geom.solimp = [0.95, 0.99, 1e-4, 0.5, 2.0]
    add_hulls(spec, spec.worldbody, receptacle_hulls, "rec", 0.15, (0.8, 0.8, 0.8, 1))
    nut = next(m for m in plug.moving if m.kind == "revolute")
    turn = math.radians(float(nut.attrs.get("filaire:bayonetTurn", 90.0)))
    front = max(p[:, 2].max() for p in nut.body.mate_hulls)
    start = -(front + 0.001)  # the nut's front 1 mm short of the studs' way in
    b = spec.worldbody.add_body(name="plug", pos=[0, 0, 0])
    sj = b.add_joint(name="slide", type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0, 0, 1], damping=0.5)
    sj.limited = mujoco.mjtLimited.mjLIMITED_TRUE
    sj.range = [start - 0.05, 0.005]
    _explicit(b, plug.mass, plug.inertia)
    add_hulls(spec, b, plug.mate_hulls, "plug", 0.15)
    names = _moving_parts(spec, b, plug)
    act = spec.add_actuator(name="turn", target=names["revolute"][0], trntype=mujoco.mjtTrn.mjTRN_JOINT)
    act.gaintype = mujoco.mjtGain.mjGAIN_FIXED
    act.gainprm[0] = 1.0
    model = spec.compile()
    data = mujoco.MjData(model)
    q = model.joint("slide").qposadr[0]
    nq = model.joint(names["revolute"][0]).qposadr[0]
    nv = model.joint(names["revolute"][0]).dofadr[0]
    fer = names["prismatic"][1] if "prismatic" in names else None
    fq = model.joint(names["prismatic"][0]).qposadr[0] if fer is not None else None
    body = model.body("plug").id
    data.qpos[q] = start
    kv = 0.3 * model.body_inertia[model.body(nut.body.name.lower()).id][2] / model.opt.timestep
    ki = kv / 0.01

    def phase(seconds, force, target=None):
        integ = 0.0
        t0 = data.time
        for _ in range(int(seconds / model.opt.timestep)):
            data.xfrc_applied[body] = [0, 0, force(data.time - t0), 0, 0, 0]
            if target is None:
                data.ctrl[0] = 0.0
            else:  # turn toward the target angle at 1 turn/s, the torque capped
                gap = target - data.qpos[nq]
                w = math.copysign(2 * math.pi, gap) if abs(gap) > math.radians(1.0) else 0.0
                err = w - data.qvel[nv]
                integ = float(np.clip(integ + ki * err * model.opt.timestep, -torque, torque))
                data.ctrl[0] = float(np.clip(kv * err + integ, -torque, torque))
            mujoco.mj_step(model, data)
            if not np.isfinite(data.qpos).all():
                return

    phase(0.6, lambda t: min(20.0, 40.0 * t))  # pushed in, the studs down the entries
    phase(0.8, lambda t: 20.0, turn)  # the quarter turn
    phase(0.6, lambda t: max(0.0, 20.0 - 66.0 * t))  # let go: the studs into the notches
    spring = float(-fer.stiffness * data.qpos[fq]) if fer is not None else None
    coupled = (float(data.qpos[q]), float(data.qpos[nq]), spring)
    phase(0.8, lambda t: -min(20.0, 40.0 * t))  # pulled
    pulled = float(data.qpos[q])
    phase(0.4, lambda t: min(20.0, 40.0 * t))  # pushed again, out of the notches
    phase(0.8, lambda t: 20.0, 0.0)  # turned back
    phase(0.8, lambda t: -5.0, 0.0)  # pulled off
    off = float(data.qpos[q])
    finite = _finite(data)
    drawn = float(fer.attrs.get("filaire:springForceMated", 0.0)) if fer is not None else None
    error = coupled[2] / drawn - 1 if drawn else None
    ok = (
        abs(coupled[0]) < 2e-4
        and abs(coupled[1] - turn) < math.radians(10.0)
        and (fer is None or (error is not None and abs(error) <= 0.10))
        and pulled > -5e-4
        and off < start / 2
        and finite
    )
    return {
        "coupled_at_mm": round(coupled[0] * 1e3, 3),
        "nut_turned_deg": round(math.degrees(coupled[1]), 1),
        "spring_force_n": None if coupled[2] is None else round(coupled[2], 3),
        "drawn_force_n": None if drawn is None else round(drawn, 3),
        "error": None if error is None else round(error, 4),
        "pulled_20n_at_mm": round(pulled * 1e3, 3),
        "off": bool(off < start / 2),
        "finite": finite,
        "passed": bool(ok),
    }


def push_pull_check(plug, receptacle) -> dict:
    """An articulated push-pull plug (SC) and a receptacle with latch arms of its own.

    The plug's inner housing sits on a free slide along the mate frame's axis; its grip and ferrule,
    and the receptacle's latch arms, are read from the files. Pushed in by the grip (a force rising to
    20 N), let go in 0.3 s: the ferrule's spring pushes the plug back until the arms' hooks hold it,
    latched within 0.2 mm of the mated position, its spring within 10 % of the force drawn for it.
    Pulled by the housing (the cable) with up to 20 N, it must stay (within 0.5 mm); pulled by the grip
    with up to 15 N, it must come out. The spring's tolerance is 10 %, not 5: the plug settles a few
    hundredths of a millimetre back on the hooks' undercut catches, and the contacts are compliant."""
    spec = mujoco.MjSpec()
    spec.option.timestep = 1e-4
    spec.option.gravity = [0, 0, 0]
    spec.option.cone = mujoco.mjtCone.mjCONE_ELLIPTIC
    spec.option.impratio = 10
    spec.default.geom.solref = [5e-4, 1.0]
    spec.default.geom.solimp = [0.95, 0.99, 1e-4, 0.5, 2.0]
    add_hulls(spec, spec.worldbody, receptacle["hulls"], "rec", 0.2, (0.8, 0.8, 0.8, 1))
    _moving_parts(spec, spec.worldbody, replace(plug, moving=receptacle["moving"]), prefix="rec_")  # the arms
    start = -0.010
    b = spec.worldbody.add_body(name="plug", pos=[0, 0, 0])
    sj = b.add_joint(name="slide", type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0, 0, 1], damping=0.5)
    sj.limited = mujoco.mjtLimited.mjLIMITED_TRUE
    sj.range = [start - 0.2, 0.005]
    _explicit(b, plug.mass, plug.inertia)
    add_hulls(spec, b, plug.mate_hulls, "plug", 0.2)
    _moving_parts(spec, b, plug)
    model = spec.compile()
    data = mujoco.MjData(model)
    q = model.joint("slide").qposadr[0]
    springs = [m for m in plug.moving if m.kind == "prismatic" and m.stiffness > 0]
    fer = springs[0]
    fq = model.joint(f"{fer.body.name.lower()}_joint").qposadr[0]
    grip = model.body(
        next(m.body.name.lower() for m in plug.moving if m.stiffness == 0 and m.kind == "prismatic")
    ).id
    body = model.body("plug").id
    data.qpos[q] = start
    phases = (
        ("in", 1.2, lambda t: min(20.0, 40.0 * t), grip),
        ("let go", 0.6, lambda t: max(0.0, 20.0 - 66.0 * t), grip),
        ("pulled", 1.0, lambda t: -min(20.0, 40.0 * t), body),
        ("grip pulled", 1.2, lambda t: -min(15.0, 20.0 * t), grip),
    )
    out = {}
    for name, seconds, force, where in phases:
        t0 = data.time
        for _ in range(int(seconds / model.opt.timestep)):
            data.xfrc_applied[:] = 0
            data.xfrc_applied[where] = [0, 0, force(data.time - t0), 0, 0, 0]
            mujoco.mj_step(model, data)
            if not np.isfinite(data.qpos).all():
                break
        out[name] = (float(data.qpos[q]), float(-fer.stiffness * data.qpos[fq]))
    drawn = float(fer.attrs.get("filaire:springForceMated", 0.0))
    latched = abs(out["let go"][0]) < 2e-4
    error = out["let go"][1] / drawn - 1 if drawn else None
    held = out["pulled"][0] > -5e-4
    released = out["grip pulled"][0] < start / 2
    finite = _finite(data)
    ok = latched and held and released and finite and error is not None and abs(error) <= 0.10
    return {
        "arms": len(receptacle["moving"]),
        "latched_at_mm": round(out["let go"][0] * 1e3, 3),
        "spring_force_n": round(out["let go"][1], 3),
        "drawn_force_n": round(drawn, 3),
        "error": None if error is None else round(error, 4),
        "pulled_20n_at_mm": round(out["pulled"][0] * 1e3, 3),
        "released": bool(released),
        "finite": finite,
        "passed": bool(ok),
    }


def latch_check(
    plug, receptacle_hulls, press: float = 0.03, pull: float = 20.0, press_button: float = 5.0
) -> dict:
    """Latch an articulated plug (LC, RJ45, SATA, DisplayPort) into its receptacle, pull it, then press
    its latch and pull. A plug with a release button (DisplayPort) is released by pressing the button
    with `press_button` N, which presses its latch arms; the others by a torque on the latch.

    A plug with no sprung ferrule (RJ45) has nothing pushing it back: it is latched where a pull of
    2 N draws it back to, the latch's shoulder against the recess's edge; it must then hold `pull` N.

    The plug's body sits on a free slide along the mate frame's axis; its latch and ferrule are read
    from the file. Pushed in (a force rising to 15 N), it is let go: the ferrule's spring pushes it
    back until the latch's lug holds it. It must then be latched at the mated position (within
    0.2 mm), its spring within 5 % of the force drawn for it; pulled with up to 20 N without the
    latch pressed, it must stay (within 0.5 mm); with the latch pressed (a torque of `press` N m on
    its hinge) and 3 N, it must come out."""
    spec = mujoco.MjSpec()
    spec.option.timestep = 1e-4
    spec.option.gravity = [0, 0, 0]
    spec.option.cone = mujoco.mjtCone.mjCONE_ELLIPTIC
    spec.option.impratio = 10
    spec.default.geom.solref = [5e-4, 1.0]
    spec.default.geom.solimp = [0.95, 0.99, 1e-4, 0.5, 2.0]
    add_hulls(spec, spec.worldbody, receptacle_hulls, "rec", 0.2, (0.8, 0.8, 0.8, 1))
    front = max(p[:, 2].max() for p in plug.mate_hulls)
    start = -(front + 0.0015)  # the housing's front 1.5 mm short of the receptacle
    b = spec.worldbody.add_body(name="plug", pos=[0, 0, 0])
    sj = b.add_joint(name="slide", type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0, 0, 1], damping=0.5)
    sj.limited = mujoco.mjtLimited.mjLIMITED_TRUE
    sj.range = [start - 0.03, 0.005]
    _explicit(b, plug.mass, plug.inertia)
    add_hulls(spec, b, plug.mate_hulls, "plug", 0.2)
    names = _moving_parts(spec, b, plug)
    button = next((m for m in plug.moving if m.body.name == "Button"), None)
    target = f"{button.body.name.lower()}_joint" if button is not None else names["revolute"][0]
    act = spec.add_actuator(name="press", target=target, trntype=mujoco.mjtTrn.mjTRN_JOINT)
    act.gaintype = mujoco.mjtGain.mjGAIN_FIXED
    act.gainprm[0] = 1.0
    model = spec.compile()
    data = mujoco.MjData(model)
    q = model.joint("slide").qposadr[0]
    fer = next((m for m in plug.moving if m.body.name == "Ferrule"), None)
    fq = model.joint("ferrule_joint").qposadr[0] if fer is not None else None
    body = model.body("plug").id
    data.qpos[q] = start
    phases = (
        ("in", 1.2, lambda t: min(15.0, 30.0 * t), 0.0),
        ("let go", 0.6, lambda t: max(0.0, 15.0 - 50.0 * t), 0.0),  # a hand lets go in 0.3 s
        ("seated", 0.5, lambda t: -min(2.0, 20.0 * t), 0.0),  # no spring: drawn back to its shoulder
        ("pulled", 1.0 + pull / 40.0, lambda t: -min(pull, 40.0 * t), 0.0),
        ("pressed", 1.0, lambda t: -3.0, -(press_button if button is not None else press)),
    )
    out = {}
    for name, seconds, force, torque in phases:
        t0 = data.time
        for _ in range(int(seconds / model.opt.timestep)):
            data.xfrc_applied[body] = [0, 0, force(data.time - t0), 0, 0, 0]
            data.ctrl[0] = torque
            mujoco.mj_step(model, data)
            if not np.isfinite(data.qpos).all():
                break
        spring = float(-fer.stiffness * data.qpos[fq]) if fer is not None else None
        out[name] = (float(data.qpos[q]), spring)
    drawn = float(fer.attrs.get("filaire:springForceMated", 0.0)) if fer is not None else None
    at = out["let go"][0] if fer is not None else out["seated"][0]  # no spring: where 2 N draws it
    latched = abs(at) < 2e-4
    error = out["let go"][1] / drawn - 1 if drawn else None
    held = out["pulled"][0] > -5e-4
    released = out["pressed"][0] < start / 2
    finite = _finite(data)
    return {
        "latched_at_mm": round(at * 1e3, 3),
        "spring_force_n": None if out["let go"][1] is None else round(out["let go"][1], 3),
        "drawn_force_n": None if drawn is None else round(drawn, 3),
        "error": None if error is None else round(error, 4),
        "pull_n": pull,
        "pulled_20n_at_mm": round(out["pulled"][0] * 1e3, 3),
        "released": bool(released),
        "finite": finite,
        "passed": bool(
            latched
            and held
            and released
            and finite
            and (fer is None or (error is not None and abs(error) <= 0.05))
        ),
    }


# ------------------------------------------------------------------ play

HANGING = 0.15  # m of cable whose weight a plugged connector carries, at the back of the plug
REAR = 0.02  # m behind the mate frame, where that weight (and the plug's own) is applied
PLAY_MARGIN = 1.5  # times the tilt the clearance allows: soft contacts give a little more


def play_check(plug, receptacle_hulls, clearance: float, load: float, seconds: float = 1.0) -> dict:
    """How far a latched plug tilts in its receptacle when nothing holds it, as a jack in a wall
    with a cable hanging from it. The plug starts seated (its mate frame on the receptacle's), on a
    free joint, the mating axis horizontal and the plug's top (mate +Y) up; its moving parts are on
    their joints. A downward force of `load` N (its own weight and HANGING of its cable) pulls REAR
    behind the mate frame for `seconds`. A rigid plug in a cavity `clearance` wider than it on
    each side turns at most by about 2 clearance / L, L the length it is in (its housing's front);
    it must turn no more than PLAY_MARGIN times that, and stay in."""
    spec = mujoco.MjSpec()
    spec.option.timestep = 1e-4
    spec.option.gravity = [0, 0, 0]  # the load stands for the weights; it is applied at REAR
    spec.option.cone = mujoco.mjtCone.mjCONE_ELLIPTIC
    spec.option.impratio = 10
    spec.default.geom.solref = [5e-4, 1.0]
    spec.default.geom.solimp = [0.95, 0.99, 1e-4, 0.5, 2.0]
    add_hulls(spec, spec.worldbody, receptacle_hulls, "rec", 0.2, (0.8, 0.8, 0.8, 1))
    b = spec.worldbody.add_body(name="plug", pos=[0, 0, 0])
    b.add_freejoint(name="free")
    _explicit(b, plug.mass, plug.inertia)
    add_hulls(spec, b, plug.mate_hulls, "plug", 0.2)
    _moving_parts(spec, b, plug)
    model = spec.compile()
    data = mujoco.MjData(model)
    body = model.body("plug").id
    mujoco.mj_forward(model, data)
    rear = np.array([0.0, 0.0, -REAR])
    f = np.array([0.0, -load, 0.0])
    for _ in range(int(seconds / model.opt.timestep)):
        R = data.xmat[body].reshape(3, 3)
        at = data.xpos[body] + R @ rear
        data.xfrc_applied[body, :3] = f
        data.xfrc_applied[body, 3:] = np.cross(at - data.xipos[body], f)
        mujoco.mj_step(model, data)
        if not np.isfinite(data.qpos).all():
            break
    finite = _finite(data)
    R = data.xmat[body].reshape(3, 3)
    tilt = math.degrees(math.acos(max(-1.0, min(1.0, float(R[2, 2]))))) if finite else float("nan")
    drop = float(-(data.xpos[body] + R @ rear)[1]) if finite else float("nan")
    out = float(-data.xpos[body][2]) if finite else float("nan")
    length = max(p[:, 2].max() for p in plug.mate_hulls)
    allowed = math.degrees(2 * clearance / length) * PLAY_MARGIN
    return {
        "load_n": round(load, 4),
        "tilt_deg": round(tilt, 3),
        "allowed_deg": round(allowed, 3),
        "rear_drop_mm": round(drop * 1e3, 3),
        "out_mm": round(out * 1e3, 3),
        "finite": finite,
        "passed": bool(finite and tilt <= allowed and out < 5e-4),
    }


# the cavity around a latched plug's housing, each side: the bore the play check expects
CLEARANCE = {"rj45": rj45.GAP, "sata": sata.GAP, "dp": dp.GAP, "lc": lc.BORE - lc.HW}


def _play(key, plug, hulls, clearance, cable, log) -> dict:
    p = play_check(plug, hulls, clearance, _hanging_load(cable, plug))
    log(
        f"play      {key:<20} {_word(p)}  tilted {p['tilt_deg']}° (allowed {p['allowed_deg']}°) "
        f"under {p['load_n']} N, rear dropped {p['rear_drop_mm']} mm, out {p['out_mm']} mm"
    )
    return p


def _hanging_load(cable, plug) -> float:
    """The plug's weight and that of HANGING of its cable, N."""
    pos = [s.position for s in cable.segments]
    length = sum(float(np.linalg.norm(b - a)) for a, b in zip(pos[:-1], pos[1:], strict=True)) or 1.0
    per_m = sum(s.mass for s in cable.segments) / length
    return G * (plug.mass + sum(m.body.mass for m in plug.moving) + per_m * HANGING)


def screw_check(plug, receptacle_hulls, torque: float = 0.05, seconds: float = 6.0) -> dict:
    """Screw an articulated plug (FC) onto its receptacle and off again, by its nut alone.

    The plug's body sits on a slide along the mate frame's axis (it cannot turn: its key is in the
    receptacle's keyway), whose end is the mated position; its moving parts are read from the file
    (the nut on its revolute joint, the ferrule on its sprung prismatic joint). A hand turns the nut:
    a speed servo (1.5 turn/s, 0.25 turn/s over the last 0.3 mm) whose torque is capped, while 1 N
    pushes the body in; then the same torque the other way while 1 N pulls it out. The plug must seat,
    the ferrule's spring must give the force drawn for it (within 5 %), and the plug must come off."""
    spec = mujoco.MjSpec()
    spec.option.timestep = 1e-4
    spec.option.gravity = [0, 0, 0]
    spec.option.cone = mujoco.mjtCone.mjCONE_ELLIPTIC
    spec.option.impratio = 10
    # stiff contacts: with MuJoCo's default (a 20 ms time constant) a 1 N push forces the threads
    # through each other
    spec.default.geom.solref = [5e-4, 1.0]
    spec.default.geom.solimp = [0.95, 0.99, 1e-4, 0.5, 2.0]
    add_hulls(spec, spec.worldbody, receptacle_hulls, "rec", 0.15, (0.8, 0.8, 0.8, 1))
    nut = next(m for m in plug.moving if m.kind == "revolute")
    thread_end = max(p[:, 2].max() for p in nut.body.mate_hulls)
    start = -(thread_end + 0.0005)  # the nut's thread 0.5 mm short of the receptacle's
    b = spec.worldbody.add_body(name="plug", pos=[0, 0, 0])
    sj = b.add_joint(name="slide", type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0, 0, 1], damping=0.5)
    sj.limited = mujoco.mjtLimited.mjLIMITED_TRUE
    sj.range = [start - 0.02, 0.0]  # the mated position ends the slide
    sj.solref_limit = [5e-4, 1.0]
    sj.solimp_limit = [0.95, 0.99, 1e-4, 0.5, 2.0]
    _explicit(b, plug.mass, plug.inertia)
    add_hulls(spec, b, plug.mate_hulls, "plug", 0.15)
    names = _moving_parts(spec, b, plug)
    act = spec.add_actuator(name="turn", target=names["revolute"][0], trntype=mujoco.mjtTrn.mjTRN_JOINT)
    act.gaintype = mujoco.mjtGain.mjGAIN_FIXED
    act.gainprm[0] = 1.0
    model = spec.compile()
    data = mujoco.MjData(model)
    q = model.joint("slide").qposadr[0]
    nq = model.joint(names["revolute"][0]).qposadr[0]
    nv = model.joint(names["revolute"][0]).dofadr[0]
    fq = model.joint(names["prismatic"][0]).qposadr[0]
    body = model.body("plug").id
    data.qpos[q] = start
    # the hand: a speed servo, stable below I / dt, its torque built up over about 10 ms of lag
    kv = 0.3 * model.body_inertia[model.body(nut.body.name.lower()).id][2] / model.opt.timestep
    ki = kv / 0.01
    out = {}
    for phase, sign, push, limit in (("on", 1, 1.0, seconds), ("off", -1, -1.0, seconds)):
        integ = 0.0
        for _ in range(int(limit / model.opt.timestep)):
            near = sign > 0 and data.qpos[q] > -0.0003
            w = 2 * math.pi * (0.25 if near else 1.5)
            err = sign * w - data.qvel[nv]
            integ = float(np.clip(integ + ki * err * model.opt.timestep, -torque, torque))
            data.ctrl[0] = float(np.clip(kv * err + integ, -torque, torque))
            data.xfrc_applied[body] = [0, 0, push, 0, 0, 0]
            mujoco.mj_step(model, data)
            if not np.isfinite(data.qpos).all():
                break
            if sign < 0 and data.qpos[q] < start - 0.001:
                break  # off: the nut has left the thread
        out[phase] = (
            float(data.qpos[q]),
            float(data.qpos[nq] / (2 * math.pi)),
            float(-names["prismatic"][1].stiffness * data.qpos[fq]),
        )
    drawn = float(names["prismatic"][1].attrs.get("filaire:springForceMated", 0.0))
    seated = out["on"][0] > -5e-5
    error = out["on"][2] / drawn - 1 if drawn else None
    came_off = bool(out["off"][0] < start)
    return {
        "turns_on": round(out["on"][1], 2),
        "seated": bool(seated),
        "spring_force_n": round(out["on"][2], 3),
        "drawn_force_n": round(drawn, 3),
        "error": None if error is None else round(error, 4),
        "came_off": came_off,
        "finite": _finite(data),
        "passed": bool(seated and came_off and error is not None and abs(error) <= 0.05 and _finite(data)),
    }


def _explicit(body, mass: float, inertia) -> None:
    body.explicitinertial = True
    body.ipos = [0, 0, 0]
    body.iquat = [1, 0, 0, 0]
    body.mass = max(mass, 1e-4)
    body.inertia = list(np.maximum(np.asarray(inertia, float), 1e-10))


def twist_lock_check(
    plug, receptacle_hulls, depth: float, twist_deg: float, turn: bool = True, phase: float = 0.6
) -> dict:
    """A bayonet: push the plug fully in, turn it by the twist (or not, turn=False), then pull it
    back with the same 5 N. Locked when it stays in; without the turn it must come out."""
    spec = mujoco.MjSpec()
    spec.option.timestep = 1e-4
    spec.option.gravity = [0, 0, 0]
    add_hulls(spec, spec.worldbody, receptacle_hulls, "rec", 0.3, (0.8, 0.8, 0.8, 1))
    start = -(depth + 0.002)
    b = spec.worldbody.add_body(name="plug", pos=[0, 0, 0])
    b.add_joint(name="slide", type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0, 0, 1], damping=2.0)
    b.add_joint(name="turn", type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 0, 1], damping=0.002)
    b.explicitinertial = True
    b.ipos = [0, 0, 0]
    b.iquat = [1, 0, 0, 0]
    b.mass = max(plug.mass, 1e-3)
    b.inertia = list(np.maximum(plug.inertia, 1e-9))
    add_hulls(spec, b, plug.hulls, "plug", 0.3)
    for name, joint, kp, limit in (("push", "slide", 2000.0, 5.0), ("twist", "turn", 0.5, 0.05)):
        act = spec.add_actuator(name=name, target=joint, trntype=mujoco.mjtTrn.mjTRN_JOINT)
        act.gaintype = mujoco.mjtGain.mjGAIN_FIXED
        act.biastype = mujoco.mjtBias.mjBIAS_AFFINE
        act.gainprm[0] = kp
        act.biasprm[1] = -kp
        act.forcelimited = True
        act.forcerange = [-limit, limit]
    model = spec.compile()
    data = mujoco.MjData(model)
    qs, qt = model.joint("slide").qposadr[0], model.joint("turn").qposadr[0]
    data.qpos[qs] = start
    n = int(phase / model.opt.timestep)
    twist = math.radians(twist_deg) if turn else 0.0
    for i in range(3 * n):
        k, f = divmod(i, n)
        ramp = min(1.0, 1.25 * f / n)
        if k == 0:  # push in
            data.ctrl[:] = [start + (0.0005 - start) * ramp, 0.0]
        elif k == 1:  # turn
            data.ctrl[:] = [0.0005, twist * ramp]
        else:  # pull back
            data.ctrl[:] = [0.0005 + (start - 0.0005) * ramp, twist]
        mujoco.mj_step(model, data)
        if i == 2 * n - 1:
            turned = float(data.qpos[qt])
    remaining = float(data.qpos[qs] - start - 0.002) / depth
    return {
        "turned_deg": round(math.degrees(turned), 1),
        "remaining": round(remaining, 3),
        "locked": remaining >= 0.9,
    }


def twist_lock_suite(plug, receptacle_hulls, depth: float, twist_deg: float) -> dict:
    turned = twist_lock_check(plug, receptacle_hulls, depth, twist_deg)
    straight = twist_lock_check(plug, receptacle_hulls, depth, twist_deg, turn=False)
    ok = turned["locked"] and turned["turned_deg"] >= 0.9 * twist_deg and not straight["locked"]
    return {"twist_deg": twist_deg, "turned": turned, "not_turned": straight, "passed": ok}


def insertion_suite(plug, receptacle_hulls, depth: float, keying: str) -> dict:
    expected = EXPECTED[keying]
    trials = []
    for angle in (0, 90, 180):
        r = insertion_check(plug, receptacle_hulls, depth, angle)
        r["should_enter"] = angle in expected
        r["entered"] = r["fraction"] >= 0.95
        r["passed"] = r["entered"] == r["should_enter"] and (r["entered"] or r["fraction"] < 0.6)
        trials.append(r)
    return {
        "keying": keying,
        "depth_mm": round(depth * 1e3, 3),
        "trials": trials,
        "passed": all(t["passed"] for t in trials),
    }


# ------------------------------------------------------------------ folder


def _word(r: dict) -> str:
    return "pass" if r["passed"] else "FAIL"


def run_folder(
    folder: str | Path,
    cables: int = 2,
    seconds: float = 3.0,
    out: str | Path | None = None,
    verbose: bool = True,
    max_links: int | None = 60,
) -> dict:
    folder = Path(folder)
    usd = next(folder.glob("filaire_*.usdc"))
    stage = Usd.Stage.Open(str(usd))
    paths = cable_paths(stage)
    report: dict = {"file": usd.name, "drop": [], "stiffness": None, "insertion": {}}

    def log(text):
        if verbose:
            print(text, flush=True)

    for p in paths[:cables]:
        r = drop_check(read_cable(stage, p), seconds, max_links)
        report["drop"].append(r)
        log(
            f"drop      {r['cable']:<20} {_word(r)}  speed {r['max_speed_end']} m/s, "
            f"penetration {r['max_ground_penetration_mm']} mm  [{r['ends']['a']} / {r['ends']['b']}]"
        )

    r = stiffness_check(read_cable(stage, paths[0]))
    if "extension_mm" in r:
        log(
            f"coil      {r['cable']:<20} {_word(r)}  extension {r['extension_mm']} mm, "
            f"theory {r['spring_theory_mm']} mm ({r['error']:+.1%})"
        )
    else:
        log(
            f"sag       {r['cable']:<20} {_word(r)}  tip {r['tip_deflection_mm']} mm, "
            f"beam {r['beam_theory_mm']} mm ({r['error']:+.1%})"
        )
    report["stiffness"] = r

    sockets_file = folder / "sockets.usdc"
    sockets = read_sockets(sockets_file) if sockets_file.exists() else {}
    variants = end_options(stage, paths[0], "a") + end_options(stage, paths[0], "b")
    for key, sock in sockets.items():
        plug_variant = f"{key}_plug"
        side = "a" if plug_variant in end_options(stage, paths[0], "a") else "b"
        if plug_variant not in variants:
            continue
        cab = read_cable(stage, paths[0], {side: plug_variant})
        plug = replace(cab.ends[side][0], hulls=cab.ends[side][0].mate_hulls)  # placed by the MateFrames
        if sock["attrs"].get("filaire:articulated") == "st":  # bayonet nut (st.py): no push-in test
            plug.moving = cab.ends[side][0].moving
            s = bayonet_check(plug, sock["hulls"])
            report["insertion"][key] = {"bayonet": s}
            log(
                f"bayonet   {key:<20} {_word(s)}  coupled at {s['coupled_at_mm']} mm, nut turned "
                f"{s['nut_turned_deg']}°, spring {s['spring_force_n']} N (drawn {s['drawn_force_n']} N, "
                f"{s['error']:+.1%}), held at 20 N ({s['pulled_20n_at_mm']} mm), off: {s['off']}"
            )
            continue
        if sock["attrs"].get("filaire:articulated") == "sc":  # push-pull (sc.py): no push-in test
            plug.moving = cab.ends[side][0].moving
            s = push_pull_check(plug, sock)
            report["insertion"][key] = {"push_pull": s}
            log(
                f"push-pull {key:<20} {_word(s)}  latched at {s['latched_at_mm']} mm by {s['arms']} arms, "
                f"spring {s['spring_force_n']} N (drawn {s['drawn_force_n']} N, {s['error']:+.1%}), "
                f"held at 20 N ({s['pulled_20n_at_mm']} mm), out by the grip: {s['released']}"
            )
            continue
        kind = sock["attrs"].get("filaire:articulated")
        if kind in ("rj45", "sata", "dp"):  # latched (rj45.py, sata.py, dp.py), at its strength
            plug.moving = cab.ends[side][0].moving
            strength = {"rj45": rj45.LATCHED_MIN, "sata": sata.LATCH_STRENGTH, "dp": dp.LATCHED_MIN}[kind]
            s = latch_check(plug, sock["hulls"], pull=strength)
            res = {"latch": s}
            log(
                f"latch     {key:<20} {_word(s)}  latched at {s['latched_at_mm']} mm, "
                f"held at {s['pull_n']:g} N ({s['pulled_20n_at_mm']} mm), "
                f"released when pressed: {s['released']}"
            )
            res["play"] = _play(key, plug, sock["hulls"], CLEARANCE[kind], cab, log)
            inline = f"{key}_inline"
            if inline in variants:  # the coupler, derived: the plug with its latch held, keyed
                s2 = "a" if inline in end_options(stage, paths[0], "a") else "b"
                rec = read_cable(stage, paths[0], {s2: inline}).ends[s2][0]
                rigid = replace(
                    plug, hulls=list(plug.hulls) + [h for m in plug.moving for h in m.body.mate_hulls]
                )
                depth = float(sock["attrs"]["filaire:insertionDepth"])
                keying = str(sock["attrs"]["filaire:keying"])
                res["inline"] = insertion_suite(rigid, rec.mate_hulls, depth, keying)
                fr = ", ".join(f"{t['angle']}°: {t['fraction']:.2f}" for t in res["inline"]["trials"])
                log(f"insertion {key + ' (inline)':<20} {_word(res['inline'])}  {keying}, depth reached {fr}")
            report["insertion"][key] = res
            continue
        if sock["attrs"].get("filaire:articulated") == "lc":  # latched (lc.py): no push-in test
            plug.moving = cab.ends[side][0].moving
            s = latch_check(plug, sock["hulls"])
            report["insertion"][key] = {"latch": s}
            log(
                f"latch     {key:<20} {_word(s)}  latched at {s['latched_at_mm']} mm, "
                f"spring {s['spring_force_n']} N (drawn {s['drawn_force_n']} N, {s['error']:+.1%}), "
                f"held at 20 N ({s['pulled_20n_at_mm']} mm), released when pressed: {s['released']}"
            )
            report["insertion"][key]["play"] = _play(key, plug, sock["hulls"], CLEARANCE["lc"], cab, log)
            continue
        if sock["attrs"].get("filaire:threadPitch"):  # screwed on by its nut (fc.py): no push-in test
            plug.moving = cab.ends[side][0].moving
            s = screw_check(plug, sock["hulls"])
            report["insertion"][key] = {"screw": s}
            log(
                f"screw     {key:<20} {_word(s)}  seated after {s['turns_on']} turns, "
                f"spring {s['spring_force_n']} N (drawn {s['drawn_force_n']} N, {s['error']:+.1%}), "
                f"unscrewed: {s['came_off']}"
            )
            continue
        depth = float(sock["attrs"]["filaire:insertionDepth"])
        keying = str(sock["attrs"]["filaire:keying"])
        moving = cab.ends[side][0].moving
        sleeve = next((m for m in moving if m.body.name == "Sleeve"), None)
        if sleeve is not None:  # an articulated bayonet sleeve (bnc.py): rigid for the keying and lock
            plug = replace(plug, hulls=list(plug.hulls) + list(sleeve.body.mate_hulls))
        res = {"panel": insertion_suite(plug, sock["hulls"], depth, keying)}
        off = [off_line_check(plug, sock["hulls"], depth, side) for side in (45.0, 225.0)]
        res["off_line"] = {"trials": off, "passed": all(t["passed"] for t in off)}
        fr = ", ".join(f"{t['fraction']:.2f}" for t in off)
        log(
            f"off line  {key:<20} {_word(res['off_line'])}  held {OFF_LINE[0] * 1e3:g} mm to a side and "
            f"{OFF_LINE[1]:g}° askew, depth reached {fr}"
        )
        inline = f"{key}_inline"
        if inline in variants:
            s2 = "a" if inline in end_options(stage, paths[0], "a") else "b"
            rec = read_cable(stage, paths[0], {s2: inline}).ends[s2][0]
            rec = replace(rec, hulls=rec.mate_hulls)
            res["inline"] = insertion_suite(plug, rec.hulls, depth, keying)
        twist = sock["attrs"].get("filaire:lockTwist")
        if twist:
            mounts = {"panel": sock["hulls"]}
            if "inline" in res:
                mounts["inline"] = rec.hulls
            for mount, hulls in mounts.items():
                t = twist_lock_suite(plug, hulls, depth, float(twist))
                res[f"lock_{mount}"] = t
                log(
                    f"lock      {key + ' (' + mount + ')':<20} {'pass' if t['passed'] else 'FAIL'}  "
                    f"turned {t['turned']['turned_deg']}°, pulled with 5 N: {t['turned']['remaining']:.2f} "
                    f"still in (not turned: {t['not_turned']['remaining']:.2f})"
                )
        if sleeve is not None:  # and the sleeve on its joint, turned by a hand, in each jack
            mounts = {"panel": sock["hulls"]}
            if "inline" in res:
                mounts["inline"] = rec.hulls
            for mount, hulls in mounts.items():
                art = replace(cab.ends[side][0], hulls=cab.ends[side][0].mate_hulls)
                art.moving = moving
                s = bayonet_check(art, hulls)
                res[f"bayonet_{mount}"] = s
                log(
                    f"bayonet   {key + ' (' + mount + ')':<20} {_word(s)}  "
                    f"coupled at {s['coupled_at_mm']} mm, sleeve turned {s['nut_turned_deg']}°, "
                    f"held at 20 N ({s['pulled_20n_at_mm']} mm), off: {s['off']}"
                )
        drawn = sock["attrs"].get("filaire:extractionForce")
        if drawn:
            e = extraction_check(plug, sock["hulls"], float(drawn))
            res["extraction"] = e
            log(
                f"extraction {key:<19} {'pass' if e['passed'] else 'FAIL'}  drawn {e['force_n']} N, "
                f"pulled out at {e['released_at_n']} N"
            )
        report["insertion"][key] = res
        for mount, suite in res.items():
            if mount.startswith(("lock", "bayonet")) or mount in ("extraction", "off_line"):
                continue
            fr = ", ".join(f"{t['angle']}°: {t['fraction']:.2f}" for t in suite["trials"])
            log(
                f"insertion {key + ' (' + mount + ')':<20} {'pass' if suite['passed'] else 'FAIL'}  "
                f"{keying}, depth reached {fr}"
            )

    report["passed"] = (
        all(r["passed"] for r in report["drop"])
        and report["stiffness"]["passed"]
        and all(s["passed"] for res in report["insertion"].values() for s in res.values())
    )
    out_dir = Path(out) if out else folder / "sim_test"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "sim_test.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    log(f"{'PASSED' if report['passed'] else 'FAILED'} — report in {out_dir / 'sim_test.json'}")
    return report
