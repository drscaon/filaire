"""Centre lines: how a cable lies on the ground.

Layouts (all in the ground plane, z set separately):

- straight: a straight line along +x;
- slack: a smooth random curve (heading = sum of a few sines along the
  length), its curvature kept below 1 / minimum bend radius and the curve
  kept free of self-crossings;
- coil: a flat coil, as a cable coiled by hand on the floor: three loops, wider
  ones on a long cable, tighter on a short one down to the cable's bending
  radius, with the inner plug inside the loops and the outer one clear of them.
  Not for wide flat cables, which it would bend edgewise (generator.coils), nor
  for a cable too short for a loop and a half (generator.shortest_coil).

Each function returns points sampled densely along the curve (arc length
spacing `step`), starting at the origin.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np
from shapely.geometry import LineString

LAYOUTS = ("straight", "slack", "coil")


def _resample(points: np.ndarray, step: float) -> np.ndarray:
    d = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    n = max(2, int(math.ceil(d[-1] / step)) + 1)
    s = np.linspace(0.0, d[-1], n)
    return np.c_[np.interp(s, d, points[:, 0]), np.interp(s, d, points[:, 1])]


def straight(length: float, step: float) -> np.ndarray:
    n = max(2, int(math.ceil(length / step)) + 1)
    return np.c_[np.linspace(0.0, length, n), np.zeros(n)]


def slack(length: float, step: float, rng: np.random.Generator, min_radius: float) -> np.ndarray:
    kmax = 1.0 / min_radius
    n = max(8, int(math.ceil(length / step)) + 1)
    s = np.linspace(0.0, length, n)
    for attempt in range(40):
        waves = rng.integers(2, 5)
        f = rng.uniform(0.4, 3.0, waves) / length * (2 * math.pi)  # angular frequency per metre
        phase = rng.uniform(0, 2 * math.pi, waves)
        a = rng.normal(0.0, 1.0, waves)
        bound = (np.abs(a) * f).sum()  # max of |dθ/ds| for unit amplitudes
        scale = rng.uniform(0.35, 0.9) * kmax / bound * (0.85**attempt)
        # keep the total turning moderate on long cables (no tight bundles)
        scale = min(scale, 2.2 / np.abs(a).sum())
        theta = scale * (a[None, :] * np.sin(f[None, :] * s[:, None] + phase[None, :])).sum(1)
        theta -= theta.mean()
        ds = np.diff(s)
        tm = 0.5 * (theta[1:] + theta[:-1])
        xy = np.r_[[[0.0, 0.0]], np.cumsum(np.c_[np.cos(tm) * ds, np.sin(tm) * ds], axis=0)]
        if LineString(xy).is_simple:
            return xy
    return straight(length, step)


LOOPS = 3.0  # a coil has this many loops as soon as the cable is long enough for them
MIN_LOOPS = 1.5  # with fewer a cable does not look coiled: it is too short for this layout
HAND = 0.03  # m, the smallest loop, as wound around a hand's fingers
MIN_BEND = 0.02  # m, the tightest bend of a thin cable, which could take a smaller one


@dataclass(frozen=True)
class Coil:
    """A flat coil in three pieces whose radius of curvature only grows, so that it never crosses
    itself: a half circle that brings the inner end inside the loops, the loops, a constant distance
    apart (the involute of a circle), and a straight end that leaves them."""

    radius: float  # of the first loop, m
    inner: float  # of the half circle, m
    spacing: float  # from one loop to the next, m
    clear: float  # how far beyond a loop's distance the outer end must stand off the loop inside, m

    def tail(self, loops: float) -> float:
        """The straight length after which the outer end is clear of the loop inside."""
        return math.sqrt(2 * (self.radius + self.spacing * loops) * self.clear)

    def length(self, loops: float) -> float:
        """The cable a coil of that many loops takes, m."""
        wound = 2 * math.pi * self.radius * loops + math.pi * self.spacing * loops**2
        return math.pi * self.inner + wound + self.tail(loops)

    def loops(self, length: float) -> float:
        """The loops a cable of that length makes (0: not even the ends)."""
        lo, hi = 0.0, max(length, 0.0) / (2 * math.pi * self.radius)
        if self.length(0.0) >= length:
            return 0.0
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if self.length(mid) <= length else (lo, mid)
        return lo


def _room(bend: float, margin: float, length: float, width: float) -> float:
    """Radius of the first loop inside which an end of that length and width lies, straight, before the
    half circle: its far corners stay `margin` inside the loop."""
    m = 2 * bend + width / 2
    radius = (m**2 + length**2 - margin**2) / (2 * (m - margin))
    return radius if radius <= 2 * bend else math.hypot(length, width / 2) + margin


def tightest_coil(width: float, bend: float, inner: list, outer: list) -> Coil:
    """The tightest coil of a cable of that width that bends it to no less than the radius `bend` and
    has room for every end it can have: inner and outer are their (length, width)."""
    gap = max(0.4 * width, 0.002)  # between two loops
    radius = max([HAND, bend, *(_room(bend, width / 2 + gap, *end) for end in inner)])
    clear = max([0.0, *((w - width) / 2 for _, w in outer)])
    return Coil(radius, max(bend, radius / 2), width + gap, clear)


def coil_for(length: float, bend: float, tight: Coil, loose: float) -> Coil:
    """The coil of a cable of that length: loops of `loose` radius, or as much smaller as it takes to
    make LOOPS of them, down to the tightest."""

    def of(radius: float) -> Coil:
        return replace(tight, radius=radius, inner=max(bend, radius / 2))

    lo, hi = tight.radius, max(tight.radius, loose)
    if of(hi).loops(length) >= LOOPS:
        return of(hi)
    if tight.loops(length) <= LOOPS:
        return tight
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if of(mid).loops(length) >= LOOPS else (lo, mid)
    return of(lo)


def coil(length: float, step: float, shape: Coil) -> np.ndarray:
    """The centre line of a coiled cable, from its inner end to its outer one."""
    loops = shape.loops(length)
    n = max(2, int(math.ceil(length / 0.0005)) + 1)
    s = np.linspace(0.0, length, n)
    mid = 0.5 * (s[1:] + s[:-1])
    start, end = math.pi * shape.inner, length - shape.tail(loops)
    growth = shape.spacing / math.pi  # of the squared radius along the involute
    loop_radius = np.sqrt(shape.radius**2 + growth * np.maximum(mid - start, 0.0))
    curvature = np.where(mid < start, 1 / shape.inner, np.where(mid < end, 1 / loop_radius, 0.0))
    ds = np.diff(s)
    turned = np.r_[0.0, np.cumsum(curvature * ds)]
    heading = 0.5 * (turned[1:] + turned[:-1])
    xy = np.r_[[[0.0, 0.0]], np.cumsum(np.c_[np.cos(heading) * ds, np.sin(heading) * ds], axis=0)]
    return _resample(xy, step)


def fit_length(points: np.ndarray, length: float) -> np.ndarray:
    """Cut the polyline at the given arc length, or extend it straight along its last tangent."""
    d = arc_length(points)
    if d[-1] >= length:
        keep = d < length
        end = np.array([np.interp(length, d, points[:, k]) for k in range(points.shape[1])])
        return np.vstack([points[keep], end])
    t = points[-1] - points[-2]
    t /= np.linalg.norm(t)
    return np.vstack([points, points[-1] + t * (length - d[-1])])


def tangents(points: np.ndarray) -> np.ndarray:
    t = np.gradient(points, axis=0)
    return t / np.linalg.norm(t, axis=1, keepdims=True)


def arc_length(points: np.ndarray) -> np.ndarray:
    return np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
