extends Node3D

## Streams the terrain: chunks near the player get full detail, collision and ice details;
## farther ones are cheap distant mountains; the rest do not exist at all.

const Config = preload("res://systems/world/world_generation/world_config.gd")
const Chunk = preload("res://systems/terrain/terrain_manager/terrain_chunk.gd")
const TerrainHeight = preload("res://systems/terrain/terrain_generation/terrain_height.gd")
const MapData = preload("res://systems/world/world_generation/map_data.gd")

var chunks: Dictionary = {}          # Vector2i -> Chunk
var quality: int = 1

var _jobs: Array = []
var _focus: Vector2 = Vector2.ZERO
var _build_focus: Vector2 = Vector2.ZERO
var _world_base: MeshInstance3D

func configure(quality_level: int) -> void:
	quality = clampi(quality_level, 0, 2)

func _ready() -> void:
	_build_continuous_world_base()

## One inexpensive full-map surface keeps all 144 km2 visible as a single landform.
## Streamed chunks overlay it with detailed geometry and player collision.
func _build_continuous_world_base() -> void:
	const CELLS := 160 # 75 m sampling across the 12 x 12 km map; smooth distant landform without a dense mobile mesh.
	var step: float = Config.WORLD_SIZE / float(CELLS)
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var colors := PackedColorArray()
	var indices := PackedInt32Array()
	vertices.resize((CELLS + 1) * (CELLS + 1))
	normals.resize(vertices.size())
	colors.resize(vertices.size())
	for z in range(CELLS + 1):
		for x in range(CELLS + 1):
			var wx: float = MapData.ORIGIN.x + x * step
			var wz: float = MapData.ORIGIN.y + z * step
			var h := TerrainHeight.height(wx, wz) - 0.35
			var index := z * (CELLS + 1) + x
			vertices[index] = Vector3(wx, h, wz)
	# Reuse the sampled vertex heights for normals instead of evaluating the full
	# procedural height field four extra times at every vertex during startup.
	# This base is the distant silhouette; nearby streamed chunks keep full shading.
	for z in range(CELLS + 1):
		for x in range(CELLS + 1):
			var left := z * (CELLS + 1) + maxi(x - 1, 0)
			var right := z * (CELLS + 1) + mini(x + 1, CELLS)
			var up := maxi(z - 1, 0) * (CELLS + 1) + x
			var down := mini(z + 1, CELLS) * (CELLS + 1) + x
			var normal := Vector3(vertices[left].y - vertices[right].y, 2.0 * step, vertices[up].y - vertices[down].y).normalized()
			var index := z * (CELLS + 1) + x
			normals[index] = normal
			var h := vertices[index].y + 0.35
			var altitude_tint := clampf((h - 80.0) / 180.0, 0.0, 1.0)
			colors[index] = Color(0.89, 0.94, 0.99).lerp(Color(0.78, 0.87, 0.97), altitude_tint)
	for z in CELLS:
		for x in CELLS:
			var a := z * (CELLS + 1) + x
			var b := a + 1
			var d := a + CELLS + 1
			var c := d + 1
			indices.append_array(PackedInt32Array([a, b, c, a, c, d]))
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	_world_base = MeshInstance3D.new()
	_world_base.name = "ContinuousWorldBase_12km"
	_world_base.mesh = mesh
	# own copy of the shared material, so the hole never affects the streamed chunks
	_world_base.material_override = Chunk.material().duplicate()
	_world_base.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_world_base)

