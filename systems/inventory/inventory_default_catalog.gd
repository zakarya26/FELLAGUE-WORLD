class_name InventoryDefaultCatalog
extends RefCounted

## Starter catalog references existing project models without modifying them.
static func create_definitions() -> Array[InventoryItemDefinition]:
	var definitions: Array[InventoryItemDefinition] = []
	for path in [
		"res://systems/inventory/items/rifle.tres",
		"res://systems/inventory/items/pistol.tres",
		"res://systems/inventory/items/shotgun.tres",
		"res://systems/inventory/items/smg.tres",
		"res://systems/inventory/items/sniper.tres",
		"res://systems/inventory/items/backpack_small.tres",
		"res://systems/inventory/items/backpack_large.tres",
		"res://systems/inventory/items/rifle_ammo.tres",
		"res://systems/inventory/items/pistol_ammo.tres",
		"res://systems/inventory/items/shotgun_shells.tres",
		"res://systems/inventory/items/medkit.tres",
		"res://systems/inventory/items/heat_injector.tres",
		"res://systems/inventory/items/rare_key.tres",
		"res://systems/inventory/items/mech_interference_key.tres"
	]:
		var definition := load(path) as InventoryItemDefinition
		if definition != null:
			definitions.append(definition)
	return definitions
