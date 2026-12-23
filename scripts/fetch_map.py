"""Download the open map data for the circuit: roads and buildings (Overture Maps) and terrain (Copernicus GLO-30).

    python scripts/fetch_map.py raw
"""
import json
import pathlib
import sys
import urllib.request

import pyarrow.compute as pc
import pyarrow.dataset as ds
import pyarrow.fs as fs
import shapely

RELEASE = "2026-12-16.0"
WEST, SOUTH, EAST, NORTH = 113.545, 22.186, 113.565, 22.206
TILE = "Copernicus_DSM_COG_10_N22_00_E113_00_DEM"

out = pathlib.Path(sys.argv[1])
out.mkdir(exist_ok=True)
s3 = fs.S3FileSystem(anonymous=True, region="us-west-2")
for theme, kind in ("transportation", "segment"), ("buildings", "building"):
    table = ds.dataset(f"overturemaps-us-west-2/release/{RELEASE}/theme={theme}/type={kind}/", filesystem=s3, format="parquet")
    box = ((pc.field("bbox", "xmin") < EAST) & (pc.field("bbox", "xmax") > WEST)
           & (pc.field("bbox", "ymin") < NORTH) & (pc.field("bbox", "ymax") > SOUTH))
    rows = table.to_table(filter=box).to_pylist()
    features = [dict(type="Feature", geometry=shapely.geometry.mapping(shapely.from_wkb(r.pop("geometry"))), properties=r) for r in rows]
    (out / f"{kind}.geojson").write_text(json.dumps(dict(type="FeatureCollection", features=features), default=str))
    print(kind, len(features))
urllib.request.urlretrieve(f"https://copernicus-dem-30m.s3.amazonaws.com/{TILE}/{TILE}.tif", out / "n22e113.tif")
