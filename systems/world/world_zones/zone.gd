class_name Zone
extends Node3D

## One zone's points of interest: buildings, props and loot, laid out around the
## middle of its 2400 x 2400 m region according to its kind. The ground itself belongs
## to the terrain system (scripts/world/). Built over several frames so the phone
## never stalls. There are no trees in this world.

const MapData = preload("res://systems/world/world_generation/map_data.gd")
const TerrainHeight = preload("res://systems/terrain/terrain_generation/terrain_height.gd")
const BuildingInterior = preload("res://systems/world/world_zones/building_interior.gd")
const Weapons = preload("res://systems/combat/weapons/weapons.gd")
const WorldConfig = preload("res://systems/world/world_generation/world_config.gd")
const AUTHORED_REGIONS := {
	1: preload("res://scenes/regions/authored/region_01.tscn"),
	2: preload("res://scenes/regions/authored/region_02.tscn"),
	3: preload("res://scenes/regions/authored/region_03.tscn"),
	4: preload("res://scenes/regions/authored/region_04.tscn"),
	5: preload("res://scenes/regions/authored/region_05.tscn"),
	6: preload("res://scenes/regions/authored/region_06.tscn"),
	7: preload("res://scenes/regions/authored/region_07.tscn"),
	8: preload("res://scenes/regions/authored/region_08.tscn"),
	9: preload("res://scenes/regions/authored/region_09.tscn"),
	10: preload("res://scenes/regions/authored/region_10.tscn"),
	11: preload("res://scenes/regions/authored/region_11.tscn"),
	12: preload("res://scenes/regions/authored/region_12.tscn"),
	13: preload("res://scenes/regions/authored/region_13.tscn"),
	14: preload("res://scenes/regions/authored/region_14.tscn"),
	15: preload("res://scenes/regions/authored/region_15.tscn"),
	16: preload("res://scenes/regions/authored/region_16.tscn"),
	17: preload("res://scenes/regions/authored/region_17.tscn"),
	18: preload("res://scenes/regions/authored/region_18.tscn"),
	19: preload("res://scenes/regions/authored/region_19.tscn"),
	20: preload("res://scenes/regions/authored/region_20.tscn"),
	21: preload("res://scenes/regions/authored/region_21.tscn"),
	22: preload("res://scenes/regions/authored/region_22.tscn"),
	23: preload("res://scenes/regions/authored/region_23.tscn"),
	24: preload("res://scenes/regions/authored/region_24.tscn"),
	25: preload("res://scenes/regions/authored/region_25.tscn")
}
const PROPS := {
	"hut": preload("res://assets/environment/shelters/polar_habitat.glb"),
	"shards": preload("res://assets/environment/ice/ice_shards.glb"), "core": preload("res://assets/environment/shelters/core.glb"),
	"glacier": preload("res://assets/environment/ice/glacier.glb"), "cave": preload("res://assets/environment/caves/cave.glb"),
	"lake": preload("res://assets/environment/lakes/lake.glb"), "crate": preload("res://assets/environment/props/crate.glb"),
	"barrel": preload("res://assets/environment/props/barrel.glb"),
	"container_red": preload("res://assets/environment/props/container_red.glb"), "container_blue": preload("res://assets/environment/props/container_blue.glb"),
	"tower": preload("res://assets/environment/shelters/tower.glb"), "wall": preload("res://assets/environment/props/snow_wall.glb"),
	"hangar": preload("res://assets/environment/facilities/research_hangar.glb"),
	"barracks": preload("res://assets/environment/facilities/polar_barracks.glb"),
	"radar": preload("res://assets/environment/facilities/polar_radar_station.glb"),
	"fuel_depot": preload("res://assets/environment/facilities/cryogenic_fuel_depot.glb"),
	"field_lab": preload("res://assets/environment/facilities/field_laboratory.glb"),
	"comms": preload("res://assets/environment/facilities/communications_hub.glb"),
	"geothermal": preload("res://assets/environment/facilities/geothermal_plant.glb"),
	"ice_plant": preload("res://assets/environment/facilities/ice_processing_plant.glb"),
	"greenhouse": preload("res://assets/environment/facilities/polar_greenhouse.glb"),
}
## Props that must never be spawned (trees were removed from the world on purpose).
## These gameplay/decorative assets are retained, but are not auto-distributed.
## They will be placed manually at authored locations in a later world pass.
const RESERVED_FOR_AUTHORED_PLACEMENT := ["rock", "shards", "crate", "barrel", "container_red", "container_blue"]
const FORBIDDEN_PROPS := ["fir", "tree", "pine", "spruce", "conifer", "birch", "oak", "rock", "snow_rock", "stone", "boulder", "pebble"]
const LOOT := {
	"ammo_box": preload("res://assets/environment/props/ammo_box.glb"), "heatpack": preload("res://assets/environment/props/heatpack.glb"),
	"medkit": preload("res://assets/environment/props/medkit.glb"),
	"backpack1": preload("res://assets/equipment/backpack_small.glb"), "backpack2": preload("res://assets/equipment/backpack_large.glb"),
}
## Weighted by repetition: about half weapons (common rifles/SMGs, rarer sniper), the rest
## ammo, healing, heat and backpacks (the large one is rare).
const LOOT_TABLE := ["ak", "smg", "ak", "smg", "shotgun", "pistol", "pistol", "sniper", "shotgun", "ak", "smg", "pistol",
	"ammo_box", "ammo_box", "ammo_box", "ammo_box", "ammo_box", "medkit", "medkit", "medkit", "medkit",
	"heatpack", "heatpack", "heatpack", "backpack1", "backpack1", "backpack1", "backpack2"]
