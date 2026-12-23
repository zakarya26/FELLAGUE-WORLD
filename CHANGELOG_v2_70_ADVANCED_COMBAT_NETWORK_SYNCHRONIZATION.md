# v2.70 — Advanced Combat Network Synchronization

## Added
- Added server-side counters for received/accepted shot requests, unauthorized requests, replay attempts, cadence rejections, dead/wrong-weapon rejections, empty-ammo rejections, registered hits, and misses.
- Added a server-only diagnostics accessor that returns a deep copy of combat network counters.
- Added a match-scoped stable `shot_id` derived from match ID, authenticated sender peer ID, and the monotonic request sequence.
- Included the originating `shot_id` in authoritative shot and damage events so clients, telemetry, and replay tooling can correlate hit registration with the shot that caused it.
- Reset combat network counters when a new match is initialized.

## Authority and safety
- Clients still submit only a weapon identifier and monotonic request sequence; they cannot submit a target, hit result, damage amount, or client-controlled rewind timestamp.
- The host remains responsible for authentication, cadence, alive/loadout checks, ammunition consumption, historical hit evaluation, team filtering, damage, and elimination.
- Replayed requests remain rejected, and request IDs are consumed before cadence/ammunition checks.

## Integration note
- `get_combat_network_diagnostics()` is available to server-side diagnostics code only.
- Shot and damage event payloads now carry `shot_id`; consumers should treat it as a correlation identifier, not as authority.
- Live multi-client testing, Godot 4.8 runtime validation, and Android/network-condition testing remain required.
