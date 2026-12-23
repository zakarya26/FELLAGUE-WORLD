extends Node

## Server-authoritative terrain response for wheeled vehicles.
## Ground collision bodies are tagged with surface_asphalt/snow/ice/mud.
## Wheel order must match integrity order: front-left, front-right, rear-left, rear-right.

const DEFAULT_FRICTION := 1.0
const MIN_WHEEL_FRICTION := 0.12
const MAX_WHEEL_FRICTION := 2.5
const DEFAULT_SUSPENSION_FORCE := 6000.0

# Values are deliberately conservative for mobile-friendly, stable VehicleBody3D handling.
const SURFACE_PROFILES := {
	"asphalt": {"friction": 1.00, "steering": 1.00, "acceleration": 1.00, "stiffness": 28.0, "compression": 2.3, "relaxation": 3.5, "travel": 0.18},
	"snow": {"friction": 0.72, "steering": 0.82, "acceleration": 0.88, "stiffness": 20.0, "compression": 1.8, "relaxation": 2.8, "travel": 0.28},
	"ice": {"friction": 0.38, "steering": 0.58, "acceleration": 0.68, "stiffness": 24.0, "compression": 2.0, "relaxation": 3.2, "travel": 0.16},
	"mud": {"friction": 0.62, "steering": 0.76, "acceleration": 0.78, "stiffness": 16.0, "compression": 1.5, "relaxation": 2.4, "travel": 0.32}
}

func apply_vehicle_handling(vehicle: VehicleBody3D, wheel_integrity: Array) -> Dictionary:
	if not is_instance_valid(vehicle):
		return {"traction": 1.0, "steering": 1.0, "acceleration": 1.0, "surface": "asphalt"}

	var wheel_nodes := vehicle.find_children("*", "VehicleWheel3D", true, false)
	var surface_counts := {"asphalt": 0, "snow": 0, "ice": 0, "mud": 0}
	var damaged_count := 0
	for index in range(mini(4, wheel_nodes.size())):
		var wheel := wheel_nodes[index] as VehicleWheel3D
		if wheel == null:
			continue
		var integrity := _wheel_integrity_at(wheel_integrity, index)
		if integrity <= 0.0:
			damaged_count += 1
		var surface := _surface_for_wheel(wheel)
		surface_counts[surface] = int(surface_counts[surface]) + 1
		_apply_wheel_profile(wheel, integrity, surface)

	var dominant_surface := _dominant_surface(surface_counts)
	var profile: Dictionary = SURFACE_PROFILES[dominant_surface]
	var damage_traction := maxf(0.42, 1.0 - float(damaged_count) * 0.14)
	var damage_steering := maxf(0.35, 1.0 - float(damaged_count) * 0.18)
	return {
		"traction": float(profile.friction) * damage_traction,
		"steering": float(profile.steering) * damage_steering,
		"acceleration": float(profile.acceleration) * damage_traction,
		"surface": dominant_surface,
		"damaged_wheels": damaged_count
	}

func _wheel_integrity_at(wheel_integrity: Array, index: int) -> float:
	if index >= wheel_integrity.size():
		return 100.0
	return clampf(float(wheel_integrity[index]), 0.0, 100.0)

func _surface_for_wheel(wheel: VehicleWheel3D) -> String:
	if not wheel.is_in_contact():
		return "asphalt"
	var collider := wheel.get_contact_body()
	if collider == null:
		return "asphalt"
	for surface in ["snow", "ice", "mud", "asphalt"]:
		if collider.is_in_group("surface_" + surface):
			return surface
	return "asphalt"

func _apply_wheel_profile(wheel: VehicleWheel3D, integrity: float, surface: String) -> void:
	var profile: Dictionary = SURFACE_PROFILES.get(surface, SURFACE_PROFILES.asphalt)
	var condition := integrity / 100.0
	var damage_factor := lerpf(0.35, 1.0, condition)
	wheel.wheel_friction_slip = clampf(DEFAULT_FRICTION * float(profile.friction) * damage_factor, MIN_WHEEL_FRICTION, MAX_WHEEL_FRICTION)

	# Lower integrity softens the suspension and reduces its safe load capacity.
	wheel.suspension_stiffness = float(profile.stiffness) * lerpf(0.65, 1.0, condition)
	wheel.damping_compression = float(profile.compression) * lerpf(0.75, 1.0, condition)
	wheel.damping_relaxation = float(profile.relaxation) * lerpf(0.75, 1.0, condition)
	wheel.suspension_travel = float(profile.travel)
	wheel.suspension_max_force = DEFAULT_SUSPENSION_FORCE * lerpf(0.45, 1.0, condition)

func _dominant_surface(counts: Dictionary) -> String:
	var selected := "asphalt"
	var highest := 0
	# Fixed order makes ties deterministic across server runs.
	for surface in ["asphalt", "snow", "ice", "mud"]:
		var count := int(counts.get(surface, 0))
		if count > highest:
			highest = count
			selected = surface
	return selected
