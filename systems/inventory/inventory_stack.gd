class_name InventoryStack
extends Resource

@export var item_id: StringName
@export_range(1, 999, 1) var quantity: int = 1

func is_valid_stack() -> bool:
	return not String(item_id).strip_edges().is_empty() and quantity > 0
