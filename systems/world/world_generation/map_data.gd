extends RefCounted

## The FELLAGUE WORLD map: 25 zones on a 5 x 5 grid of 2400 m cells = 12000 x 12000 m.
## Cells organize the 25 landmarks; they are not visible/loading tiles. Ground height
## lives in systems/terrain/terrain_generation/terrain_height.gd.

const ZONE := 2400.0
const COLS := 5
const ROWS := 5
const ORIGIN := Vector2(-6000.0, -6000.0)
## Each zone has a 460 m radial POI perimeter; the rest is continuous polar wilderness.
const POI_SCALE := 3.6
const POI_HALF := 460.0
## GRID[row][col] = zone number
const GRID := [[20, 6, 21, 7, 17], [8, 5, 2, 3, 9], [12, 10, 1, 11, 13], [22, 4, 14, 15, 23], [18, 24, 16, 25, 19]]
## kind decides the layout. elev/amp: base height and rolling hills (m), mtn: mountain height,
## val: valley depth, ice: share of flat ground that is glare ice, fog: weather.
const INFO := {
	1: {"name": "FROZEN CORE", "kind": "core", "elev": 0.0, "amp": 1.0, "mtn": 0.0, "val": 0.0, "ice": 0.25, "fog": 0.005, "tint": Color(0.75, 0.9, 1.0)},
	2: {"name": "ICE CITADEL", "kind": "citadel", "elev": 2.0, "amp": 2.0, "mtn": 0.0, "val": 0.0, "ice": 0.2, "fog": 0.005, "tint": Color(0.7, 0.88, 1.0)},
	3: {"name": "GLACIER PASS", "kind": "pass", "elev": 6.0, "amp": 6.0, "mtn": 45.0, "val": 18.0, "ice": 0.5, "fog": 0.007, "tint": Color(0.72, 0.86, 1.0)},
	4: {"name": "FROST VALLEY", "kind": "valley", "elev": -4.0, "amp": 4.0, "mtn": 20.0, "val": 28.0, "ice": 0.3, "fog": 0.006, "tint": Color(0.82, 0.96, 0.95)},
	5: {"name": "CRYSTAL RIDGE", "kind": "ridge", "elev": 12.0, "amp": 9.0, "mtn": 70.0, "val": 0.0, "ice": 0.3, "fog": 0.006, "tint": Color(0.7, 0.85, 1.0)},
	6: {"name": "SHIVERING PEAKS", "kind": "peaks", "elev": 25.0, "amp": 14.0, "mtn": 95.0, "val": 0.0, "ice": 0.2, "fog": 0.009, "tint": Color(0.78, 0.84, 0.98)},
	7: {"name": "POLAR OUTPOST", "kind": "outpost", "elev": 4.0, "amp": 2.0, "mtn": 0.0, "val": 0.0, "ice": 0.15, "fog": 0.005, "tint": Color(0.9, 0.93, 1.0)},
	8: {"name": "WHITE HORIZON", "kind": "horizon", "elev": 1.0, "amp": 2.0, "mtn": 0.0, "val": 0.0, "ice": 0.1, "fog": 0.004, "tint": Color(1.0, 1.0, 1.0)},
	9: {"name": "FROZEN HARBOR", "kind": "harbor", "elev": -1.0, "amp": 1.0, "mtn": 0.0, "val": 0.0, "ice": 0.8, "fog": 0.007, "tint": Color(0.7, 0.9, 1.0)},
	10: {"name": "ICEFALL BASIN", "kind": "basin", "elev": -8.0, "amp": 5.0, "mtn": 25.0, "val": 10.0, "ice": 0.7, "fog": 0.008, "tint": Color(0.66, 0.86, 1.0)},
	11: {"name": "BLIZZARD FIELDS", "kind": "fields", "elev": 2.0, "amp": 2.5, "mtn": 0.0, "val": 0.0, "ice": 0.15, "fog": 0.022, "tint": Color(0.95, 0.97, 1.0)},
	12: {"name": "POLAR FRONTIER", "kind": "frontier", "elev": 6.0, "amp": 5.0, "mtn": 20.0, "val": 0.0, "ice": 0.2, "fog": 0.006, "tint": Color(0.85, 0.95, 1.0)},
	13: {"name": "FROSTBITE CANYON", "kind": "canyon", "elev": 10.0, "amp": 5.0, "mtn": 55.0, "val": 35.0, "ice": 0.3, "fog": 0.007, "tint": Color(0.7, 0.8, 0.98)},
	14: {"name": "CRYSTAL CAVES", "kind": "caves", "elev": 14.0, "amp": 7.0, "mtn": 40.0, "val": 0.0, "ice": 0.4, "fog": 0.007, "tint": Color(0.62, 0.85, 1.0)},
	15: {"name": "DEEP ICE TUNNELS", "kind": "tunnels", "elev": 12.0, "amp": 5.0, "mtn": 30.0, "val": 0.0, "ice": 0.5, "fog": 0.009, "tint": Color(0.58, 0.8, 1.0)},
	16: {"name": "SNOWFALL VILLAGE", "kind": "village", "elev": 1.0, "amp": 1.5, "mtn": 0.0, "val": 0.0, "ice": 0.1, "fog": 0.01, "tint": Color(0.98, 0.96, 1.0)},
	17: {"name": "GLACIER FORTRESS", "kind": "fortress", "elev": 16.0, "amp": 4.0, "mtn": 25.0, "val": 0.0, "ice": 0.2, "fog": 0.006, "tint": Color(0.72, 0.84, 1.0)},
	18: {"name": "SILENT WASTELAND", "kind": "waste", "elev": 0.0, "amp": 1.5, "mtn": 0.0, "val": 0.0, "ice": 0.15, "fog": 0.012, "tint": Color(0.92, 0.92, 0.9)},
	19: {"name": "FROZEN LAKES", "kind": "lakes", "elev": -1.0, "amp": 0.6, "mtn": 0.0, "val": 0.0, "ice": 0.85, "fog": 0.006, "tint": Color(0.68, 0.9, 1.0)},
	20: {"name": "SHADOW GLACIER", "kind": "shadow", "elev": 20.0, "amp": 14.0, "mtn": 85.0, "val": 0.0, "ice": 0.5, "fog": 0.012, "tint": Color(0.5, 0.58, 0.8)},
	21: {"name": "TITAN RANGE", "kind": "range", "elev": 30.0, "amp": 12.0, "mtn": 130.0, "val": 10.0, "ice": 0.3, "fog": 0.009, "tint": Color(0.74, 0.82, 0.98)},
	22: {"name": "WINDSWEPT PLAINS", "kind": "plains", "elev": 0.0, "amp": 1.8, "mtn": 0.0, "val": 0.0, "ice": 0.1, "fog": 0.008, "tint": Color(0.96, 0.97, 1.0)},
	23: {"name": "POLAR HIGHLANDS", "kind": "highlands", "elev": 18.0, "amp": 8.0, "mtn": 40.0, "val": 8.0, "ice": 0.25, "fog": 0.006, "tint": Color(0.8, 0.9, 1.0)},
	24: {"name": "SERAC FIELD", "kind": "icefield", "elev": 2.0, "amp": 3.0, "mtn": 15.0, "val": 6.0, "ice": 0.95, "fog": 0.007, "tint": Color(0.64, 0.86, 1.0)},
	25: {"name": "ECHO GORGE", "kind": "gorge", "elev": 8.0, "amp": 6.0, "mtn": 60.0, "val": 45.0, "ice": 0.3, "fog": 0.008, "tint": Color(0.7, 0.82, 0.98)},
}