const NAMES := {"ammo_box": "ذخيرة", "heatpack": "مدفأة", "medkit": "علاج", "backpack1": "حقيبة ظهر صغيرة", "backpack2": "حقيبة ظهر كبيرة"}

var id: int = 1
var info: Dictionary
var middle: Vector2
var ready_to_use: bool = false
var huts: Array = []        # [x, z, yaw]
var caves: Array = []       # [x, z]
var lakes: Array = []       # [x, z, radius]
var doors: Array = []
var vaults: Array = []      # [centre, normal, height, half width]

var _rng := RandomNumberGenerator.new()
var _step: int = 0
var _taken: Array[Dictionary] = []

func setup(zone_id: int) -> void:
	id = zone_id
	info = MapData.INFO[id]
	middle = MapData.center(id)
	_rng.seed = id * 7919
	name = "Zone%02d" % id

## One slice of work per call; returns true when the zone is finished.
func build_next() -> bool:
	match _step:
		0:
			# Register authored buildings before procedural placement so later
			# facilities, huts and cover respect their real footprints.
			_build_region_identity()
		1:
			_layout()
		2:
			_reinforce_regional_compound()
		3:
			_spawn_loot()
			ready_to_use = true
	_step += 1
	return _step > 3

# ------------------------------------------------------------------ props
func _spot(radius: float, spacing: float = 0.0) -> Vector2:
	# Never fall back to an unchecked random point: dense POIs must omit an
	# optional prop rather than place it inside another prop or its collision.
	for attempt in 96:
		var local := Vector2(_rng.randf_range(-radius, radius), _rng.randf_range(-radius, radius))
		var clear := true
		for reservation in _taken:
			var other: Vector2 = reservation["point"]
			var required: float = maxf(spacing, float(reservation["clearance"]))
			if other.distance_to(local) < required:
				clear = false
				break
		if clear:
			_reserve_local(local, spacing)
			return local
	return Vector2(INF, INF)

func _reserve_local(local: Vector2, clearance: float) -> void:
	# A fixed-layout structure also reserves its footprint for later scatter passes.
	for reservation in _taken:
		if reservation["point"].distance_to(local) < 0.1:
			reservation["clearance"] = maxf(float(reservation["clearance"]), clearance)
			return
	_taken.append({"point": local, "clearance": clearance})

func _spot_found(local: Vector2) -> bool:
	return is_finite(local.x) and is_finite(local.y)

func _scaled(local: Vector2) -> Vector2:
	return local * MapData.POI_SCALE

func _y(local: Vector2) -> float:
	var at := _scaled(local)
	return TerrainHeight.height(middle.x + at.x, middle.y + at.y)

## shape: "" none, "tri" exact mesh, "cyl" r,h in size.x,size.y, "box" size
func _put(key: String, local: Vector2, yaw: float = 0.0, shape: String = "", size: Vector3 = Vector3.ONE, lift: float = 0.0) -> Node3D:
	if key in RESERVED_FOR_AUTHORED_PLACEMENT or key in FORBIDDEN_PROPS or not PROPS.has(key):
		return null
	var model := PROPS[key].instantiate() as Node3D
	var at := _scaled(local)
	model.position = Vector3(middle.x + at.x, _y(local) + lift, middle.y + at.y)
	model.rotation.y = yaw
	add_child(model)
	if shape == "tri":
		for node in model.find_children("*", "MeshInstance3D", true, false):
			var visual := node as MeshInstance3D
			var body := StaticBody3D.new()
			var collision := CollisionShape3D.new()
			collision.shape = visual.mesh.create_trimesh_shape()
			body.add_child(collision)
			visual.add_child(body)
	elif shape == "cyl" or shape == "box":
		var body := StaticBody3D.new()
		var collision := CollisionShape3D.new()
		if shape == "cyl":
			var cylinder := CylinderShape3D.new()
			cylinder.radius = size.x
			cylinder.height = size.y
			collision.shape = cylinder
			collision.position.y = size.y * 0.5
		else:
			var box := BoxShape3D.new()
			box.size = size
			collision.shape = box
			collision.position.y = size.y * 0.5
		body.add_child(collision)
		model.add_child(body)
	return model

