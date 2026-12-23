# FELLAGUE WORLD v1.72 — AUTHORITATIVE ELIMINATION

## Implemented
- Server finalizes a player's elimination exactly once when authoritative health reaches zero.
- The server marks combat and replicated player state as dead and cancels pending reloads.
- All valid server-owned inventory stacks are dropped at server-tracked death coordinates with small radial offsets.
- The eliminated player's server inventory and equipped loadout are cleared; clients receive the new inventory/loadout and loot snapshots.
- An `eliminated` combat event identifies victim, killer, weapon, death position, and number of dropped stacks.
- Dead clients can request a spectator target; the server rejects requests from living players and rejects dead/nonexistent targets.
- Added a living-player spectator candidate query and a client signal for approved spectator targets.
- Automatically assigns an eliminated player a living spectator target and reassigns watchers when their current target dies.
- Online client-side death handling no longer creates duplicate local loot or independently declares a match result.

## Not yet implemented
- A spectator camera/controller and spectator UI are not wired to the target signal yet.
- Bot deaths are not yet processed by this human-peer authoritative elimination path.
- Match winner/placement calculation and post-match results are not yet server-authoritative.
- Godot runtime, dedicated server, multi-device and Android tests have not been run.
