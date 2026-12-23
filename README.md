# Guia Circuit simulator

A point-mass lap time simulation of the Macau Grand Prix street circuit, built from open map data and checked against real Formula 3, GT3 and TCR qualifying laps. The open track database behind my [Formula 1 simulator](https://github.com/Baroncheong/lap-time-simulator) does not include this circuit, so the track is made from scratch.

The interactive version is in [`docs/`](docs/): pick a car, change it, and race all four around a raised map.

![The web page](docs/preview.png)

## Results

| Car | Simulated | Likely range | Real qualifying lap | Error |
|---|---|---|---|---|
| Formula 3 | 2:06.94 | 2:03.6 to 2:10.8 | 2:05.521, Minì, 2023 | +1.1 % |
| GT3 | 2:17.73 | 2:14.8 to 2:21.8 | 2:15.535, Fuoco, 2025 | +1.6 % |
| TCR | 2:30.29 | 2:26.9 to 2:34.9 | 2:28.640, Girolami, 2025 | +1.1 % |
| Formula 1 (2024) | 1:44.49 | 1:40.7 to 1:49.3 | none | |

No parameter is fitted to a Macau lap time. Two inputs were changed once by hand after the first run: GT3 power (385 to 360 kW, because the main straight was too fast) and the road width of Rua dos Pescadores. The range is the middle 90 % of 200 runs with grip, downforce, drag, power, traction and braking varied at random.

The Formula 3 lap also has five official sector times. The errors are −0.2, +1.4, −1.2, −1.5 and +3.0 s, so the total is close partly because errors cancel. The last two are sensitive to where the fourth timing line is, just after the Melco Hairpin: 30 m there is worth about a second.

Hills change the lap by less than 0.3 s. Grip matters most: 1 % is worth about 0.5 s.

## Method

1. **Track** (`scripts/build_track.py`): the lap is traced along OpenStreetMap roads. The traced length is 6,093 m against an official 6,120 m, and is then scaled to match.
2. **Height**: the 30 m Copernicus model includes roofs. Cells covered by buildings are skipped and a low quantile of the rest is used.
3. **Racing line** (`guia/geometry.py`): least total curvature inside the road, solved as a bounded least-squares problem.
4. **Lap** (`guia/sim.py`): corner speed limit, then a forward pass for acceleration and a backward pass for braking, within a friction circle and with the slope of the road.
5. **Cars** (`guia/cars.py`): every number is listed with its source, or marked as an estimate.

## Known limits

- Downforce, tyre grip and GT3 power are engineering estimates.
- The 9 m road width on the hill is an estimate; 1 m more or less changes the lap by 0.4 to 0.7 s.
- The map draws the Melco Hairpin as a sharp corner, so its radius is set to 9 m by hand.
- No bumps, camber, gear changes, tyre temperature, or margin that drivers leave to the walls.
- The start line is placed using published corner distances, so positions can be off by up to about 60 m.

## Run it

```
pip install -e ".[map,test]"
python scripts/fetch_map.py raw
python scripts/build_track.py raw
python scripts/build_track.py raw 8
python scripts/build_track.py raw 10
python scripts/validate.py raw
pytest
python -m http.server -d docs
```

The tests check the physics against hand calculations, the circuit against its published length and climb, and the JavaScript against the Python.

## Sources

- Roads and buildings: © OpenStreetMap contributors, ODbL, through [Overture Maps](https://overturemaps.org).
- Height: Copernicus DEM GLO-30, © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA; all rights reserved.
- Lap and sector times: [Formula 3](https://www.fia.com/sites/default/files/2023_fia_formula_3_world_cup_-_qualifying_1_provisional.pdf), [GT3](https://www.endurance-info.com/sites/default/files/2025-11/Qualifications%20combine%CC%81es.pdf), [TCR](https://www.fiatcrworldtour.com/images/2025/08_Macau/Results/2025_FIA_TCR_WT_08_Macau_Qualifying_combined_final.pdf).
- Timing line positions: [TCR Macau 2023 track map](https://motorsport.hyundai.com/wp-content/uploads/2023/11/2023-TCR-Macau-CHN-Track-map.pdf). Corner distances used to place the start line: [MisterKinn/f1-data-analyst](https://github.com/MisterKinn/f1-data-analyst).
- Cars: [Dallara F3 2019](https://en.wikipedia.org/wiki/Dallara_F3_2019), [GT3 balance of performance](https://api.fia.com/system/files/documents/2025-11-14_fia_bop_gt3_gtwc_v4_0.pdf), [Elantra N TCR](https://motorsport.hyundai.com/racing/tcr/tech-specs-elantra-n-tcr), [TCR drag](https://webthesis.biblio.polito.it/8786/1/tesi.pdf).

Independent student project, not associated with the Macau Grand Prix or the FIA.
