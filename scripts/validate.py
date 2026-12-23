"""Compare the simulated laps with real ones and write docs/results.json.

    python scripts/build_track.py raw 8 && python scripts/build_track.py raw 10
    python scripts/validate.py raw
"""
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from guia.cars import CARS, F3_SPLITS, RANGE, REAL, TIMING_LINES
from guia.sim import Track, simulate, split


def load(path):
    d = json.loads(path.read_text())
    return Track(*(np.array(d[k]) for k in ("s", "ds", "kappa", "slope")))


track = load(ROOT / "docs" / "track.json")
flat = Track(track.s, track.ds, track.kappa, 0 * track.slope)
lap = lambda t, c: float(simulate(t, c)[1].sum())
rng = np.random.default_rng(1)
out = dict(cars={}, laps={})
for key, car in CARS.items():
    v, dt = simulate(track, car)
    t = float(dt.sum())
    spread = [lap(track, car.but(**{k: getattr(car, k) * (1 + rng.uniform(-r, r)) for k, r in RANGE.items()})) for _ in range(200)]
    row = dict(name=car.name, sim=t, low=float(np.quantile(spread, 0.05)), high=float(np.quantile(spread, 0.95)),
               top_kmh=float(v.max() * 3.6), slowest_kmh=float(v.min() * 3.6), hills=t - lap(flat, car),
               effect={k: lap(track, car.but(**{k: getattr(car, k) * 1.01})) - t for k in ("mu", "power", "cla", "cda", "mass")},
               hill_width={w: lap(load(pathlib.Path(sys.argv[1]) / f"track_{w}.json"), car) - t for w in (8, 10)})
    if key in REAL:
        row.update(real=REAL[key][0], who=REAL[key][1], source=REAL[key][2], error_pct=100 * (t / REAL[key][0] - 1))
    if key == "F3":
        row.update(splits=split(track, dt, TIMING_LINES).tolist(), real_splits=F3_SPLITS)
    out["laps"][key] = row
    out["cars"][key] = {k: getattr(car, k) for k in ("mass", "power", "cda", "cla", "mu", "traction", "braking", "load_sens", "c_roll")}
    print(key, {k: (round(x, 2) if isinstance(x, float) else x) for k, x in row.items() if k != "source"})
(ROOT / "docs" / "results.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
