"""Trace the Guia Circuit on the road map, add height, and find the racing line.

    python scripts/build_track.py raw        writes docs/track.json
    python scripts/build_track.py raw 8      same, with 8 m of road on the hill, writes raw/track_8.json
"""
import heapq
import json
import math
import pathlib
import sys

import numpy as np
import shapely
import tifffile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from guia.geometry import arc, closed_line, least_curvature, normals

RAW = pathlib.Path(sys.argv[1])
HILL = float(sys.argv[2]) if len(sys.argv) > 2 else 9.0  # m, estimated road width between barriers on the hill
OUT = RAW / f"track_{HILL:g}.json" if len(sys.argv) > 2 else pathlib.Path(__file__).resolve().parent.parent / "docs" / "track.json"
LON0, LAT0 = 113.553, 22.196
MX, MY = 111320 * math.cos(math.radians(LAT0)), 110750
LENGTH = 6120.0     # official lap length, m
HAIRPIN = 4594.0    # Melco Hairpin, m after the start line
CAR = 1.9           # car width, m
MARGIN = 0.4        # smallest gap to each barrier, m
TIGHTEST = 9.0      # m: the map draws the hairpin as a sharp corner, so no turn is allowed to be tighter than this

# The lap in order. "road" legs follow the mapped road between the points; "line" legs join them directly,
# where the map splits a junction or a dual carriageway into separate one-way roads. Metres east/north of LON0, LAT0.
LEGS = [
    ("road", (698, 337), (351, 117)),                                    # start straight
    ("line", (351, 117), (294, 36), (127, -213), (75, -287)),            # Reservoir
    ("road", (75, -287), (-59, -431)),                                   # Mandarin
    ("line", (-59, -431), (-361, -553), (-451, -583), (-745, -703)),
    ("road", (-745, -703), (-836, -578)),                                # Lisboa
    ("line", (-836, -578), (-839, -554)),                                # Sao Francisco
    ("road", (-839, -554), (-450, -60), (-180, 20), (103, 598)),         # Maternity, Solitude, Police
    ("line", (103, 598), (73, 640), (73, 675)),                          # Moorish Hill
    ("road", (73, 675), (130, 787)),
    ("road", (130, 787), (300, 774), (389, 834), (160, 869)),            # Dona Maria
    ("road", (160, 869), (130, 878), (699, 962)),                        # Melco Hairpin
    ("line", (699, 962), (725, 966), (763, 965), (790, 935), (932, 468)),  # Fisherman's
    ("road", (932, 468), (902, 398)),                                    # R Bend
]


def xy(c):
    return (c[0] - LON0) * MX, (c[1] - LAT0) * MY


def road_graph():
    graph = {}
    for f in json.loads((RAW / "segment.geojson").read_text())["features"]:
        p = f["properties"]
        if p["subtype"] != "road" or p.get("class") in ("footway", "steps", "pedestrian", "path", "service", "cycleway"):
            continue
        flags = json.dumps(p.get("road_flags") or "")
        cost = 5 if "is_link" in flags else 1
        pts = [xy((round(c[0], 7), round(c[1], 7))) for c in f["geometry"]["coordinates"]]
        for a, b in zip(pts, pts[1:]):
            w = cost * math.dist(a, b)
            for i, j in (a, b), (b, a):
                graph.setdefault(i, {})[j] = min(w, graph.get(i, {}).get(j, 1e9))
    return graph


def shortest(graph, a, b):
    best, came, heap = {a: 0}, {}, [(0, a)]
    while heap:
        d, u = heapq.heappop(heap)
        if u == b:
            break
        for v, w in graph[u].items():
            if d + w < best.get(v, 1e18):
                best[v], came[v] = d + w, u
                heapq.heappush(heap, (d + w, v))
    path = [b]
    while path[-1] != a:
        path.append(came[path[-1]])
    return path[::-1]


def trace():
    graph = road_graph()
    nodes = list(graph)
    pts = []
    for kind, *stops in LEGS:
        near = [min(nodes, key=lambda n: math.dist(n, s)) for s in stops] if kind == "road" else stops
        if kind == "road":
            for a, b in zip(near, near[1:]):
                pts += shortest(graph, a, b)
        else:
            pts += near
    keep = [pts[0]]
    for p in pts[1:]:
        if math.dist(p, keep[-1]) > 1.5:
            keep.append(p)
    return np.array(keep)