## Call a few times a second with the player's (or the plane's) position.
func stream_around(at: Vector3, look_ahead: Vector3 = Vector3.ZERO) -> void:
	_focus = Vector2(at.x, at.z)
	_build_focus = _focus + Vector2(look_ahead.x, look_ahead.z)
	var size := Config.CHUNK_SIZE
	var near_reach: float = Config.LOD0_RADIUS[quality]
	var mid_reach: float = Config.LOD1_RADIUS[quality]
	var far_reach: float = Config.LOD2_RADIUS[quality]
	var span := int(ceil((far_reach + size) / size))
	var centre := Config.chunk_of(_build_focus.x, _build_focus.y)
	for cz in range(maxi(centre.y - span, Config.MIN_CHUNK), mini(centre.y + span, Config.MAX_CHUNK) + 1):
		for cx in range(maxi(centre.x - span, Config.MIN_CHUNK), mini(centre.x + span, Config.MAX_CHUNK) + 1):
			var coord := Vector2i(cx, cz)
			var middle := Vector2((cx + 0.5) * size, (cz + 0.5) * size)
			var d := middle.distance_to(_build_focus)
			var wanted := -1
			if d < near_reach:
				wanted = 0
			elif d < mid_reach:
				wanted = 1
			elif d < far_reach:
				wanted = 2
			var chunk: Chunk = chunks.get(coord)
			if chunk == null:
				if wanted >= 0:
					chunk = Chunk.new()
					chunk.setup(coord, wanted)
					chunks[coord] = chunk
					add_child(chunk)
			elif wanted == 0:
				chunk.request_lod(0)
			elif wanted >= 0 and wanted > chunk.target_lod and not (chunk.target_lod == 0 and d < near_reach + Config.LOD_HYSTERESIS):
				chunk.request_lod(wanted)
			elif wanted >= 0 and wanted < chunk.target_lod:
				chunk.request_lod(wanted)
	# let go of chunks that fell far behind
	for coord: Vector2i in chunks.keys():
		var chunk: Chunk = chunks[coord]
		var middle := Vector2((coord.x + 0.5) * size, (coord.y + 0.5) * size)
		if middle.distance_to(_focus) > far_reach + Config.UNLOAD_MARGIN:
			chunks.erase(coord)
			chunk.queue_free()
	_jobs.clear()
	for chunk: Chunk in chunks.values():
		if chunk.needs_work():
			_jobs.append(chunk)
	_jobs.sort_custom(_nearer)

func _nearer(a: Chunk, b: Chunk) -> bool:
	return _chunk_distance(a) < _chunk_distance(b)

func _chunk_distance(chunk: Chunk) -> float:
	# Build toward the look-ahead point (the plane's projected path), not behind it.
	# _focus remains the real position and is still used for unloading stale chunks.
	var size := Config.CHUNK_SIZE
	return Vector2((chunk.coord.x + 0.5) * size, (chunk.coord.y + 0.5) * size).distance_to(_build_focus)

## The 75 m base can rise above the real ground in hollows and bury characters in
## false snow. Cut it away as far as streamed chunks are actually built.
func _update_base_hole() -> void:
	var radius := 250.0
	var size := Config.CHUNK_SIZE
	if chunks.is_empty():
		radius = 0.0
	for chunk: Chunk in chunks.values():
		if chunk.built_lod < 0:
			var corner := Vector2(chunk.coord.x, chunk.coord.y) * size
			radius = minf(radius, _focus.distance_to(_focus.clamp(corner, corner + Vector2(size, size))))
	var paint := _world_base.material_override as ShaderMaterial
	paint.set_shader_parameter("hole_center", _focus)
	paint.set_shader_parameter("hole_radius", radius)

func _process(_delta: float) -> void:
	_update_base_hole()
	if _jobs.is_empty():
		return
	var remaining: int = Config.BUILD_BUDGET_USEC[quality]
	var start := Time.get_ticks_usec()
	while not _jobs.is_empty():
		var chunk: Chunk = _jobs[0]
		if not is_instance_valid(chunk) or chunk.is_queued_for_deletion():
			_jobs.pop_front()
			continue
		chunk.work(maxi(remaining - int(Time.get_ticks_usec() - start), 500))
		if not chunk.needs_work():
			_jobs.pop_front()
		if Time.get_ticks_usec() - start >= remaining:
			break

## True when the ground under this position has full detail and collision.
func is_solid(at: Vector3) -> bool:
	if not Config.in_world(at.x, at.z):
		return true
	var chunk: Chunk = chunks.get(Config.chunk_of(at.x, at.z))
	return chunk != null and chunk.is_solid()
