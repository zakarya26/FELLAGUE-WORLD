extends Node3D

## One 100 x 100 m piece of ground. Built in small slices (sample heights, shade
## vertices, finish mesh and collision, grow ice details) so a phone never stalls.
## Level 0: 3 m cells, collision and ice details. Level 1: 6 m cells. Level 2: 12.5 m cells for the far horizon.

const Config = preload("res://systems/world/world_generation/world_config.gd")
const TerrainHeight = preload("res://systems/terrain/terrain_generation/terrain_height.gd")
const Features = preload("res://systems/terrain/terrain_generation/terrain_features.gd")

const PHASE_HEIGHTS := 0
const PHASE_VERTICES := 1
const PHASE_FINISH := 2
const PHASE_FEATURES := 3
const PHASE_DONE := 4
const HEIGHT_ROWS := 8
const VERTEX_ROWS := 6
const FEATURES_PER_STEP := 2

static var _paint: ShaderMaterial

var coord: Vector2i = Vector2i.ZERO
var built_lod: int = -1          # level of detail currently shown
var target_lod: int = -1         # level of detail being built or wanted
var collision_ready: bool = false

var _phase: int = PHASE_DONE
var _row: int = 0
var _cells: int = 32
var _heights := PackedFloat32Array()
var _verts := PackedVector3Array()
var _normals := PackedVector3Array()
var _colors := PackedColorArray()
var _ground: MeshInstance3D
var _body: StaticBody3D
var _features: Node3D
var _plan: Array = []
var _plan_index: int = 0

static func material() -> ShaderMaterial:
	if _paint == null:
		_paint = ShaderMaterial.new()
		_paint.shader = load("res://systems/terrain/terrain_manager/antarctic_surface.gdshader") as Shader
	return _paint

func setup(chunk_coord: Vector2i, wanted_lod: int) -> void:
	coord = chunk_coord
	name = "Chunk_%d_%d" % [coord.x, coord.y]
	position = Vector3(coord.x * Config.CHUNK_SIZE, 0.0, coord.y * Config.CHUNK_SIZE)
	target_lod = wanted_lod
	_restart()

func needs_work() -> bool:
	return _phase != PHASE_DONE

## True once the ground here has full detail and collision.
func is_solid() -> bool:
	return built_lod == 0 and collision_ready

func request_lod(wanted: int) -> void:
	if wanted == target_lod:
		return
	target_lod = wanted
	if wanted == built_lod:
		_phase = PHASE_DONE      # cancel the rebuild: what is shown is already right
	else:
		_restart()

func _restart() -> void:
	_cells = Config.LOD_CELLS[target_lod]
	var stride := _cells + 3
	_heights.resize(stride * stride)
	var count := (_cells + 1) * (_cells + 1)
	_verts.resize(count)
	_normals.resize(count)
	_colors.resize(count)
	_row = 0
	_phase = PHASE_HEIGHTS

## Works until the time budget (microseconds) is used up; at least one slice runs.
func work(budget_usec: int) -> void:
	var start := Time.get_ticks_usec()
	while _phase != PHASE_DONE:
		_slice()
		if Time.get_ticks_usec() - start >= budget_usec:
			break

func _slice() -> void:
	match _phase:
		PHASE_HEIGHTS:
			_sample_heights()
		PHASE_VERTICES:
			_shade_vertices()
		PHASE_FINISH:
			_finish()
		PHASE_FEATURES:
			_grow_features()

func _sample_heights() -> void:
	var stride := _cells + 3
	var step := Config.CHUNK_SIZE / _cells
	var corner_x := coord.x * Config.CHUNK_SIZE
	var corner_z := coord.y * Config.CHUNK_SIZE
	var last := mini(_row + HEIGHT_ROWS, stride)
	for j in range(_row, last):
		for i in stride:
			_heights[j * stride + i] = TerrainHeight.height(corner_x + (i - 1) * step, corner_z + (j - 1) * step)
	_row = last
	if _row >= stride:
		_row = 0
		_phase = PHASE_VERTICES

func _shade_vertices() -> void:
	var n := _cells
	var stride := n + 3
	var step := Config.CHUNK_SIZE / n
	var corner_x := coord.x * Config.CHUNK_SIZE
	var corner_z := coord.y * Config.CHUNK_SIZE
	var last := mini(_row + VERTEX_ROWS, n + 1)
	for j in range(_row, last):
		for i in n + 1:
			var k := (j + 1) * stride + (i + 1)
			var h := _heights[k]
			# normals come from the shared height samples, so they match across chunk borders
			var normal := Vector3(_heights[k - 1] - _heights[k + 1], 2.0 * step, _heights[k - stride] - _heights[k + stride]).normalized()
			var at := j * (n + 1) + i
			_verts[at] = Vector3(i * step, h, j * step)
			_normals[at] = normal
			_colors[at] = TerrainHeight.color_at(corner_x + i * step, corner_z + j * step, h, normal.y)
	_row = last
	if _row >= n + 1:
		_phase = PHASE_FINISH

func _finish() -> void:
	var n := _cells
	var indices := PackedInt32Array()
	for j in n:
		for i in n:
			var a := j * (n + 1) + i
			var b := a + 1
			var c := a + (n + 1) + 1
			var d := a + (n + 1)
			indices.append_array(PackedInt32Array([a, b, c, a, c, d]))
	# skirts: a strip hanging below every edge hides cracks between levels of detail
	var depth: float = Config.SKIRT_DEPTH[target_lod]
	var edges: Array = [[], [], [], []]
	for i in n + 1:
		edges[0].append(i)
		edges[1].append(n * (n + 1) + i)
		edges[2].append(i * (n + 1))
		edges[3].append(i * (n + 1) + n)
	for edge: Array in edges:
		var drop: Array = []
		for index: int in edge:
			drop.append(_verts.size())
			_verts.append(_verts[index] - Vector3(0.0, depth, 0.0))
			_normals.append(_normals[index])
			_colors.append(_colors[index])
		for k in edge.size() - 1:
			indices.append_array(PackedInt32Array([edge[k], edge[k + 1], drop[k + 1], edge[k], drop[k + 1], drop[k]]))
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = _verts
	arrays[Mesh.ARRAY_NORMAL] = _normals
	arrays[Mesh.ARRAY_COLOR] = _colors
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	if _ground == null:
		_ground = MeshInstance3D.new()
		_ground.material_override = material()
		_ground.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_ground)
	_ground.mesh = mesh
	# collision only where someone can actually walk
	if target_lod == 0:
		var shape := CollisionShape3D.new()
		shape.shape = mesh.create_trimesh_shape()
		var fresh := StaticBody3D.new()
		fresh.add_child(shape)
		add_child(fresh)
		if _body != null:
			_body.queue_free()
		_body = fresh
		collision_ready = true
	else:
		if _body != null:
			_body.queue_free()
			_body = null
		collision_ready = false
	built_lod = target_lod
	# ice details only near the player
	if _features != null:
		_features.queue_free()
		_features = null
	if built_lod == 0:
		_features = Node3D.new()
		add_child(_features)
		_plan = Features.plan(coord)
		_plan_index = 0
		_phase = PHASE_FEATURES
	else:
		_phase = PHASE_DONE

func _grow_features() -> void:
	var done := 0
	while _plan_index < _plan.size() and done < FEATURES_PER_STEP:
		Features.spawn(_features, _plan[_plan_index])
		_plan_index += 1
		done += 1
	if _plan_index >= _plan.size():
		_phase = PHASE_DONE
