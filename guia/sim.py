"""Quasi-steady-state point-mass lap time simulation with hills.

The car is one mass on a fixed racing line. At every point of the line we know the
largest force the tyres can make, so the fastest lap follows from three steps:

1. corner limit : the speed at which cornering alone uses all the grip
2. forward pass : from each corner exit, accelerate with whatever grip and power is left
3. backward pass: into each corner, brake with whatever grip is left

The lowest of the three speeds at each point is the fastest possible lap.
docs/sim.js is the same model in JavaScript, and tests/test_parity.py keeps the two equal.
"""
from dataclasses import dataclass, replace

import numpy as np

G = 9.81
V_MAX = 120.0  # m/s, numerical cap only


@dataclass(frozen=True)
class Car:
    name: str
    mass: float               # kg, with driver and fuel
    power: float              # W reaching the road
    cda: float                # m2, drag area
    cla: float                # m2, downforce area
    mu: float                 # tyre grip at 3000 N per tyre
    traction: float           # share of the total grip that can be used to accelerate
    braking: float = 0.88     # share of the total grip that drivers use under braking
    load_sens: float = 0.027  # fractional grip loss per extra 1000 N on each tyre
    c_roll: float = 0.02      # rolling resistance coefficient

    def but(self, **changes):
        return replace(self, **changes)


@dataclass(frozen=True)
class Track:
    s: np.ndarray       # m after the start line, along the centre line
    ds: np.ndarray      # m to the next point, along the racing line
    kappa: np.ndarray   # 1/m
    slope: np.ndarray   # rise / run


def grip(car, v, rho):
    """Total tyre force available (N) and tyre load (N) at speed v."""
    load = car.mass * G + 0.5 * rho * car.cla * v * v
    mu = car.mu * (1 - car.load_sens * (load / 4 - 3000) / 1000)
    return np.maximum(mu, 0.3) * load, load


def corner_limit(track, car, rho=1.2):
    """Highest speed (m/s) the tyres can hold at each point, ignoring acceleration and braking."""
    lo, hi = np.full(len(track.s), 3.0), np.full(len(track.s), V_MAX)
    for _ in range(26):  # bisection on speed
        v = 0.5 * (lo + hi)
        ok = car.mass * v * v * np.abs(track.kappa) <= grip(car, v, rho)[0]
        lo, hi = np.where(ok, v, lo), np.where(ok, hi, v)
    return lo


def simulate(track, car, rho=1.2):
    """Run one flying lap. Returns speed (m/s) at each point and the time (s) spent getting to the next one."""
    from math import sqrt
    n, m, q = len(track.s), car.mass, 0.5 * rho
    corner = corner_limit(track, car, rho).tolist()
    kappa, slope, ds = track.kappa.tolist(), track.slope.tolist(), track.ds.tolist()
    start = min(range(n), key=corner.__getitem__)  # the slowest corner is always corner-limited
    v = corner[:]

    def forces(i):
        u = v[i]
        load = m * G + q * car.cla * u * u
        f = max(car.mu * (1 - car.load_sens * (load / 4 - 3000) / 1000), 0.3) * load
        spare = sqrt(max(1 - (m * u * u * kappa[i] / f) ** 2, 0.0))  # friction circle
        return u, f * spare, q * car.cda * u * u + car.c_roll * load

    for k in range(n):  # forward: accelerate
        i, j = (start + k) % n, (start + k + 1) % n
        u, f, drag = forces(i)
        a = (min(car.power / u, car.traction * f) - drag) / m - G * slope[i]
        v[j] = min(corner[j], sqrt(max(u * u + 2 * a * ds[i], 9.0)))
    for k in range(n):  # backward: brake
        i, j = (start - k) % n, (start - k - 1) % n
        u, f, drag = forces(i)
        a = (car.braking * f + drag) / m + G * slope[j]
        v[j] = min(v[j], sqrt(u * u + 2 * max(a, 0.0) * ds[j]))
    v = np.array(v)
    return v, 2 * track.ds / (v + np.roll(v, -1))


def split(track, dt, marks):
    """Time between timing lines. `marks` are distances after the start line; the last sector ends at the line."""
    t = np.r_[0, np.cumsum(dt)]
    at = np.interp([0, *marks], np.r_[track.s, track.s[-1] + track.s[1]], t)
    return np.diff(np.r_[at, t[-1]])
