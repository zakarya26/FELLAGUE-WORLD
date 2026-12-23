#!/usr/bin/env python3
"""Author a distinct three-building Antarctic compound for each of the 25 POIs."""
from pathlib import Path
import math

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'scenes' / 'regions' / 'authored'

# Primary landmark + two supporting buildings, chosen to fit each POI's identity.
# All positions sit on the outer compound ring, beyond the central gameplay footprint.
REGIONS = {
 1: ('FROZEN CORE', [('research_hangar','air_hangar'),('communications_hub','command_comms'),('polar_radar_station','long_range_radar')]),
 2: ('ICE CITADEL', [('polar_barracks','garrison'),('polar_radar_station','citadel_radar'),('communications_hub','security_control')]),
 3: ('GLACIER PASS', [('polar_radar_station','pass_watch'),('field_laboratory','glacier_lab'),('polar_habitat','rescue_habitat')]),
 4: ('FROST VALLEY', [('polar_greenhouse','valley_greenhouse'),('field_laboratory','valley_lab'),('polar_habitat','field_habitat')]),
 5: ('CRYSTAL RIDGE', [('polar_radar_station','ridge_radar'),('communications_hub','ridge_comms'),('polar_barracks','ridge_patrol')]),
 6: ('SHIVERING PEAKS', [('polar_radar_station','peak_radar'),('polar_barracks','mountain_garrison'),('field_laboratory','altitude_lab')]),
 7: ('POLAR OUTPOST', [('research_hangar','outpost_hangar'),('polar_barracks','outpost_barracks'),('cryogenic_fuel_depot','fuel_station')]),
 8: ('WHITE HORIZON', [('polar_habitat','horizon_habitat_a'),('polar_habitat','horizon_habitat_b'),('polar_greenhouse','horizon_greenhouse')]),
 9: ('FROZEN HARBOR', [('research_hangar','harbor_hangar'),('cryogenic_fuel_depot','harbor_fuel'),('communications_hub','harbor_control')]),
 10: ('ICEFALL BASIN', [('ice_processing_plant','icefall_processor'),('geothermal_plant','basin_power'),('field_laboratory','basin_lab')]),
 11: ('BLIZZARD FIELDS', [('polar_greenhouse','storm_greenhouse'),('polar_habitat','field_habitat_a'),('polar_habitat','field_habitat_b')]),
 12: ('POLAR FRONTIER', [('communications_hub','frontier_comms'),('polar_barracks','frontier_patrol'),('polar_habitat','frontier_habitat')]),
 13: ('FROSTBITE CANYON', [('field_laboratory','canyon_lab'),('geothermal_plant','canyon_power'),('communications_hub','canyon_comms')]),
 14: ('CRYSTAL CAVES', [('field_laboratory','cave_research'),('communications_hub','cave_comms'),('polar_habitat','cave_support')]),
 15: ('DEEP ICE TUNNELS', [('ice_processing_plant','tunnel_ice_plant'),('field_laboratory','tunnel_lab'),('communications_hub','tunnel_comms')]),
 16: ('SNOWFALL VILLAGE', [('polar_habitat','village_home_a'),('polar_habitat','village_home_b'),('polar_greenhouse','village_greenhouse')]),
 17: ('GLACIER FORTRESS', [('polar_barracks','fortress_garrison'),('research_hangar','fortress_hangar'),('polar_radar_station','fortress_radar')]),
 18: ('SILENT WASTELAND', [('geothermal_plant','wasteland_power'),('cryogenic_fuel_depot','wasteland_fuel'),('polar_habitat','wasteland_shelter')]),
 19: ('FROZEN LAKES', [('polar_greenhouse','lake_greenhouse'),('field_laboratory','lake_lab'),('polar_habitat','lake_habitat')]),
 20: ('SHADOW GLACIER', [('polar_radar_station','shadow_radar'),('communications_hub','shadow_comms'),('cryogenic_fuel_depot','shadow_fuel')]),
 21: ('TITAN RANGE', [('polar_radar_station','titan_radar'),('polar_barracks','titan_garrison'),('field_laboratory','titan_lab')]),
 22: ('WINDSWEPT PLAINS', [('polar_habitat','plains_habitat_a'),('polar_habitat','plains_habitat_b'),('polar_greenhouse','plains_greenhouse')]),
 23: ('POLAR HIGHLANDS', [('field_laboratory','highlands_lab'),('communications_hub','highlands_comms'),('polar_habitat','highlands_habitat')]),
 24: ('SERAC FIELD', [('ice_processing_plant','serac_processor'),('geothermal_plant','serac_power'),('communications_hub','serac_control')]),
 25: ('ECHO GORGE', [('field_laboratory','gorge_lab'),('polar_radar_station','gorge_radar'),('communications_hub','gorge_comms')]),
}
# Three separated points on a 365 m radius ring, leaving the centre open for combat.
POSITIONS = [(0.0, -365.0), (-365.0, 0.0), (365.0, 0.0)]
ROTATIONS = [0.0, math.pi * 0.5, -math.pi * 0.5]

for rid, (label, buildings) in REGIONS.items():
    lines = ['[gd_scene load_steps=4 format=3]', '']
    for i, (asset, node) in enumerate(buildings, 1):
        folder = 'shelters' if asset == 'polar_habitat' else 'facilities'
        lines.append(f'[ext_resource type="PackedScene" path="res://assets/environment/{folder}/{asset}.glb" id="b{i}"]')
    lines += ['', f'[node name="AuthoredRegion{rid:02d}" type="Node3D"]', '']
    for i, ((asset, node), (x, z), yaw) in enumerate(zip(buildings, POSITIONS, ROTATIONS), 1):
        lines += [f'[node name="{node}" parent="." instance=ExtResource("b{i}")]',
                  f'position = Vector3({x:.1f}, 0.0, {z:.1f})',
                  f'rotation = Vector3(0.0, {yaw:.4f}, 0.0)', '']
    (OUT / f'region_{rid:02d}.tscn').write_text('\n'.join(lines), encoding='utf-8')

print(f'Wrote {len(REGIONS)} authored regional architecture scenes.')
