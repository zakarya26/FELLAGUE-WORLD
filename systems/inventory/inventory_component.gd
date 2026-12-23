class_name InventoryComponent
extends Node

## Runtime inventory data. UI and world pickup actors can call this API independently.
signal inventory_changed
signal item_added(item_id: StringName, quantity: int)
signal item_removed(item_id: StringName, quantity: int)

const SAVE_PATH := "user://fellague_inventory.cfg"
@export var item_definitions: Array[InventoryItemDefinition] = []
@export_range(1, 200, 1) var slot_capacity: int = 24
@export_range(0.0, 10000.0, 0.5) var weight_capacity: float = 60.0

var _definitions: Dictionary = {}
var _stacks: Array[InventoryStack] = []
var _loading := false

func _ready() -> void:
	initialize(item_definitions)

func initialize(definitions: Array[InventoryItemDefinition]) -> Error:
	_definitions.clear()
	for definition in definitions:
		if definition == null or not definition.is_valid_definition():
			push_warning("InventoryComponent: invalid item definition rejected.")
			return ERR_INVALID_DATA
		if _definitions.has(definition.item_id):
			push_warning("InventoryComponent: duplicate item id '%s'." % definition.item_id)
			return ERR_ALREADY_EXISTS
		_definitions[definition.item_id] = definition
	var load_error := load_inventory()
	if load_error == ERR_FILE_NOT_FOUND:
		return OK
	return load_error

func get_definition(item_id: StringName) -> InventoryItemDefinition:
	return _definitions.get(item_id) as InventoryItemDefinition

func get_stacks() -> Array[InventoryStack]:
	var copy: Array[InventoryStack] = []
	for stack in _stacks:
		var duplicate := InventoryStack.new()
		duplicate.item_id = stack.item_id
		duplicate.quantity = stack.quantity
		copy.append(duplicate)
	return copy

func get_quantity(item_id: StringName) -> int:
	var total := 0
	for stack in _stacks:
		if stack.item_id == item_id:
			total += stack.quantity
	return total

func get_total_weight() -> float:
	var total := 0.0
	for stack in _stacks:
		var definition := get_definition(stack.item_id)
		if definition != null:
			total += definition.unit_weight * stack.quantity
	return total

## Returns the amount that could NOT be added.
func add_item(item_id: StringName, quantity: int = 1) -> int:
	if quantity <= 0 or get_definition(item_id) == null:
		return quantity
	var definition := get_definition(item_id)
	var remaining := quantity
	if definition.unit_weight > 0.0:
		var weight_room := int(floor(maxf(0.0, weight_capacity - get_total_weight()) / definition.unit_weight))
		remaining = mini(remaining, weight_room)
	var accepted := remaining
	for stack in _stacks:
		if remaining <= 0:
			break
		if stack.item_id == item_id and stack.quantity < definition.max_stack:
			var moved := mini(remaining, definition.max_stack - stack.quantity)
			stack.quantity += moved
			remaining -= moved
	while remaining > 0 and _stacks.size() < slot_capacity:
		var moved := mini(remaining, definition.max_stack)
		var new_stack := InventoryStack.new()
		new_stack.item_id = item_id
		new_stack.quantity = moved
		_stacks.append(new_stack)
		remaining -= moved
	var added := accepted - remaining
	if added > 0:
		item_added.emit(item_id, added)
		inventory_changed.emit()
		_persist_if_ready()
	return quantity - added

func remove_item(item_id: StringName, quantity: int = 1) -> bool:
	if quantity <= 0 or get_quantity(item_id) < quantity:
		return false
	var remaining := quantity
	for index in range(_stacks.size() - 1, -1, -1):
		var stack := _stacks[index]
		if stack.item_id != item_id:
			continue
		var moved := mini(remaining, stack.quantity)
		stack.quantity -= moved
		remaining -= moved
		if stack.quantity <= 0:
			_stacks.remove_at(index)
		if remaining <= 0:
			break
	item_removed.emit(item_id, quantity)
	inventory_changed.emit()
	_persist_if_ready()
	return true

func has_item(item_id: StringName, quantity: int = 1) -> bool:
	return quantity > 0 and get_quantity(item_id) >= quantity

func save_inventory() -> Error:
	var config := ConfigFile.new()
	var records: Array[Dictionary] = []
	for stack in _stacks:
		records.append({"id": String(stack.item_id), "quantity": stack.quantity})
	config.set_value("inventory", "stacks", records)
	return config.save(SAVE_PATH)

func load_inventory() -> Error:
	_stacks.clear()
	var config := ConfigFile.new()
	var error := config.load(SAVE_PATH)
	if error != OK:
		return error
	_loading = true
	var records: Variant = config.get_value("inventory", "stacks", [])
	if records is Array:
		for record in records:
			if not record is Dictionary:
				continue
			var item_id := StringName(str(record.get("id", "")))
			var quantity := int(record.get("quantity", 0))
			if get_definition(item_id) == null or quantity <= 0:
				continue
			add_item(item_id, quantity)
	_loading = false
	inventory_changed.emit()
	return OK

func clear_inventory() -> void:
	_stacks.clear()
	inventory_changed.emit()
	_persist_if_ready()

func _persist_if_ready() -> void:
	if _loading:
		return
	var error := save_inventory()
	if error != OK:
		push_warning("InventoryComponent: inventory changed but could not be saved (error %d)." % error)
