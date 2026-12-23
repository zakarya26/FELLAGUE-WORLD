extends SceneTree

func _initialize() -> void:
	var inventory := InventoryComponent.new()
	inventory.slot_capacity = 3
	inventory.weight_capacity = 10.0
	var medkit := InventoryItemDefinition.new()
	medkit.item_id = &"medkit"
	medkit.display_name = "Medkit"
	medkit.max_stack = 2
	medkit.unit_weight = 1.0
	var rifle := InventoryItemDefinition.new()
	rifle.item_id = &"rifle"
	rifle.display_name = "Rifle"
	rifle.category = InventoryItemDefinition.ItemCategory.WEAPON
	rifle.equipment_slot = InventoryItemDefinition.EquipmentSlot.PRIMARY
	rifle.max_stack = 1
	rifle.unit_weight = 4.0
	var definitions: Array[InventoryItemDefinition] = [medkit, rifle]
	assert(inventory.initialize(definitions) == OK)
	inventory.clear_inventory()
	assert(inventory.add_item(&"medkit", 5) == 1)
	assert(inventory.get_quantity(&"medkit") == 4)
	assert(inventory.add_item(&"rifle", 1) == 0)
	var loadout := EquipmentLoadout.new()
	assert(loadout.equip(&"rifle", inventory))
	assert(loadout.get_equipped(InventoryItemDefinition.EquipmentSlot.PRIMARY) == &"rifle")
	assert(inventory.get_quantity(&"rifle") == 0)
	assert(loadout.unequip(InventoryItemDefinition.EquipmentSlot.PRIMARY, inventory))
	assert(inventory.get_quantity(&"rifle") == 1)
	assert(inventory.remove_item(&"medkit", 3))
	assert(inventory.get_quantity(&"medkit") == 1)
	print("Inventory tests passed.")
	quit(0)
