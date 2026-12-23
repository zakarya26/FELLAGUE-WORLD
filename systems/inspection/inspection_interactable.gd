class_name InspectionInteractable
extends Area3D

## Attach to a world object. The caller supplies the registry and viewer explicitly.
signal inspected(entry_id: StringName)

@export var entry: InspectionEntry
@export var interaction_range: float = 3.0

func interact(user: Node3D, registry: InspectionRegistry, viewer: Control) -> bool:
	if user == null or registry == null or viewer == null or entry == null or not entry.is_valid_entry():
		return false
	if global_position.distance_to(user.global_position) > maxf(interaction_range, 0.0):
		return false
	if not registry.register_entry(entry):
		return false
	registry.discover(entry.entry_id)
	viewer.present_entry(entry)
	inspected.emit(entry.entry_id)
	return true
