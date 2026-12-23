# FELLAGUE WORLD v1.74 — Server-Owned Bot Simulation

## Implemented
- Added server-owned bot entities with reserved negative IDs, separate from positive ENet peer IDs.
- Match allocation now creates only the missing bot seats: `60 - connected human players`.
- Dedicated server creates bot state/combat records and simulates movement on a bounded 5 Hz AI step.
- Bots select living opponents outside their team, move toward nearby opponents, and apply server-side rifle damage.
- Bot rifle ammunition and reserve reloads are maintained by the server.
- Human authoritative shots can hit bot entities; bot deaths use the same authoritative elimination event path.
- Bot states are included in the existing state replication packet, and online clients create remote bot presentation actors instead of spawning a duplicate local AI army.
- Spectator target validation now accepts living bot entities as well as human peers.

## Known limitations
- This is a first server-AI slice, not complete production bot intelligence. Bots only acquire opponents inside the configured scan radius and use a simplified direct movement/engagement model.
- Server bot fire currently uses simplified range/damage logic; authoritative world-geometry line-of-sight, cover navigation, parachute/plane behavior, loot decisions, and full weapon variety remain unfinished.
- Bot spectator camera following uses replicated remote actors, but presentation/animation polish still needs runtime testing.
- Godot 4.8 runtime and multi-client tests were not run in this environment.
