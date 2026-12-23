"""Checks against hand calculations and against the published facts about the circuit."""
import json
import pathlib

import numpy as np
import pytest

from guia.cars import CARS, REAL
from guia.geometry import closed_line, least_curvature
from guia.sim import G, Car, Track, corner_limit, simulate, split

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = json.loads((ROOT / "docs/track.json").read_text())
GUIA = Track(*(np.array(D[k]) for k in ("s", "ds", "kappa", "slope")))
PLAIN = Car("test", mass=1000, power=1e9, cda=0, cla=0, mu=1.5, traction=1, braking=1, load_sens=0, c_roll=0)


def ring(kappa, ds=1.0, slope=0.0):
    kappa = np.asarray(kappa, float)
    return Track(np.arange(len(kappa)) * ds, np.full(len(kappa), ds), kappa, np.full(len(kappa), slope))


def test_constant_corner_speed():
    assert corner_limit(ring([1 / 50] * 100), PLAIN)[0] == pytest.approx(np.sqrt(1.5 * G * 50), rel=1e-5)


def test_downforce_raises_corner_speed():
    v = corner_limit(ring([1 / 50] * 10), PLAIN.but(cla=3.0), rho=1.2)[0]
    assert v == pytest.approx(np.sqrt(1.5 * 1000 * G / (1000 / 50 - 1.5 * 0.6 * 3.0)), rel=1e-5)


def test_braking_distance():
    """Into a 30 m corner on a straight with unlimited power, speed must follow v^2 = v0^2 + 2 mu g d."""
    k = np.zeros(400)
    k[200] = 1 / 30
    v, _ = simulate(ring(k), PLAIN)
    assert v[100] == pytest.approx(np.sqrt(1.5 * G * 30 + 2 * 1.5 * G * 100), rel=0.01)


def test_top_speed_on_a_hill():
    """At steady speed, engine power equals drag plus the weight component along the slope."""
    car = PLAIN.but(power=300e3, cda=1.0)
    k = np.zeros(20001)
    k[0] = 1 / 20
    v, _ = simulate(ring(k, slope=0.05), car, rho=1.2)
    top = v[15000]
    assert 0.6 * top**3 + 1000 * G * 0.05 * top == pytest.approx(300e3, rel=0.01)


def test_splits_add_up():
    _, dt = simulate(GUIA, CARS["F3"])
    parts = split(GUIA, dt, [1600, 2716, 3726, 4671])
    assert parts.sum() == pytest.approx(dt.sum()) and (parts > 0).all()


def test_least_curvature_stays_on_the_road_and_opens_corners():
    t = np.linspace(0, 2 * np.pi, 400, endpoint=False)
    centre, k0, _ = closed_line(np.c_[200 * np.cos(t), 80 * np.sin(t)], ds=4)
    line, off = least_curvature(centre, np.full(len(centre), 4.0))
    _, k1, _ = closed_line(line, ds=4)
    assert np.abs(off).max() <= 4.0 + 1e-6 and np.abs(k1).max() < np.abs(k0).max()


def test_traced_length_matches_official_length():
    assert D["raw_length"] == pytest.approx(6120, rel=0.01)


def test_circuit_is_clockwise_and_climbs_about_30_m():
    x, y, z = (np.array(D[k]) for k in "xyz")
    assert np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y) < 0
    assert 28 < z.max() - z.min() < 42


@pytest.mark.parametrize("key", REAL)
def test_lap_times_within_two_percent(key):
    assert simulate(GUIA, CARS[key])[1].sum() == pytest.approx(REAL[key][0], rel=0.02)
