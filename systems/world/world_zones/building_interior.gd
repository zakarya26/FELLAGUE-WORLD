extends RefCounted

## Lightweight, enterable interiors shared by every generated and authored building.
## Exterior GLBs stay as the visual shell; these room modules provide walkable floors,
## physical interior walls, a usable entrance, windows and compact cover props.

const Door = preload("res://systems/interaction/door.gd")

static func profile(key: String) -> Vector3:
	# x = interior width, y = interior height, z = interior depth
	match key:
		"hangar":
			return Vector3(30.0, 5.2, 36.0)
		"barracks":
			return Vector3(20.0, 3.5, 14.0)
		"radar":
			return Vector3(10.5, 3.6, 13.0)
		"fuel_depot":
			return Vector3(17.0, 3.6, 13.0)
		"field_lab":
			return Vector3(20.0, 3.8, 19.0)
		"comms":
			return Vector3(17.0, 4.0, 15.0)
		"geothermal":
			return Vector3(22.0, 4.2, 18.0)
		"ice_plant":
			return Vector3(24.0, 4.2, 19.0)
		"greenhouse":
			return Vector3(22.0, 3.8, 18.0)
		_:
			return Vector3(7.8, 3.1, 5.6)

static func key_from_name(node_name: String, scene_path: String = "") -> String:
	var value := (node_name + " " + scene_path).to_lower()
	if "hangar" in value:
		return "hangar"
	if "barrack" in value or "garrison" in value or "patrol" in value:
		return "barracks"
	if "radar" in value or "watch" in value:
		return "radar"
	if "fuel" in value:
		return "fuel_depot"
	if "greenhouse" in value:
		return "greenhouse"
	if "geothermal" in value or "power" in value:
		return "geothermal"
	if "processor" in value or "ice_plant" in value:
		return "ice_plant"
	if "comms" in value or "control" in value:
		return "comms"
	if "lab" in value or "research" in value:
		return "field_lab"
	return "hut"

static func attach(building: Node3D, key: String, door_list: Array) -> void:
	var dimensions := profile(key)
	var exterior_meshes: Array[MeshInstance3D] = []
	for mesh_node in building.find_children("*", "MeshInstance3D", true, false):
		exterior_meshes.append(mesh_node as MeshInstance3D)
	building.add_to_group("enterable_buildings")
	building.set_meta("interior_size", dimensions)
	building.set_meta("exterior_meshes", exterior_meshes)
	var width := dimensions.x
	var height := dimensions.y
	var depth := dimensions.z
	var root := Node3D.new()
	root.name = "EnterableInterior_%s" % key
	building.add_child(root)
	var wall_mat := _material(Color(0.68, 0.75, 0.79), 0.82, 0.05)
	var floor_mat := _material(Color(0.30, 0.36, 0.40), 0.94, 0.0)
	var trim_mat := _material(Color(0.96, 0.36, 0.12), 0.58, 0.18)
	var glass_mat := _material(Color(0.18, 0.55, 0.72, 0.34), 0.22, 0.18)
	glass_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA

	# Walkable floor; it also prevents the player from falling through if the
	# imported exterior model has no collision data.
	_box(root, "InteriorFloor", Vector3(width, 0.18, depth), Vector3(0, 0.0, 0), floor_mat, true)

	var t := 0.42
	var door_width := 1.6
	# Side walls have a narrow firing window with a high sill: shots can pass,
	# but the player capsule cannot simply walk through the opening.
	for side: float in [-1.0, 1.0]:
		var x: float = side * (width * 0.5 - t * 0.5)
		var segment_depth := (depth - 1.8) * 0.5
		_box(root, "SideWallFront", Vector3(t, height, segment_depth), Vector3(x, height * 0.5, depth * 0.25 + 0.45), wall_mat, true)
		_box(root, "SideWallRear", Vector3(t, height, segment_depth), Vector3(x, height * 0.5, -depth * 0.25 - 0.45), wall_mat, true)
		_box(root, "WindowSill", Vector3(t, 0.95, 1.8), Vector3(x, 0.475, 0), wall_mat, true)
		_box(root, "WindowHeader", Vector3(t, maxf(0.25, height - 2.05), 1.8), Vector3(x, 2.05 + maxf(0.25, height - 2.05) * 0.5, 0), wall_mat, true)
		_box(root, "WindowGlass", Vector3(0.06, 1.02, 1.55), Vector3(side * (width * 0.5 - t), 1.53, 0), glass_mat, false)

	# Rear wall is solid. Front wall is split around a real hinged entrance.
	_box(root, "RearWall", Vector3(width, height, t), Vector3(0, height * 0.5, -depth * 0.5 + t * 0.5), wall_mat, true)
	var side_width := (width - door_width) * 0.5
	_box(root, "FrontWallLeft", Vector3(side_width, height, t), Vector3(-(door_width * 0.5 + side_width * 0.5), height * 0.5, depth * 0.5 - t * 0.5), wall_mat, true)
	_box(root, "FrontWallRight", Vector3(side_width, height, t), Vector3(door_width * 0.5 + side_width * 0.5, height * 0.5, depth * 0.5 - t * 0.5), wall_mat, true)
	_box(root, "DoorHeader", Vector3(door_width, maxf(0.35, height - 2.35), t), Vector3(0, 2.35 + maxf(0.35, height - 2.35) * 0.5, depth * 0.5 - t * 0.5), wall_mat, true)

	var door := Door.new()
	door.name = "InteractiveInteriorDoor"
	door.position = Vector3(-0.68, 0.02, depth * 0.5 - 0.12)
	root.add_child(door)
	door_list.append(door)

	# Distinct interior furnishing creates tactical cover without cluttering
	# the central route. All furniture is low-poly and has simple box collision.
	_add_furnishing(root, key, width, depth, trim_mat, floor_mat)

