# FELLAGUE WORLD v1.69 — Server-authoritative loot and inventory transactions

## Implemented
- Added a server-owned loot registry with monotonically assigned pickup IDs.
- Added an allowlisted item catalog matching the project's inventory resources.
- Added pickup requests that transmit only a server-issued loot ID; the server validates match state, player membership, alive state, initialized position, pickup distance, quantity, stack cap, and slot capacity.
- Added drop requests that transmit only item ID and quantity; ownership is checked by the server and the drop position is calculated from the server-accepted player position and facing.
- Added reliable loot snapshots and per-player inventory snapshots for connected clients.
- Server inventory is cleared when a peer disconnects or the session resets.
- Loot positions are validated against a bounded world envelope.

## Integration boundary
- This is the authoritative transaction layer. Region spawn controllers must call `NetSession.register_server_loot(item_id, quantity, position)` to create map loot, and world pickup visuals/UI must consume `loot_state_changed` and call `request_loot_pickup(id)`.
- It does not yet automatically populate all 25 regions, instantiate pickup visuals, or connect the existing local InventoryComponent UI. Those are the next integration tasks.
- Static source checks only; Godot 4.8 runtime, dedicated-server deployment, and multi-device tests have not been run.
