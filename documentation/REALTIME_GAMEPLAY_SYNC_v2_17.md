# FELLAGUE WORLD v2.17 — Real-time Gameplay Synchronization

## Scope
Adds a transport-agnostic backend primitive for authoritative gameplay replication. It is designed to sit behind an authenticated WebSocket/ENet gateway; this release does not implement or claim a live socket transport or Godot runtime integration.

## Server-authoritative frames
`backend.fleet.realtime_gameplay_sync.RealtimeGameplaySync.publish_frame()` accepts snapshots only when `server_authorized=True`, enforces strictly increasing per-match ticks, rejects non-JSON/NaN state, and caps snapshots at 192 KB. `poll_frames()` returns ordered frames after a tick cursor with a maximum batch of 64.

## Client inputs
`submit_input()` requires an authenticated player context, accepts only movement/look axes, gameplay buttons and a bounded weapon slot, validates ranges/types, enforces monotonic per-player sequence numbers, and applies a configurable per-second input cap. Client inputs are queued as intent only; they do not directly modify health, position, inventory, hit results or match state. `consume_inputs()` is restricted to the authoritative game-server adapter.

## Integration contract
1. Authenticate player identity and match membership before calling `submit_input`.
2. Bind `server_authorized=True` exclusively inside a trusted game-server service after authenticating its workload identity; never expose this flag to clients or a public HTTP payload.
3. The game server validates movement, collision, fire cadence, ammo, line of sight, damage and weapon rules, then publishes the resulting authoritative frame.
4. Replicate frames through a secure WebSocket/ENet transport with TLS where applicable, bounded queues, backpressure, reconnect cursors and per-match authorization.
5. Retain/prune old frames and inputs according to operational retention policy; this module intentionally does not delete frames automatically.

## Limitations
No live network transport, Godot 4.8 scene/script hookup, client interpolation/prediction, hit validation implementation, cloud deployment, or real multi-device match was run in this environment. The module and tests validate backend protocol primitives only.
