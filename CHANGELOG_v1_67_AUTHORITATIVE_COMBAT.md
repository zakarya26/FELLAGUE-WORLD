# FELLAGUE WORLD v1.67 — Server-authoritative combat foundation

## Added
- Added a server RPC for weapon fire requests. The client sends only a weapon identifier; it does not submit a claimed victim or damage amount.
- Server owns per-peer health, alive state, ammunition counts and weapon fire cadence for five weapon classes.
- Server derives shot direction from the latest accepted replicated yaw/pitch and tests a simple target-body radius against replicated positions.
- Server broadcasts reliable damage/shot events; the local Actor can consume authoritative health updates when its network identity is bound.
- Actor submits its movement/aim sample after physics movement during an allocated online match.
- First movement sample now establishes a bounded spawn position; later samples are displacement-limited. Client-provided alive state is ignored in favor of server combat state.

## Limitations — not production-ready
- The dedicated server still does not load the full world physics, so server hit validation uses a simplified geometric body-radius test and cannot yet validate wall occlusion, hitboxes, headshots, shotgun pellets, recoil/spread, reload transactions, loot, or anti-cheat comprehensively.
- The game currently lacks a complete online match scene/spawn flow and a full remote-actor presentation layer. This commit adds the authoritative combat protocol foundation, not a finished online shooter.
- Reconnection, persistence, TLS/account authentication, DDoS protection, regional hosting, telemetry, and load testing remain outstanding.
- Godot runtime and multi-device tests were not run in this environment.
