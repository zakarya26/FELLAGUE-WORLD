extends RefCounted

## Numbers shared by every part of the world and terrain system.
## The static check (tools/static_check.py) verifies these stay consistent.

const WORLD_SIZE := 12000.0         # metres per side; 144 km2 battle-royale arena
const HALF_SIZE := 6000.0
const CHUNK_SIZE := 100.0           # one terrain chunk = 100 x 100 m
const CHUNKS_PER_SIDE := 120        # WORLD_SIZE / CHUNK_SIZE
const BORDER_CHUNKS := 1            # extra ring outside the world: the cliffs that close it in
const MIN_CHUNK := -61              # -CHUNKS_PER_SIDE / 2 - BORDER_CHUNKS
const MAX_CHUNK := 60               #  CHUNKS_PER_SIDE / 2 - 1 + BORDER_CHUNKS

## Mesh detail per level of detail: grid cells along one chunk edge.
const LOD_CELLS := [32, 16, 8]
## Skirts hang below a chunk edge so two different levels of detail never show a crack.
const SKIRT_DEPTH := [5.0, 9.0, 14.0]

## Per quality setting (low, medium, high): how far each level of detail reaches, in metres.
## Level 0 has collision and ice details; level 1 is the distant mountains.
const LOD0_RADIUS := [150.0, 180.0, 230.0]
const LOD1_RADIUS := [330.0, 400.0, 520.0]
# The full-map base already draws the distant landform. Keep streamed overlay
# chunks close to the player; thousands of far chunks overwhelmed mobile GPUs.
const LOD2_RADIUS := [650.0, 900.0, 1250.0]
## Microseconds of terrain building allowed per frame.
const BUILD_BUDGET_USEC := [1800, 2600, 3800]
const UNLOAD_MARGIN := 180.0
const LOD_HYSTERESIS := 30.0

## Actors inside this POI-edge distance wait until the persistent zone finishes building.
const ZONE_LOAD_DISTANCE := 180.0
## Reserved for future POI activation hysteresis; current POI nodes remain persistent.
const ZONE_KEEP_DISTANCE := 260.0

static func chunk_of(x: float, z: float) -> Vector2i:
	return Vector2i(floori(x / CHUNK_SIZE), floori(z / CHUNK_SIZE))

static func in_world(x: float, z: float) -> bool:
	return absf(x) <= HALF_SIZE and absf(z) <= HALF_SIZE
