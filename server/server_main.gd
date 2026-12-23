extends Node

## Minimal scene for headless matchmaking hosts. No 3D world is loaded here.
func _ready() -> void:
	if not NetSession.is_server:
		push_error("Dedicated server scene started without a listening ENet server.")
