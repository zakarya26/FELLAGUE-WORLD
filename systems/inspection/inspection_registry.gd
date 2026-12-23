class_name InspectionRegistry
extends Node

## Runtime registry and local save data. Does not modify world or character state.
signal entry_discovered(entry_id: StringName)

const SAVE_PATH := "user://discovery_registry.cfg"
var _entries: Dictionary = {}
var _discovered: Dictionary = {}

func initialize(entries: Array[InspectionEntry]) -> Error:
	for entry in entries:
		if not register_entry(entry):
			return ERR_INVALID_DATA
	var load_error := load_discoveries()
	if load_error == ERR_FILE_NOT_FOUND:
		return OK
	return load_error

func register_entry(entry: InspectionEntry) -> bool:
	if entry == null or not entry.is_valid_entry():
		push_warning("InspectionRegistry: rejected an invalid entry.")
		return false
	_entries[entry.entry_id] = entry
	return true

func get_entry(entry_id: StringName) -> InspectionEntry:
	return _entries.get(entry_id) as InspectionEntry

func discover(entry_id: StringName) -> bool:
	if not _entries.has(entry_id) or _discovered.has(entry_id):
		return false
	_discovered[entry_id] = true
	var save_error := save_discoveries()
	if save_error != OK:
		push_warning("InspectionRegistry: discovery is active but could not be saved (error %d)." % save_error)
	entry_discovered.emit(entry_id)
	return true

func is_discovered(entry_id: StringName) -> bool:
	return _discovered.has(entry_id)

func discovered_ids() -> Array[StringName]:
	var result: Array[StringName] = []
	for key in _discovered.keys():
		result.append(StringName(key))
	result.sort()
	return result

func save_discoveries() -> Error:
	var config := ConfigFile.new()
	config.set_value("discovery", "ids", discovered_ids().map(func(value: StringName) -> String: return String(value)))
	return config.save(SAVE_PATH)

func load_discoveries() -> Error:
	var config := ConfigFile.new()
	var error := config.load(SAVE_PATH)
	if error != OK:
		return error
	var ids: Variant = config.get_value("discovery", "ids", [])
	if ids is Array:
		for value in ids:
			var entry_id := StringName(str(value))
			if _entries.has(entry_id):
				_discovered[entry_id] = true
	return OK

func clear_runtime_state() -> void:
	_entries.clear()
	_discovered.clear()