func _hut(local: Vector2, yaw: float) -> void:
	_reserve_local(local, 22.0)
	var hut := _put("hut", local, yaw)
	if hut == null:
		return
	var low := minf(_y(local + Vector2(4, 3).rotated(-yaw)), minf(_y(local + Vector2(-4, 3).rotated(-yaw)), minf(_y(local + Vector2(4, -3).rotated(-yaw)), _y(local + Vector2(-4, -3).rotated(-yaw)))))
	hut.position.y = low - 0.1
	var at := _scaled(local)
	huts.append([middle.x + at.x, middle.y + at.y, rad_to_deg(yaw)])
	BuildingInterior.attach(hut, "hut", doors)
	for window: Array in [[Vector3(0, 0.1, -3), Vector3(0, 0, 1)], [Vector3(4, 0.1, 0), Vector3(1, 0, 0)], [Vector3(-4, 0.1, 0), Vector3(1, 0, 0)]]:
		vaults.append([hut.transform * Vector3(window[0]), hut.transform.basis * Vector3(window[1]), 0.62, 0.8])

var _loot_spots: Array = []

func _huts(count: int, radius: float, spacing: float = 22.0) -> void:
	for i in count:
		var at := _spot(radius, spacing)
		if not _spot_found(at):
			continue
		_hut(at, _rng.randi_range(0, 3) * PI / 2.0)

func _facility_foundation(key: String, local: Vector2, yaw: float) -> void:
	# A real, visible concrete service apron is built beneath each major facility.
	# It sits just above the levelled POI surface and deliberately has no raised
	# collider, so it cannot create a step or snag the mobile character capsule.
	var footprint := Vector2(22.0, 18.0)
	match key:
		"hangar": footprint = Vector2(46.0, 34.0)
		"barracks": footprint = Vector2(30.0, 24.0)
		"radar": footprint = Vector2(22.0, 22.0)
		"fuel_depot": footprint = Vector2(28.0, 24.0)
		"field_lab": footprint = Vector2(30.0, 25.0)
		"comms": footprint = Vector2(27.0, 23.0)
		"geothermal": footprint = Vector2(34.0, 28.0)
		"ice_plant": footprint = Vector2(36.0, 29.0)
		"greenhouse": footprint = Vector2(32.0, 24.0)
	var slab := MeshInstance3D.new()
	slab.name = "%s_ConcreteFoundation" % key.capitalize()
	var mesh := BoxMesh.new()
	mesh.size = Vector3(footprint.x, 0.22, footprint.y)
	slab.mesh = mesh
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.30, 0.35, 0.39)
	material.roughness = 0.96
	material.metallic = 0.0
	slab.material_override = material
	var at := _scaled(local)
	slab.position = Vector3(middle.x + at.x, _y(local) + 0.06, middle.y + at.y)
	slab.rotation.y = yaw
	slab.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(slab)

func _facility(key: String, local: Vector2, yaw: float = 0.0, clearance: float = 38.0) -> void:
	# Reserve the full footprint, then construct a concrete apron and the actual
	# imported facility model. Later scatter passes cannot occupy this compound.
	_reserve_local(local, clearance)
	_facility_foundation(key, local, yaw)
	var building := _put(key, local, yaw)
	if building != null:
		BuildingInterior.attach(building, key, doors)

func _scatter(key: String, count: int, radius: float, shape: String = "", size: Vector3 = Vector3.ONE, spacing: float = 6.0) -> void:
	if key in RESERVED_FOR_AUTHORED_PLACEMENT:
		return
	for i in count:
		var at := _spot(radius, spacing)
		if not _spot_found(at):
			continue
		_put(key, at, _rng.randf() * TAU, shape, size)
		if key == "crate" or key == "container_red" or key == "container_blue":
			_loot_spots.append([Vector3(middle.x + _scaled(at).x, _y(at) + 0.5, middle.y + _scaled(at).y + 1.6), LOOT_TABLE[_rng.randi() % LOOT_TABLE.size()]])

func _wall_line(from: Vector2, to: Vector2) -> void:
	var length := from.distance_to(to)
	var yaw := atan2(-(to.y - from.y), to.x - from.x)
	for k in int(length / 6.0):
		var at := from.lerp(to, (k + 0.5) * 6.0 / length)
		_reserve_local(at, 26.0)
		_put("glacier", at, yaw, "box", Vector3(20, 6, 3))

func _lake(local: Vector2, radius: float, danger: float = 1.0) -> void:
	# Small frozen ponds use thin ice. The ground remains solid; the hazard is gameplay exposure.
	var model := _put("lake", local, 0.0, "", Vector3.ONE, 0.04)
	if model == null:
		return
	model.scale = Vector3(radius / 17.0 * MapData.POI_SCALE, 1.0, radius / 17.0 * MapData.POI_SCALE)
	_drape_lake(model)
	var at := _scaled(local)
	lakes.append([middle.x + at.x, middle.y + at.y, radius * MapData.POI_SCALE, clampf(danger, 0.0, 1.0), 1.0 if danger > 0.0 else 0.0])
	_reserve_local(local, radius + 5.0)

