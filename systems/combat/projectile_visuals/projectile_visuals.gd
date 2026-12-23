extends Node3D
class_name ProjectileVisuals

## Client-side presentation only. This node never applies damage, collision,
## ammo changes, or authoritative projectile decisions.
@export_range(8, 512, 1) var max_active_effects: int = 96
@export_range(0.02, 1.0, 0.01) var tracer_lifetime: float = 0.12
@export_range(0.02, 0.5, 0.01) var muzzle_lifetime: float = 0.07
@export_range(0.1, 4.0, 0.1) var impact_lifetime: float = 1.8

var _effects: Array[Dictionary] = []

func _process(delta: float) -> void:
	for i in range(_effects.size() - 1, -1, -1):
		var entry: Dictionary = _effects[i]
		entry["remaining"] = float(entry["remaining"]) - delta
		if float(entry["remaining"]) <= 0.0:
			var node: Node3D = entry["node"]
			if is_instance_valid(node):
				node.queue_free()
			_effects.remove_at(i)

## Draws a short visual trace for an already-authorized shot event.
func spawn_tracer(start: Vector3, finish: Vector3, tint: Color = Color(1.0, 0.78, 0.35)) -> bool:
	if not _valid_vector(start) or not _valid_vector(finish):
		return false
	var length := start.distance_to(finish)
	if length < 0.03:
		return false
	var mesh_instance := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = Vector3(0.018, 0.018, length)
	mesh_instance.mesh = mesh
	mesh_instance.material_override = _make_material(tint, true)
	add_child(mesh_instance)
	mesh_instance.global_position = (start + finish) * 0.5
	mesh_instance.look_at(finish, Vector3.UP)
	_register_effect(mesh_instance, tracer_lifetime)
	return true

## Brief flash at the muzzle; caller supplies the replicated/confirmed muzzle transform.
func spawn_muzzle_flash(origin: Vector3, direction: Vector3, tint: Color = Color(1.0, 0.68, 0.2)) -> bool:
	if not _valid_vector(origin) or not _valid_vector(direction) or direction.length_squared() < 0.0001:
		return false
	var flash := MeshInstance3D.new()
	var mesh := SphereMesh.new()
	mesh.radius = 0.075
	mesh.height = 0.15
	flash.mesh = mesh
	flash.material_override = _make_material(tint, true)
	add_child(flash)
	flash.global_position = origin + direction.normalized() * 0.11
	flash.scale = Vector3(1.0, 0.7, 1.35)
	_register_effect(flash, muzzle_lifetime)
	return true

## Small local-only impact marker. Surface type can select a caller-provided tint.
func spawn_impact(point: Vector3, normal: Vector3, surface_tint: Color = Color(0.72, 0.68, 0.58)) -> bool:
	if not _valid_vector(point) or not _valid_vector(normal) or normal.length_squared() < 0.0001:
		return false
	var mark := MeshInstance3D.new()
	var mesh := SphereMesh.new()
	mesh.radius = 0.045
	mesh.height = 0.09
	mark.mesh = mesh
	mark.material_override = _make_material(surface_tint, false)
	add_child(mark)
	mark.global_position = point + normal.normalized() * 0.012
	mark.look_at(mark.global_position + normal.normalized(), Vector3.UP)
	_register_effect(mark, impact_lifetime)
	return true

func clear_effects() -> void:
	for entry in _effects:
		var node: Node3D = entry["node"]
		if is_instance_valid(node):
			node.queue_free()
	_effects.clear()

func active_effect_count() -> int:
	return _effects.size()

func _register_effect(node: Node3D, lifetime: float) -> void:
	_effects.append({"node": node, "remaining": maxf(lifetime, 0.01)})
	while _effects.size() > max_active_effects:
		var oldest: Dictionary = _effects.pop_front()
		var old_node: Node3D = oldest["node"]
		if is_instance_valid(old_node):
			old_node.queue_free()

func _make_material(tint: Color, emissive: bool) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.albedo_color = tint
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA if tint.a < 0.999 else BaseMaterial3D.TRANSPARENCY_DISABLED
	if emissive:
		material.emission_enabled = true
		material.emission = tint
		material.emission_energy_multiplier = 1.4
	return material

func _valid_vector(value: Vector3) -> bool:
	return is_finite(value.x) and is_finite(value.y) and is_finite(value.z)
