# FELLAGUE WORLD v3.08.0 — Weapon Authority, Spread & Pellet Audit

## Scope
This release closes a server/client combat-parity gap in authoritative weapon firing. It does not claim full weapon-system completion.

## Changes
- Added server-side weapon profiles for hip spread, ADS spread, and pellet count, aligned with the shared weapon definitions for AK/rifle, SMG, shotgun, sniper, and pistol.
- The server now uses the shared deterministic `WeaponRules.spread_direction` rule for each pellet. Seeds are derived from authenticated peer ID, accepted shot request sequence, and pellet index; clients cannot submit spread, projectile positions, or impact times.
- Aim and stance intent are carried with the existing sequenced state packet. The server clamps stance to the supported enum range.
- Server movement validation now enforces the actual movement penalty for ADS, crouch, and prone, preventing a client from claiming a tight-spread stance while retaining sprint movement.
- Multiplayer stance accuracy bonuses remain disabled until posture and hitbox replication are server-authoritative; offline stance accuracy behavior is preserved.
- Shotgun pellets are simulated individually (bounded to 1–16), each with its own spread, ballistic path, terrain obstruction test, and nearest valid enemy target.
- Pellet hits are aggregated per victim. Effective damage is capped at remaining health, and damage events include pellet count and applied damage. A single trigger still counts as one shot and at most one hit event in the match shot/hit counters.
- Added pellet-level network metrics and included pellet hit summaries and deterministic seed metadata in the authoritative shot event.
- Server bloom state is decayed and reset on match teardown and peer departure.

## Compatibility
- The `_rpc_submit_state` payload gained `aiming` and `stance` parameters. All in-project callers were updated. Client and server builds must be deployed together; mixed old/new protocol builds are not supported.
- Existing weapon IDs and inventory payload shapes are unchanged.

## Known limitations / open risks
- Godot 4.8 parser/runtime was unavailable in this environment; GDScript runtime validation remains required.
- Live ENet multiplayer, client/server visual tracer parity, latency/jitter/packet-loss soak, and Android profiling remain unverified.
- Server hit testing still uses the current simplified player-center hit volume; head/body hitboxes, per-limb multipliers, and server-authoritative posture hitboxes remain a separate follow-up.
- ADS/stance are client-originated input intents. Their movement cost is enforced by the server, but a future input-authority pass should add stronger state transition validation and posture replication.
- Full backend suite was not completed within the execution window. The focused weapon/network regression set is reported separately.