## Height of the walkable LOD0 triangles (the collider), not the smooth noise.
func _mesh_height(x: float, z: float) -> float:
	var step := WorldConfig.CHUNK_SIZE / float(WorldConfig.LOD_CELLS[0])
	var x0 := floorf(x / step) * step
	var z0 := floorf(z / step) * step
	var fx := (x - x0) / step
	var fz := (z - z0) / step
	var a := TerrainHeight.height(x0, z0)
	var c := TerrainHeight.height(x0 + step, z0 + step)
	if fx >= fz:
		var b := TerrainHeight.height(x0 + step, z0)
		return a + (b - a) * fx + (c - b) * fz
	var d := TerrainHeight.height(x0, z0 + step)
	return a + (c - d) * fx + (d - a) * fz

## A flat ice disc floats above the hollows, so feet sink into it. Lay the ice on the ground.
func _drape_lake(model: Node3D) -> void:
	var found := model.find_children("*", "MeshInstance3D", true, false)
	if found.is_empty():
		return
	var visual := found[0] as MeshInstance3D
	var ice := visual.mesh.surface_get_material(0).duplicate() as BaseMaterial3D
	ice.cull_mode = BaseMaterial3D.CULL_DISABLED
	var size := model.scale.x
	var radius := 17.0 * size
	var middle_xz := Vector2(model.position.x, model.position.z)
	var cell := WorldConfig.CHUNK_SIZE / float(WorldConfig.LOD_CELLS[0]) / 4.0
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j in range(floori((middle_xz.y - radius) / cell), ceili((middle_xz.y + radius) / cell)):
		for i in range(floori((middle_xz.x - radius) / cell), ceili((middle_xz.x + radius) / cell)):
			var a := Vector2(i, j) * cell
			var b := a + Vector2(cell, 0.0)
			var c := a + Vector2(cell, cell)
			var d := a + Vector2(0.0, cell)
			for triangle: Array in [[a, b, c], [a, c, d]]:
				if ((triangle[0] + triangle[1] + triangle[2]) / 3.0).distance_to(middle_xz) > radius:
					continue
				for point: Vector2 in triangle:
					var offset := (point - middle_xz).limit_length(radius)
					var spot := middle_xz + offset
					tool.set_normal(Vector3.UP)
					tool.set_uv(offset / (radius * 2.0) + Vector2(0.5, 0.5))
					var y := _mesh_height(spot.x, spot.y) + 0.02 - model.position.y
					tool.add_vertex(Vector3(offset.x / size, y, offset.y / size))
	tool.generate_tangents()
	tool.set_material(ice)
	visual.transform = Transform3D.IDENTITY
	visual.mesh = tool.commit()

func _towers(count: int, radius: float) -> void:
	for i in count:
		var at := _spot(radius, 24.0)
		if not _spot_found(at):
			continue
		_put("tower", at, _rng.randf() * TAU, "box", Vector3(3.0, 9.0, 3.0))

func _caves(points: Array) -> void:
	for p: Vector2 in points:
		_reserve_local(p, 20.0)
		_put("cave", p, _rng.randf() * TAU, "tri", Vector3.ONE, -0.5)
		var at := _scaled(p)
		caves.append([middle.x + at.x, middle.y + at.y])


## Build a low-profile road strip over the levelled POI ground.
## Roads are visual-only: the terrain remains the authoritative walkable collider.
func _road_polyline(points: Array, width: float = 1.6) -> void:
	if points.size() < 2:
		return
	var mesh := ArrayMesh.new()
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	for i in range(points.size() - 1):
		var a: Vector2 = points[i]
		var b: Vector2 = points[i + 1]
		var delta := b - a
		if delta.length_squared() < 0.01:
			continue
		var side := Vector2(-delta.y, delta.x).normalized() * width * 0.5
		var corners: Array[Vector2] = [a + side, a - side, b - side, b + side]
		var base := vertices.size()
		for corner in corners:
			var at := _scaled(corner)
			vertices.append(Vector3(middle.x + at.x, _y(corner) + 0.12, middle.y + at.y))
			normals.append(Vector3.UP)
		indices.append_array(PackedInt32Array([base, base + 1, base + 2, base, base + 2, base + 3]))
	if vertices.is_empty():
		return
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = indices
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var road := MeshInstance3D.new()
	road.name = "POIRoadNetwork"
	road.mesh = mesh
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.22, 0.28, 0.34)
	material.roughness = 0.94
	material.metallic = 0.0
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	road.material_override = material
	add_child(road)

