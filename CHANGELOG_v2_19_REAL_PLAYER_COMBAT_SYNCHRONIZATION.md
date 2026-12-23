# FELLAGUE WORLD v2.19 — REAL PLAYER COMBAT SYNCHRONIZATION

## Changes
- Added monotonically increasing server-owned sequence numbers to all combat events.
- Added authoritative server timestamp and match identity to combat event envelopes.
- Client event receiver rejects unsequenced, duplicate, and out-of-order events.
- Every accepted shot now emits a shot event for both hits and misses; hit metadata identifies the authoritative target.
- Damage remains calculated by the server and is emitted after the corresponding shot event on the reliable RPC channel.
- Existing authoritative reload-start/reload-complete, damage, and elimination events continue through the same ordered event stream.
- Event sequence counters reset with a fresh network-session reset.

## Scope and limitations
This is combat-event synchronization at the Godot networking layer. It does not constitute a full production hitbox/physics rewind system, muzzle/impact VFX integration, or a live multi-device test. Godot 4.8 runtime validation was not available in this environment.