def ground_height(p):
    """Street level from a 30 m surface model: skip cells with buildings, then take a low quantile of what is left."""
    dem = tifffile.imread(RAW / "n22e113.tif")
    step = 1 / 3600
    west, north = 113 - step / 2, 23 + step / 2      # Copernicus cells are centred on the whole arc second
    r0, r1 = int((north - 22.206) / step), int((north - 22.186) / step)
    c0, c1 = int((113.543 - west) / step), int((113.565 - west) / step)
    tree = shapely.STRtree([shapely.geometry.shape(f["geometry"]).buffer(0) for f in
                            json.loads((RAW / "building.geojson").read_text())["features"]])
    cells = []
    for r in range(r0, r1):
        for c in range(c0, c1):
            box = shapely.box(west + c * step, north - (r + 1) * step, west + (c + 1) * step, north - r * step)
            built = sum(tree.geometries[i].intersection(box).area for i in tree.query(box)) / box.area
            cells.append((*xy((west + (c + .5) * step, north - (r + .5) * step)), dem[r, c], built))
    cells = np.array(cells)
    z = []
    for q in p:
        d = np.hypot(cells[:, 0] - q[0], cells[:, 1] - q[1])
        near = cells[(d < 45) & (cells[:, 3] < 0.25)]
        if len(near) < 3:
            near = cells[np.argsort(d)[:9]]
        z.append(np.quantile(near[:, 2], 0.15))
    return np.array(z), dem


def smooth(v, ds, width):
    k = 2 * np.pi * np.fft.fftfreq(len(v), ds)
    return np.fft.ifft(np.fft.fft(v) * np.exp(-0.5 * (k * width) ** 2)).real


def width_at(s):
    """Track width between barriers, m. 14 m (seafront) and 7 m (Melco) are published.

    Rua dos Pescadores is mapped as a main road like the seafront, so it gets the same width. The hill value is an estimate."""
    w = np.where((s > 1960) & (s < 4760), HILL, 14.0)
    w = np.where((s > 4500) & (s < 4660), 7.0, w)
    return smooth(w, s[1] - s[0], 25)


def main():
    raw = trace()
    raw_length = arc(np.vstack([raw, raw[:1]]))[-1]
    centre, _, length = closed_line(raw, ds=4.0, smooth=5.0)
    centre *= LENGTH / length
    n = len(centre)
    ds = LENGTH / n
    apex = np.argmin(np.hypot(*(centre - np.array([129, 881]) * LENGTH / length).T))
    centre = np.roll(centre, -(apex - int(round(HAIRPIN / ds))), axis=0)
    s = np.arange(n) * ds
    z, _ = ground_height(centre)
    z = smooth(z, ds, 60)
    width = width_at(s)
    room = np.where(np.abs(s - HAIRPIN) < 30, 0.3, width / 2 - CAR / 2 - MARGIN)
    line, _ = least_curvature(centre, room)
    # curvature and distance along the racing line, kept on the same points
    step = np.hypot(*(np.roll(line, -1, 0) - line).T)
    d1 = (np.roll(line, -1, 0) - np.roll(line, 1, 0)) / (step + np.roll(step, 1))[:, None]
    fwd, back = (np.roll(line, -1, 0) - line) / step[:, None], (line - np.roll(line, 1, 0)) / np.roll(step, 1)[:, None]
    d2 = 2 * (fwd - back) / (step + np.roll(step, 1))[:, None]
    kappa = smooth(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0], ds, 4)
    kappa = np.clip(kappa, -1 / TIGHTEST, 1 / TIGHTEST)
    slope = (np.roll(z, -1) - np.roll(z, 1)) / (2 * ds)
    r = lambda a, d: [round(float(v), d) for v in a]
    OUT.write_text(json.dumps(dict(
        name="Guia Circuit", raw_length=round(raw_length, 1), line_length=round(float(step.sum()), 1),
        s=r(s, 2), ds=r(step, 3), x=r(centre[:, 0], 2), y=r(centre[:, 1], 2), z=r(z, 2), width=r(width, 2),
        lx=r(line[:, 0], 2), ly=r(line[:, 1], 2), kappa=r(kappa, 6), slope=r(slope, 5))))
    print(f"traced {raw_length:.0f} m, scaled to {LENGTH:.0f}; racing line {step.sum():.0f} m; height {z.min():.0f} to {z.max():.0f} m")


main()