func _build_road_network(kind: String) -> void:
	match kind:
		"core":
			_road_polyline([Vector2(0, 0), Vector2(0, -82), Vector2(0, -86)])
			_road_polyline([Vector2(0, 0), Vector2(82, 0), Vector2(86, 0)])
			_road_polyline([Vector2(0, 0), Vector2(-82, 0), Vector2(-86, 0)])
			_road_polyline([Vector2(0, 0), Vector2(0, 82), Vector2(0, 86)])
			_road_polyline([Vector2(0, 0), Vector2(-70, -34)], 2.0)
			_road_polyline([Vector2(0, 0), Vector2(70, -34)], 2.0)
			_road_polyline([Vector2(0, 0), Vector2(-70, 70)], 2.0)
		"citadel", "fortress":
			_road_polyline([Vector2(0, 0), Vector2(0, -92)])
			_road_polyline([Vector2(0, 0), Vector2(92, 0)])
			_road_polyline([Vector2(0, 0), Vector2(0, 92)])
			_road_polyline([Vector2(0, 0), Vector2(-92, 0)])
			_road_polyline([Vector2(-86, -86), Vector2(-86, 86), Vector2(86, 86), Vector2(86, -86), Vector2(-86, -86)], 1.3)
		"outpost", "harbor":
			_road_polyline([Vector2(-86, 0), Vector2(0, 0), Vector2(86, 0)])
			_road_polyline([Vector2(0, -86), Vector2(0, 0), Vector2(0, 86)])
		"village":
			for z in [-72.0, 0.0, 72.0]:
				_road_polyline([Vector2(-86, z), Vector2(0, z), Vector2(86, z)], 1.3)
			for x in [-72.0, 0.0, 72.0]:
				_road_polyline([Vector2(x, -86), Vector2(x, 0), Vector2(x, 86)], 1.3)
		_:
			# Every other settlement/outpost receives an actual connected access
			# network rather than leaving its placed structures isolated on snow.
			var phase := float(id % 4) * PI * 0.5
			var north := Vector2.from_angle(phase + PI * 0.5) * 86.0
			var east := Vector2.from_angle(phase) * 86.0
			var south := -north
			var west := -east
			_road_polyline([north, Vector2.ZERO, south], 1.7)
			_road_polyline([west, Vector2.ZERO, east], 1.7)

