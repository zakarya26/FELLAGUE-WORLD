class_name InspectionModule
extends Node

## Host-scene adapter. Assign entries and UI nodes in the Inspector.
@export var entries: Array[InspectionEntry] = []
@export var viewer: InspectionViewer
@export var journal: DiscoveryMenu

var registry: InspectionRegistry

func _ready() -> void:
	registry = InspectionRegistry.new()
	registry.name = "InspectionRegistry"
	add_child(registry)
	var init_error := registry.initialize(entries)
	if init_error != OK:
		push_error("InspectionModule: initialization failed (error %d)." % init_error)
	if journal != null:
		journal.registry = registry
	if viewer != null:
		viewer.closed.connect(_on_viewer_closed)

func open_journal() -> void:
	if journal != null:
		journal.open_journal()

func inspect(interactable: InspectionInteractable, user: Node3D) -> bool:
	if interactable == null or viewer == null or registry == null:
		return false
	return interactable.interact(user, registry, viewer)

func _on_viewer_closed() -> void:
	if journal != null and journal.visible:
		journal.refresh()
