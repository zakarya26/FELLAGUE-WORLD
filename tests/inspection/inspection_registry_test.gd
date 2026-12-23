extends SceneTree

## Headless test: godot --headless --path . -s res://tests/inspection/inspection_registry_test.gd
func _initialize() -> void:
	var registry := InspectionRegistry.new()
	var entry := InspectionEntry.new()
	entry.entry_id = &"test_archive"
	entry.title = "Test Archive"
	assert(registry.register_entry(entry))
	assert(registry.get_entry(&"test_archive") == entry)
	assert(registry.discover(&"test_archive"))
	assert(registry.is_discovered(&"test_archive"))
	assert(not registry.discover(&"test_archive"))
	assert(not registry.discover(&"missing"))
	registry.free()
	print("InspectionRegistry test: PASSED")
	quit(0)