func _layout() -> void:
	match String(info["kind"]):
		"core":
			_reserve_local(Vector2.ZERO, 30.0)
			_put("core", Vector2.ZERO, 0.0, "tri")
			for k in 5:
				var a := TAU * k / 5.0 + 0.3
				_hut(Vector2(cos(a), sin(a)) * 38.0, snappedf(a + PI / 2.0, PI / 2.0))
			_facility("hangar", Vector2(0, 70), 0.0, 48.0)
			_facility("barracks", Vector2(-70, -34), PI / 2.0, 34.0)
			_facility("radar", Vector2(70, -34), -PI / 2.0, 28.0)
			_facility("fuel_depot", Vector2(-70, 70), 0.0, 34.0)
			_scatter("crate", 6, 60.0, "box", Vector3(1.0, 1.1, 1.0))
			_scatter("barrel", 5, 60.0, "cyl", Vector3(0.42, 1.1, 0.42))
			_scatter("wall", 5, 55.0, "tri")
		"citadel":
			for s in [-1.0, 1.0]:
				_wall_line(Vector2(-50, 50 * s), Vector2(-12, 50 * s)); _wall_line(Vector2(12, 50 * s), Vector2(50, 50 * s))
				_wall_line(Vector2(50 * s, -50), Vector2(50 * s, -12)); _wall_line(Vector2(50 * s, 12), Vector2(50 * s, 50))
			for c in [Vector2(-50, -50), Vector2(50, -50), Vector2(-50, 50), Vector2(50, 50)]:
				_reserve_local(c, 20.0)
				_put("tower", c, 0.0, "box", Vector3(3, 9, 3))
			_reserve_local(Vector2.ZERO, 30.0)
			_put("core", Vector2(0, 0), 0.0, "tri")
			_huts(3, 36.0, 24.0)
			_facility("radar", Vector2(0, -78), 0.0, 28.0)
			_scatter("container_blue", 3, 40.0, "box", Vector3(2.4, 2.6, 6.0), 16.0)
			_scatter("crate", 7, 58.0, "box", Vector3(1.0, 1.1, 1.0), 9.0)
			_scatter("barrel", 5, 58.0, "cyl", Vector3(0.42, 1.1, 0.42), 8.0)
		"pass":
			_wall_line(Vector2(-24, -80), Vector2(-24, 80)); _wall_line(Vector2(24, -80), Vector2(24, 80))
			_huts(2, 60.0, 40.0)
		"valley":
			_lake(Vector2(-62, 42), 8.0, 0.8)
			_huts(3, 60.0, 26.0)
			_towers(1, 50.0)
		"ridge":
			_scatter("shards", 14, 76.0, "cyl", Vector3(0.9, 3.0, 0.9), 9.0)
			_huts(2, 55.0, 30.0)
			_towers(1, 50.0)
		"peaks":
			_scatter("shards", 10, 76.0, "cyl", Vector3(0.9, 3.0, 0.9), 9.0)
			_huts(1, 40.0)
		"outpost":
			for k in 4:
				_hut(Vector2(-30 + k * 20, -10 + (k % 2) * 14), 0.0 if k % 2 == 0 else PI)
			_facility("hangar", Vector2(0, 76), 0.0, 48.0)
			_facility("barracks", Vector2(0, -76), PI, 34.0)
			_facility("radar", Vector2(76, 0), PI / 2.0, 28.0)
			_facility("fuel_depot", Vector2(-76, 0), -PI / 2.0, 34.0)
			_towers(2, 60.0)
			_scatter("container_red", 4, 55.0, "box", Vector3(2.4, 2.6, 6.0), 16.0)
			_scatter("crate", 10, 62.0, "box", Vector3(1.0, 1.1, 1.0), 9.0)
			_scatter("barrel", 8, 62.0, "cyl", Vector3(0.42, 1.1, 0.42), 8.0)
		"horizon":
			_huts(2, 60.0, 40.0)
		"harbor":
			_lake(Vector2(0, 40), 9.0, 1.0)
			_facility("hangar", Vector2(0, -76), 0.0, 48.0)
			_facility("fuel_depot", Vector2(76, 0), PI / 2.0, 34.0)
			_facility("radar", Vector2(-76, 0), -PI / 2.0, 28.0)
			_scatter("container_red", 5, 60.0, "box", Vector3(2.4, 2.6, 6.0), 10.0)
			_scatter("container_blue", 5, 60.0, "box", Vector3(2.4, 2.6, 6.0), 10.0)
			_scatter("crate", 5, 60.0, "box", Vector3(1.0, 1.1, 1.0))
			_huts(3, 55.0, 26.0)
			_towers(1, 60.0)
		"basin":
			for k in 12:
				var a := TAU * k / 12.0
				var wall_at := Vector2(cos(a), sin(a)) * 62.0
				_reserve_local(wall_at, 26.0)
				_put("glacier", wall_at, -a + PI / 2.0, "box", Vector3(20, 6, 3))
			_huts(4, 36.0, 24.0)
			_scatter("shards", 8, 50.0, "cyl", Vector3(0.9, 3.0, 0.9), 9.0)
		"fields":
			_huts(3, 62.0, 36.0)
		"frontier":
			for k in 4:
				_hut(Vector2(-45 + k * 30, 20 * sin(k * 1.7)), 0.0)
			_towers(2, 60.0)
		"canyon":
			_lake(Vector2(58, 52), 8.0, 1.0)
			_wall_line(Vector2(-80, -20), Vector2(80, -20)); _wall_line(Vector2(-80, 20), Vector2(80, 20))
			_huts(2, 60.0, 30.0)
		"caves":
			_caves([Vector2(-40, -30), Vector2(30, -40), Vector2(10, 40)])
			_scatter("shards", 12, 70.0, "cyl", Vector3(0.9, 3.0, 0.9), 12.0)
			_huts(1, 60.0)
		"tunnels":
			_caves([Vector2(-50, -50), Vector2(-20, -20), Vector2(10, 10), Vector2(40, 40)])
			_scatter("shards", 12, 70.0, "cyl", Vector3(0.9, 3.0, 0.9), 12.0)
			_huts(1, 60.0)
		"village":
			for k in 9:
				_hut(Vector2(-48 + (k % 3) * 48, -48 + floori(float(k) / 3.0) * 48) + Vector2(_rng.randf_range(-8, 8), _rng.randf_range(-8, 8)), _rng.randi_range(0, 3) * PI / 2.0)
			_scatter("container_red", 2, 70.0, "box", Vector3(2.4, 2.6, 6.0), 14.0)
		"fortress":
			for s in [-1.0, 1.0]:
				_wall_line(Vector2(-58, 58 * s), Vector2(-14, 58 * s)); _wall_line(Vector2(14, 58 * s), Vector2(58, 58 * s))
				_wall_line(Vector2(58 * s, -58), Vector2(58 * s, -14)); _wall_line(Vector2(58 * s, 14), Vector2(58 * s, 58))
			for c in [Vector2(-58, -58), Vector2(58, -58), Vector2(-58, 58), Vector2(58, 58)]:
				_reserve_local(c, 20.0)
				_put("tower", c, 0.0, "box", Vector3(3, 9, 3))
			_huts(5, 40.0, 24.0)
			_facility("hangar", Vector2(0, 82), 0.0, 48.0)
			_facility("barracks", Vector2(0, -82), PI, 34.0)
			_facility("radar", Vector2(82, 0), PI / 2.0, 28.0)
			_scatter("container_blue", 3, 45.0, "box", Vector3(2.4, 2.6, 6.0), 12.0)
		"waste":
			_huts(1, 50.0)
		"lakes":
			_lake(Vector2(-35, -30), 9.0, 1.0); _lake(Vector2(38, 0), 10.0, 0.85); _lake(Vector2(-10, 50), 8.0, 1.0)
			_huts(3, 70.0, 26.0)
		"shadow":
			_scatter("shards", 14, 76.0, "cyl", Vector3(0.9, 3.0, 0.9), 9.0)
			_huts(2, 50.0, 30.0)
			_towers(1, 55.0)
			_wall_line(Vector2(-60, 60), Vector2(60, 60))

		"range":
			_scatter("shards", 8, 76.0, "cyl", Vector3(0.9, 3.0, 0.9), 10.0)
			_huts(1, 40.0)
			_towers(1, 55.0)
		"plains":
			_huts(3, 70.0, 30.0)
			_scatter("container_red", 2, 65.0, "box", Vector3(2.4, 2.6, 6.0), 14.0)
			_scatter("crate", 6, 60.0, "box", Vector3(1.0, 1.1, 1.0))
			_scatter("barrel", 5, 60.0, "cyl", Vector3(0.42, 1.1, 0.42))
			_towers(1, 60.0)
		"highlands":
			_huts(2, 60.0, 34.0)
			_towers(2, 60.0)
			_scatter("shards", 4, 70.0, "cyl", Vector3(0.9, 3.0, 0.9), 12.0)
		"icefield":
			_lake(Vector2(-30, 20), 8.0, 0.9)
			_scatter("shards", 20, 76.0, "cyl", Vector3(0.9, 3.0, 0.9), 7.0)
			_huts(1, 60.0)
		"gorge":
			_lake(Vector2(-58, 54), 9.0, 0.9)
			_wall_line(Vector2(-80, -26), Vector2(80, -26)); _wall_line(Vector2(-80, 26), Vector2(80, 26))
			_huts(2, 60.0, 30.0)
			_towers(1, 60.0)
	_build_road_network(String(info["kind"]))


