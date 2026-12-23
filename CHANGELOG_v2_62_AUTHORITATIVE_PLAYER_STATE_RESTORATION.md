# v2.62 — Authoritative Player State Restoration

- Disconnected-player snapshots are now versioned and bound to the authenticated account and exact match ID.
- Restore preflight rejects expired, mismatched, malformed, out-of-bounds, non-finite, eliminated, or invalid-inventory snapshots instead of silently creating a fresh player in a live match.
- Reconnection restores server-owned position/orientation/alive state, health/combat ammunition, inventory, loadout, and match statistics to the new peer ID.
- A reliable server-authoritative restore RPC sends the restored state to the reconnecting client and emits `authoritative_player_state_restored` for the player controller/UI to reconcile presentation.
- The reconnect allocation's match ID is set before the network handshake so the client can validate the restore payload.

This remains an in-memory regional dedicated-server recovery path. It does not provide cross-process durable simulation snapshots or automatic transfer of a live match to a different machine. The local `Actor` now subscribes to `authoritative_player_state_restored` and applies the restored transform, health, team, inventory, loadout, and ammunition; it also reads the cached snapshot if it is instantiated after the RPC arrives. Godot 4.8 runtime and Android device testing remain required.
