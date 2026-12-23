class_name InventoryItemDefinition
extends Resource

## Data-only item definition. Model paths are optional and are not loaded by this resource.
enum ItemCategory { CONSUMABLE, AMMO, WEAPON, EQUIPMENT, KEY, RESOURCE, QUEST }
enum EquipmentSlot { NONE, PRIMARY, SECONDARY, BACKPACK, HEAD, BODY, UTILITY }

@export var item_id: StringName
@export var display_name: String = "New Item"
@export_multiline var description: String = ""
@export var category: ItemCategory = ItemCategory.RESOURCE
@export_range(1, 999, 1) var max_stack: int = 1
@export_range(0.0, 1000.0, 0.01) var unit_weight: float = 0.0
@export var equipment_slot: EquipmentSlot = EquipmentSlot.NONE
@export_file("*.glb", "*.gltf", "*.tscn") var world_model_path: String = ""
@export_file("*.png", "*.webp", "*.jpg") var icon_path: String = ""

func is_valid_definition() -> bool:
	return not String(item_id).strip_edges().is_empty() and max_stack > 0 and unit_weight >= 0.0
