"""The cars. Nothing here is fitted to a Macau lap time.

Mass and engine power come from published figures. Power at the road is taken as 90 % of engine power.
Aerodynamics and tyre grip are engineering estimates except where a source is given; RANGE says how far
each could be off, and scripts/validate.py turns that into an uncertainty on the lap time.
Traction (rear-wheel drive) and braking shares are the ones fitted to Formula 1 laps in
github.com/Baroncheong/lap-time-simulator.
"""
from .sim import Car

F3 = Car("Formula 3", mass=683, power=255e3, cda=0.95, cla=2.8, mu=1.63, traction=0.40)
#   Dallara F3 2019: 673 kg with driver, 283 kW. +10 kg fuel.

GT3 = Car("GT3", mass=1370, power=360e3, cda=1.05, cla=2.4, mu=1.55, traction=0.40)
#   Ferrari 296 GT3: 1275 kg without driver (FIA balance of performance, Nov 2025). +75 kg driver, +20 kg fuel.
#   Power is limited by the balance of performance and not published in kW: about 400 kW assumed at the engine.
#   (Lowered once from 385 kW at the road, after the first run was too fast on the main straight.)

TCR = Car("TCR", mass=1275, power=235e3, cda=0.97, cla=1.7, mu=1.45, traction=0.32)
#   Hyundai Elantra N TCR: 1265 kg with driver, 350 hp (261 kW). +10 kg fuel. Front-wheel drive, so the driven
#   wheels lose load under power: lower traction share. Drag: 1150 N at 160 km/h (Honda Civic TCR, Politecnico di Torino).

F1 = Car("Formula 1 (2024)", mass=808, power=578e3, cda=1.24, cla=10.1, mu=1.63, traction=0.40, c_roll=0.03)
#   The average 2024 car measured in the lap time simulator. No modern F1 car has raced here.

RANGE = dict(mu=0.05, cla=0.20, cda=0.10, power=0.05, traction=0.15, braking=0.05)  # +/- fraction

REAL = {  # fastest dry qualifying laps used for the comparison: seconds, who, source
    "F3": (125.521, "Gabriele Minì, 2023 qualifying 1", "https://www.fia.com/sites/default/files/2023_fia_formula_3_world_cup_-_qualifying_1_provisional.pdf"),
    "GT3": (135.535, "Antonio Fuoco, Ferrari 296 GT3, 2025 qualifying", "https://www.endurance-info.com/sites/default/files/2025-11/Qualifications%20combine%CC%81es.pdf"),
    "TCR": (148.640, "Néstor Girolami, Hyundai Elantra N TCR, 2025 qualifying", "https://www.fiatcrworldtour.com/images/2025/08_Macau/Results/2025_FIA_TCR_WT_08_Macau_Qualifying_combined_final.pdf"),
}
F3_SPLITS = [22.748, 23.117, 25.706, 28.540, 25.410]   # Minì's lap, same FIA document
TIMING_LINES = [1600, 2716, 3726, 4671]                # m after the start line, TCR 2023 track map

CARS = dict(F3=F3, GT3=GT3, TCR=TCR, F1=F1)