static func center(id: int) -> Vector2:
	for row in ROWS:
		for col in COLS:
			if GRID[row][col] == id:
				return ORIGIN + Vector2(col + 0.5, row + 0.5) * ZONE
	return Vector2.ZERO

static func zone_ids() -> Array:
	return INFO.keys()

## Zone number at a world position, 0 outside the map.
static func zone_at(x: float, z: float) -> int:
	var col := floori((x - ORIGIN.x) / ZONE)
	var row := floori((z - ORIGIN.y) / ZONE)
	if col < 0 or col >= COLS or row < 0 or row >= ROWS:
		return 0
	return GRID[row][col]

static func bounds() -> Rect2:
	return Rect2(ORIGIN, Vector2(COLS, ROWS) * ZONE)

## Distance from a point to the middle of the zone cell it stands in.
static func poi_distance(x: float, z: float) -> float:
	var col := clampi(floori((x - ORIGIN.x) / ZONE), 0, COLS - 1)
	var row := clampi(floori((z - ORIGIN.y) / ZONE), 0, ROWS - 1)
	var middle := ORIGIN + Vector2(col + 0.5, row + 0.5) * ZONE
	return Vector2(x, z).distance_to(middle)

## Distance from a point to the outside of the circular POI perimeter (0 inside it).
static func poi_gap(position_xz: Vector2, id: int) -> float:
	# POIs use a radial footprint, never a square cell. The result is distance
	# outside the compound perimeter and is used for the small rock-clearance margin.
	return maxf(position_xz.distance_to(center(id)) - POI_HALF, 0.0)
