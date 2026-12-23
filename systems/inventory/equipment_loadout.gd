class_name EquipmentLoadout
extends Node

## Equipment slots store item IDs only; visual attachment is handled by a character adapter.
signal equipment_changed(slot: int, item_id: StringName)

var _equipped: Dictionary = {}

func get_equipped(slot: int) -> StringName:
	return StringName(_equipped.get(slot, &""))

func equip(item_id: StringName, inventory: InventoryComponent) -> bool:
	if inventory == null:
		return false
	var definition := inventory.get_definition(item_id)
	if definition == null or definition.equipment_slot == InventoryItemDefinition.EquipmentSlot.NONE:
		return false
	if not inventory.has_item(item_id):
		return false
	var slot := int(definition.equipment_slot)
	var previous := get_equipped(slot)
	# Return the previous item first; if there is no room, leave the loadout untouched.
	if previous != &"" and inventory.add_item(previous, 1) > 0:
		return false
	if not inventory.remove_item(item_id, 1):
		if previous != &"":
			inventory.remove_item(previous, 1)
		return false
	_equipped[slot] = item_id
	equipment_changed.emit(slot, item_id)
	return true

func unequip(slot: int, inventory: InventoryComponent) -> bool:
	if inventory == null:
		return false
	var current := get_equipped(slot)
	if current == &"":
		return false
	if inventory.add_item(current, 1) > 0:
		return false
	_equipped.erase(slot)
	equipment_changed.emit(slot, &"")
	return true

func clear_loadout(inventory: InventoryComponent) -> bool:
	for slot_value in _equipped.keys():
		if not unequip(int(slot_value), inventory):
			return false
	return true

func get_snapshot() -> Dictionary:
	return _equipped.duplicate(true)
