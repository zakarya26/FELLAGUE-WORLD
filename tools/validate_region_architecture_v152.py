#!/usr/bin/env python3
"""Focused static validation for the v1.52 authored regional compounds."""
from pathlib import Path
import re
ROOT = Path(__file__).resolve().parents[1]
SCENES = ROOT / 'scenes/regions/authored'
allowed_folders = {'facilities', 'shelters'}
errors = []
seen_compositions = set()
placements = 0
for rid in range(1, 26):
    path = SCENES / f'region_{rid:02d}.tscn'
    if not path.exists():
        errors.append(f'missing scene: {path.name}')
        continue
    src = path.read_text(encoding='utf-8')
    refs = re.findall(r'path="res://assets/environment/(\w+)/([\w]+\.glb)" id="(b\d+)"', src)
    nodes = re.findall(r'^\[node name="([\w]+)" parent="\." instance=ExtResource\("(b\d+)"\)\]$', src, re.M)
    if len(refs) != 3 or len(nodes) != 3:
        errors.append(f'{path.name}: expected exactly 3 imported buildings, got refs={len(refs)}, nodes={len(nodes)}')
        continue
    comp = []
    for folder, asset, rid_alias in refs:
        if folder not in allowed_folders:
            errors.append(f'{path.name}: unsupported asset folder {folder}')
        if not (ROOT / 'assets/environment' / folder / asset).is_file():
            errors.append(f'{path.name}: missing asset {folder}/{asset}')
        comp.append(asset)
    if len(set(comp)) < 2:
        errors.append(f'{path.name}: composition lacks building variety')
    seen_compositions.add(tuple(comp))
    for name, alias in nodes:
        if alias not in {r[2] for r in refs}:
            errors.append(f'{path.name}: node {name} references unknown resource {alias}')
    positions = re.findall(r'^position = Vector3\(([-\d.]+), 0\.0, ([-\d.]+)\)$', src, re.M)
    if len(positions) != 3:
        errors.append(f'{path.name}: expected three explicit building positions')
        continue
    for x, z in positions:
        radius = (float(x) ** 2 + float(z) ** 2) ** 0.5
        if not (350.0 <= radius <= 380.0):
            errors.append(f'{path.name}: building radius {radius:.1f} outside authored ring')
        placements += 1

zone = (ROOT / 'systems/world/world_zones/zone.gd').read_text(encoding='utf-8')
checks = {
    'all 25 authored region scenes are registered': all(f'{i}: preload("res://scenes/regions/authored/region_{i:02d}.tscn")' in zone for i in range(1, 26)),
    'each authored building snaps to local terrain height': 'TerrainHeight.height(world_x, world_z) - authored.position.y' in zone,
    'road branches connect the existing 86 m POI road spokes to the building ring': '_road_polyline([direction * 86.0, direction * 94.0], 2.4)' in zone,
    'reserved props remain excluded from automatic placement': 'RESERVED_FOR_AUTHORED_PLACEMENT' in zone and 'if key in RESERVED_FOR_AUTHORED_PLACEMENT' in zone,
}
for label, passed in checks.items():
    if not passed:
        errors.append(label)
if len(seen_compositions) < 20:
    errors.append(f'expected at least 20 distinct compositions, got {len(seen_compositions)}')
if placements != 75:
    errors.append(f'expected 75 building placements, got {placements}')
if errors:
    print(f'FAIL: {len(errors)} issue(s)')
    for error in errors:
        print(' -', error)
    raise SystemExit(1)
print('PASS: 25 region scenes, 75 building placements, all GLB paths resolve.')
print(f'PASS: {len(seen_compositions)} distinct 3-building compositions.')
print('PASS: terrain snapping, connected access-road branches, and reserved-prop guard present.')