## The original military compounds remain intact. This second construction slice
## brings every previously sparse natural/settlement region up to the same POI
## standard: two real imported facilities, extra shelters, watch coverage and
## stocked service yards. Placement uses the same reservation system as the base
## layout, so new structures cannot be dropped into existing buildings or props.
func _reinforce_regional_compound() -> void:
	var kind := String(info["kind"])
	var facilities: Array[String] = []
	match kind:
		"pass": facilities = ["comms", "barracks"]
		"valley": facilities = ["field_lab", "greenhouse"]
		"ridge": facilities = ["comms", "field_lab"]
		"peaks": facilities = ["field_lab", "comms"]
		"horizon": facilities = ["comms", "greenhouse"]
		"basin": facilities = ["field_lab", "geothermal"]
		"fields": facilities = ["greenhouse", "geothermal"]
		"frontier": facilities = ["comms", "barracks"]
		"canyon": facilities = ["geothermal", "field_lab"]
		"caves": facilities = ["field_lab", "geothermal"]
		"tunnels": facilities = ["field_lab", "comms"]
		"waste": facilities = ["geothermal", "ice_plant"]
		"lakes": facilities = ["greenhouse", "field_lab"]
		"shadow": facilities = ["comms", "geothermal"]
		"range": facilities = ["comms", "field_lab"]
		"plains": facilities = ["greenhouse", "ice_plant"]
		"village": facilities = ["greenhouse", "field_lab"]
		"highlands": facilities = ["comms", "field_lab"]
		"icefield": facilities = ["ice_plant", "geothermal"]
		"gorge": facilities = ["field_lab", "comms"]
		_:
			return
	for facility_key: String in facilities:
		var at := _spot(86.0, 50.0)
		if not _spot_found(at):
			continue
		var yaw := _rng.randi_range(0, 3) * PI / 2.0
		_facility(facility_key, at, yaw, 50.0)
		_road_polyline([Vector2.ZERO, at], 2.0)
	_huts(3, 88.0, 28.0)
	_towers(1, 86.0)
	_scatter("container_blue", 2, 88.0, "box", Vector3(2.4, 2.6, 6.0), 17.0)
	_scatter("crate", 4, 88.0, "box", Vector3(1.0, 1.1, 1.0), 10.0)
	_scatter("barrel", 3, 88.0, "cyl", Vector3(0.42, 1.1, 0.42), 9.0)
	_scatter("wall", 4, 88.0, "tri", Vector3.ONE, 13.0)

