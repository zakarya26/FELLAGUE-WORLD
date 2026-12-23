# Authoritative loot protocol (v1.69)

The dedicated server owns the loot registry and each human player's match inventory.
Clients must never send item quantities or world positions for a pickup/drop transaction.

## Server map integration
Call from a server-side region spawn controller:
`NetSession.register_server_loot("rifle_ammo", 30, Vector3(x, y, z))`
The method returns a server-issued integer pickup ID (or 0 if rejected).

## Client integration
- Subscribe to `NetSession.loot_state_changed(snapshot)` and create/update/remove world pickup actors from the snapshot.
- Call `NetSession.request_loot_pickup(pickup_id)` when the player interacts with a visible pickup.
- Call `NetSession.request_loot_drop(item_id, quantity)` to request a drop.
- Subscribe to `NetSession.player_inventory_changed(peer_id, inventory)` for the local HUD.

## Security rules
- Pickup range is measured from the last server-accepted player position.
- Item IDs are allowlisted; quantity and stack size are clamped.
- Inventory capacity is limited to 24 distinct item stacks.
- Dead, uninitialized, disconnected, or non-match peers cannot transact.
- Drop location is calculated by the server, never accepted from the client.

## Current limitations
The protocol is not yet wired to authored region spawn points or a 3D pickup actor. Local offline inventory persistence is separate from this match-only authoritative inventory and must not be treated as trusted online state.
