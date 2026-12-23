class_name InventoryModule
extends Node

## Scene-level adapter. Assign item definitions in the Inspector or from a host script.
@export var item_definitions: Array[InventoryItemDefinition] = []
@export var inventory: InventoryComponent
@export var equipment: EquipmentLoadout

func _ready() -> void:
	if item_definitions.is_empty():
		item_definitions = InventoryDefaultCatalog.create_definitions()
	if inventory == null:
		inventory = InventoryComponent.new()
		inventory.name = "InventoryComponent"
		inventory.item_definitions = item_definitions
		add_child(inventory)
	else:
		var error := inventory.initialize(item_definitions)
		if error != OK and error != ERR_FILE_NOT_FOUND:
			push_error("InventoryModule: initialization failed (error %d)." % error)
	if equipment == null:
		equipment = EquipmentLoadout.new()
		equipment.name = "EquipmentLoadout"
		add_child(equipment)

func pickup(item_id: StringName, quantity: int = 1) -> int:
	if inventory == null:
		return quantity
	return inventory.add_item(item_id, quantity)

func equip_item(item_id: StringName) -> bool:
	return equipment != null and equipment.equip(item_id, inventory)

func unequip_slot(slot: int) -> bool:
	return equipment != null and equipment.unequip(slot, inventory)