static func _material(color: Color, roughness: float, metallic: float) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = roughness
	material.metallic = metallic
	return material

static func _box(parent: Node3D, node_name: String, size: Vector3, position: Vector3, material: Material, solid: bool) -> void:
	var visual := MeshInstance3D.new()
	visual.name = node_name
	var mesh := BoxMesh.new()
	mesh.size = size
	visual.mesh = mesh
	visual.material_override = material
	visual.position = position
	parent.add_child(visual)
	if solid:
		var body := StaticBody3D.new()
		body.name = "%sCollision" % node_name
		var collision := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = size
		collision.shape = shape
		body.add_child(collision)
		visual.add_child(body)

static func _add_furnishing(root: Node3D, key: String, width: float, depth: float, accent: Material, neutral: Material) -> void:
	var half_w := width * 0.5
	var half_d := depth * 0.5
	match key:
		"hangar":
			_box(root, "MaintenanceWorkbench", Vector3(5.0, 1.0, 1.4), Vector3(-half_w + 4.0, 0.5, -half_d + 4.0), accent, true)
			_box(root, "ToolStorage", Vector3(2.0, 2.2, 1.2), Vector3(half_w - 2.0, 1.1, -half_d + 3.0), neutral, true)
		"barracks", "hut":
			for side in [-1.0, 1.0]:
				_box(root, "BunkBed", Vector3(2.0, 0.65, 3.2), Vector3(side * (half_w - 1.8), 0.33, -half_d + 2.4), neutral, true)
			_box(root, "CommonTable", Vector3(2.4, 0.82, 1.2), Vector3(0, 0.41, -0.1), accent, true)
		"radar", "comms":
			_box(root, "OperationsConsole", Vector3(minf(6.0, width * 0.48), 1.1, 1.1), Vector3(0, 0.55, -half_d + 2.0), accent, true)
			_box(root, "EquipmentRack", Vector3(1.0, 2.2, 2.4), Vector3(-half_w + 1.0, 1.1, 0), neutral, true)
		"field_lab", "ice_plant", "geothermal", "greenhouse", "fuel_depot":
			_box(root, "ServiceBench", Vector3(minf(5.0, width * 0.4), 0.95, 1.2), Vector3(-half_w + 3.0, 0.48, -half_d + 2.2), accent, true)
			_box(root, "StorageRack", Vector3(1.2, 2.0, 3.2), Vector3(half_w - 1.2, 1.0, -half_d + 2.0), neutral, true)
		_:
			_box(root, "InteriorTable", Vector3(2.0, 0.8, 1.2), Vector3(0, 0.4, -1.0), accent, true)