## A lightweight, physical-looking entrance makes each territory identifiable in-world.
## Four small beacons mark the POI perimeter without blocking traversal; the southern
## arch carries the region's actual name. All pieces follow local terrain height.
func _build_region_identity() -> void:
	# Authored regional compounds are static Godot scenes made from imported GLB meshes.
	# Their placement is stored in .tscn resources, not generated by runtime layout code.
	if AUTHORED_REGIONS.has(id):
		var authored := (AUTHORED_REGIONS[id] as PackedScene).instantiate() as Node3D
		authored.name = "AuthoredLandmarkCompound_%02d" % id
		authored.position = Vector3(middle.x, TerrainHeight.height(middle.x, middle.y), middle.y)
		add_child(authored)
		# Each region scene contains a curated multi-building compound. Snap each
		# imported building to the actual terrain height at its own footprint,
		# then connect the outer-ring structures with short access roads.
		for landmark in authored.get_children():
			if not (landmark is Node3D):
				continue
			var building := landmark as Node3D
			var world_x := middle.x + building.position.x
			var world_z := middle.y + building.position.z
			# Authored scene offsets are stored in world metres, while the POI
			# placement planner works in pre-scaled local units. Reserve a broad
			# safety radius before procedural buildings are spawned; this prevents
			# large imported hangars and labs from intersecting random facilities.
			var authored_local := Vector2(building.position.x, building.position.z) / MapData.POI_SCALE
			_reserve_local(authored_local, 48.0)
			building.position.y = TerrainHeight.height(world_x, world_z) - authored.position.y
			var direction := Vector2(building.position.x, building.position.z).normalized()
			_road_polyline([direction * 86.0, direction * 94.0], 2.4)
			# Every authored landmark gets a matching walkable interior, a door,
			# physical cover and firing windows just like runtime-generated buildings.
			var interior_key := BuildingInterior.key_from_name(String(building.name), building.scene_file_path)
			BuildingInterior.attach(building, interior_key, doors)
	var art: Dictionary = MapData.region_art(id)
	var accent := StandardMaterial3D.new()
	accent.albedo_color = Color(art["accent"]).lerp(info["tint"], 0.18)
	accent.metallic = 0.42
	accent.roughness = 0.38
	accent.emission_enabled = true
	accent.emission = Color(art["accent"])
	accent.emission_energy_multiplier = float(art["emission"])
	var frame_material := StandardMaterial3D.new()
	frame_material.albedo_color = Color(art["frame"])
	frame_material.metallic = 0.62
	frame_material.roughness = 0.58
	var gate_z := MapData.POI_HALF - 54.0
	var left_ground := _mesh_height(middle.x - 6.0, middle.y + gate_z)
	var right_ground := _mesh_height(middle.x + 6.0, middle.y + gate_z)
	var gate_base := maxf(left_ground, right_ground)
	for side in [-1.0, 1.0]:
		var post_ground := _mesh_height(middle.x + side * 6.0, middle.y + gate_z)
		var post_height := maxf(2.8, gate_base + 6.2 - post_ground)
		var post := MeshInstance3D.new()
		post.name = "RegionGate_Pillar"
		var post_mesh := BoxMesh.new()
		post_mesh.size = Vector3(1.35, post_height, 1.35)
		post.mesh = post_mesh
		post.material_override = frame_material
		post.position = Vector3(middle.x + side * 6.0, post_ground + post_height * 0.5, middle.y + gate_z)
		add_child(post)
		var cap := MeshInstance3D.new()
		var cap_mesh := BoxMesh.new()
		cap_mesh.size = Vector3(1.55, 0.28, 1.55)
		cap.mesh = cap_mesh
		cap.material_override = accent
		cap.position = Vector3(middle.x + side * 6.0, gate_base + 6.18, middle.y + gate_z)
		add_child(cap)
	var lintel := MeshInstance3D.new()
	var lintel_mesh := BoxMesh.new()
	lintel_mesh.size = Vector3(13.2, 0.8, 1.1)
	lintel.mesh = lintel_mesh
	lintel.material_override = frame_material
	lintel.position = Vector3(middle.x, gate_base + 6.0, middle.y + gate_z)
	add_child(lintel)
	var name_plate := MeshInstance3D.new()
	var plate_mesh := BoxMesh.new()
	plate_mesh.size = Vector3(10.8, 1.55, 0.22)
	name_plate.mesh = plate_mesh
	name_plate.material_override = accent
	name_plate.position = Vector3(middle.x, gate_base + 5.95, middle.y + gate_z + 0.68)
	add_child(name_plate)
	var region_label := Label3D.new()
	region_label.name = "RegionName3D"
	region_label.text = String(info["name"])
	region_label.font_size = 44
	region_label.pixel_size = 0.012
	region_label.outline_size = 8
	region_label.modulate = Color(0.97, 0.99, 1.0)
	region_label.position = Vector3(middle.x, gate_base + 5.72, middle.y + gate_z + 0.82)
	region_label.rotation.y = PI
	region_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	add_child(region_label)
	# Four compact perimeter beacons visually distinguish each region without
	# drawing intrusive walls across the continuous landscape.
	for direction in [Vector2.UP, Vector2.RIGHT, Vector2.DOWN, Vector2.LEFT]:
		var point: Vector2 = Vector2(middle.x, middle.y) + direction * (MapData.POI_HALF - 18.0)
		var beacon := MeshInstance3D.new()
		beacon.name = "RegionBoundaryBeacon"
		var beacon_mesh := CylinderMesh.new()
		beacon_mesh.top_radius = 0.42
		beacon_mesh.bottom_radius = 0.72
		beacon_mesh.height = 2.8
		beacon.mesh = beacon_mesh
		beacon.material_override = accent
		beacon.position = Vector3(point.x, _mesh_height(point.x, point.y) + 1.4, point.y)
		add_child(beacon)

func _spawn_loot() -> void:
	# Automatic zone loot is intentionally disabled. Keep the loot assets,
	# inventory, pickup and actor-drop systems for later hand-authored placements.
	_loot_spots.clear()

func interaction(at: Vector3, ahead: Vector3) -> Dictionary:
	for door in doors:
		var to_door: Vector3 = door.middle() - at
		to_door.y = 0.0
		if to_door.length() < 1.8 and ahead.dot(to_door.normalized()) > 0.3:
			return {"label": "إغلاق الباب" if door.is_open else "فتح الباب", "door": door}
	for v: Array in vaults:
		var centre: Vector3 = v[0]
		var normal: Vector3 = v[1]
		var offset := at - centre
		var depth := offset.dot(normal)
		var across := offset - normal * depth
		across.y = 0.0
		if absf(depth) < 1.25 and across.length() < v[3] and absf(at.y - centre.y) < 1.5 and ahead.dot(normal) * depth < -0.3:
			var land := centre - normal * signf(depth) * 1.0 + across
			land.y = at.y
			return {"label": "اعبر", "from": at, "to": land, "height": v[2]}
	return {}
