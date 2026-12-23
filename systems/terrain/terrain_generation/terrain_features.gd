extends RefCounted

## Wilderness ice details scattered over a chunk. Decorative rocks are disabled.
## The plan is deterministic per chunk, so a chunk always grows the same features.

const Config = preload("res://systems/world/world_generation/world_config.gd")
const MapData = preload("res://systems/world/world_generation/map_data.gd")
const TerrainHeight = preload("res://systems/terrain/terrain_generation/terrain_height.gd")

const MODELS := {
	"shards": preload("res://assets/environment/ice/ice_shards.glb"),
	"glacier": preload("res://assets/environment/ice/glacier.glb"),
	"serac": preload("res://assets/environment/ice/serac_cluster.glb"),
}
## Zone points of interest place their own props; the wilderness keeps out of their way.
const POI_CLEAR := 620.0
const ATTEMPTS := 20

## Each entry: [kind, local x, local z, height, yaw, scale]
static func plan(_coord: Vector2i) -> Array:
	# Wilderness ice props are held back for deliberate, authored placement later.
	return []

## Adds one planned feature (model plus a collision body of the same size) to a node
## that sits at the chunk's corner.
static func spawn(parent: Node3D, entry: Array) -> void:
	var key: String = entry[0]
	var at := Vector3(float(entry[1]), float(entry[3]), float(entry[2]))
	var yaw := float(entry[4])
	var grow := float(entry[5])
	var model := (MODELS[key] as PackedScene).instantiate() as Node3D
	model.position = at
	model.rotation.y = yaw
	model.scale = Vector3.ONE * grow
	parent.add_child(model)
	# the collision body is a sibling, not a child: physics bodies must not be scaled
	var body := StaticBody3D.new()
	body.position = at
	body.rotation.y = yaw
	var shape := CollisionShape3D.new()
	if key == "glacier":
		var box := BoxShape3D.new()
		box.size = Vector3(23.0, 5.5, 5.0)
		shape.shape = box
		shape.position.y = 1.5
	else:
		var cylinder := CylinderShape3D.new()
		if key == "serac":
			cylinder.radius = 7.5 * grow
			cylinder.height = 12.0 * grow
		else:
			cylinder.radius = 1.15 * grow
			cylinder.height = 4.0 * grow
		shape.shape = cylinder
		shape.position.y = cylinder.height * 0.5
	body.add_child(shape)
	parent.add_child(body)
