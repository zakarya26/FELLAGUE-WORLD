# FELLAGUE WORLD — Development Roadmap

## Phase 1 — Correctness and reliability

1. Fix rapid SQLite backup retention ordering.
2. Fail closed on malformed matchmaking allocations and invalid ENet endpoints.
3. Add strict allocation, reservation, reconnect, and heartbeat timeout handling.
4. Remove stale or stale-only in-memory matchmaking assumptions.
5. Establish a bounded full-suite and Godot headless CI path.

## Phase 2 — Authoritative multiplayer

1. Complete server-owned match lifecycle, drop sequencing, loot, and elimination ordering.
2. Validate every movement, shot, inventory, vehicle, and spectator RPC server-side.
3. Add snapshot history limits, adaptive replication budgets, packet-loss recovery, and replay-safe reconnect.
4. Add squads, party identity, team spawning, and team win rules.
5. Expand dedicated-server crash checkpoints to include live match state.

## Phase 3 — Combat and Battle Royale flow

1. Complete aircraft/drop spawning and controlled insertion.
2. Tune weapon recoil, bloom, pellet, projectile, and hitbox behavior.
3. Implement deterministic loot placement and scarcity across all 25 regions.
4. Complete safe-zone transitions, gas damage, match phases, and winner presentation.
5. Add vehicle combat, repair, seating, traversal, and passenger protection end-to-end.

## Phase 4 — World and visual direction

1. Give every region meaningful landmarks, routes, cover, loot density, and unique identity.
2. Improve lobby, character, HUD, map, match-end, and spectator visual hierarchy.
3. Replace procedural concept surfaces with authenticated low-memory art assets where available.
4. Optimize terrain streaming, authored compound loading, shadows, particles, and LOD for phones.

## Phase 5 — Production operations

1. Deploy regional identity, matchmaking, and dedicated-server hosts.
2. Add secrets, metrics, tracing, alerts, deployment rollbacks, and DDoS protections.
3. Run multi-region, multi-device, packet-loss, and live soak tests.
4. Add signed builds, anti-cheat telemetry, abuse detection, and release rollback gates.
