extends SceneTree

## Terrain checks that need the real FastNoiseLite: determinism, borders, collision, no trees.
## godot --headless --path . -s res://tests/terrain/terrain_test.gd

const TerrainHeight = preload("res://systems/terrain/terrain_generation/terrain_height.gd")
const Config = preload("res://systems/world/world_generation/world_config.gd")
const Chunk = preload("res://systems/terrain/terrain_manager/terrain_chunk.gd")
const Manager = preload("res://systems/terrain/terrain_manager/terrain_manager.gd")

var _failures: Array[String] = []

func _check(name: String, condition: bool, detail: String = "") -> void:
	if condition:
		print("ok   ", name)
	else:
		_failures.append(name + " " + detail)
		print("FAIL ", name, " ", detail)

func _initialize() -> void:
	# the same point always has the same height
	_check("height is deterministic", TerrainHeight.height(123.4, -567.8) == TerrainHeight.height(123.4, -567.8))
	# sane range and no NaN over the whole world
	var lowest := 1e9
	var highest := -1e9
	var steep := 0
	var total := 0
	for ix in range(-6000, 6001, 150):
		for iz in range(-6000, 6001, 150):
			var h := TerrainHeight.height(ix, iz)
			if is_nan(h) or is_inf(h):
				_failures.append("bad height at %d,%d" % [ix, iz])
				continue
			lowest = minf(lowest, h)
			highest = maxf(highest, h)
			total += 1
			if minf(absf(ix), absf(iz)) < 5250.0 and TerrainHeight.normal_y(ix, iz) < 0.7:
				steep += 1
	_check("heights are finite everywhere", _failures.is_empty())
	_check("terrain has relief (%.0f..%.0f m)" % [lowest, highest], highest - lowest > 40.0 and highest < 520.0 and lowest > -60.0)
	_check("most interior ground is walkable (%d%% steeper than 45 degrees)" % (100 * steep / total), steep * 100 / total < 15)
	_check("perimeter mountain rises above the playable interior", TerrainHeight.height(5900.0, 0.0) > TerrainHeight.height(5000.0, 0.0) + 100.0)
	# build two neighbouring chunks completely and compare the shared border
	var left := Chunk.new()
	left.setup(Vector2i(0, 0), 0)
	var right := Chunk.new()
	right.setup(Vector2i(1, 0), 0)
	root.add_child(left)
	root.add_child(right)
	while left.needs_work():
		left.work(1000000)
	while right.needs_work():
		right.work(1000000)
	_check("chunk is solid after building", left.is_solid() and right.is_solid())
	var a: PackedVector3Array = left._ground.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var b: PackedVector3Array = right._ground.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var n: int = Config.LOD_CELLS[0]
	var worst := 0.0
	for j in n + 1:
		worst = maxf(worst, absf(a[j * (n + 1) + n].y - b[j * (n + 1)].y))
	_check("neighbouring chunks meet exactly (max gap %.6f m)" % worst, worst < 0.0001)
	# the mesh really is the height function
	var mid: Vector3 = a[16 * (n + 1) + 16]
	_check("mesh follows the height function", absf(mid.y - TerrainHeight.height(mid.x, mid.z)) < 0.001)
	# LOD1 shares its vertices with LOD0 (no cracks except the hidden skirts)
	var far := Chunk.new()
	far.setup(Vector2i(0, 0), 1)
	root.add_child(far)
	while far.needs_work():
		far.work(1000000)
	_check("far chunk has no collision", not far.collision_ready)
	var f: PackedVector3Array = far._ground.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var m: int = Config.LOD_CELLS[1]
	_check("far chunk corner matches near chunk corner", absf(f[0].y - a[0].y) < 0.0001 and absf(f[m].y - a[n].y) < 0.0001)
	# no trees anywhere in what the chunk grew
	var trees := 0
	for node in left.find_children("*", "", true, false):
		var lowered := String(node.name).to_lower()
		if lowered.contains("fir") or lowered.contains("tree") or lowered.contains("pine"):
			trees += 1
	_check("no trees in chunk", trees == 0)
	# streaming work must be prioritized toward the plane's look-ahead point
	var priority_manager := Manager.new()
	priority_manager._focus = Vector2.ZERO
	priority_manager._build_focus = Vector2(1200.0, 0.0)
	var ahead := Chunk.new()
	ahead.coord = Vector2i(12, 0)
	var behind := Chunk.new()
	behind.coord = Vector2i(-12, 0)
	_check("streaming prioritizes chunks ahead of the plane", priority_manager._nearer(ahead, behind))
	priority_manager.free()
	# the manager loads around a point and reports solid ground
	var manager := Manager.new()
	root.add_child(manager)
	manager.configure(0)
	manager.stream_around(Vector3(0, 0, 0))
	var guard := 0
	while guard < 4000:
		manager._process(0.016)
		guard += 1
		if manager.is_solid(Vector3(0, 0, 0)):
			break
	_check("manager makes the ground under the player solid", manager.is_solid(Vector3(0, 0, 0)), "after %d frames" % guard)
	for failure in _failures:
		print("FAIL ", failure)
	print("terrain test: ", "PASSED" if _failures.is_empty() else "FAILED")
	quit(0 if _failures.is_empty() else 1)
