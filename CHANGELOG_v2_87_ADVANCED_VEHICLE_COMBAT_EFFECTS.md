# v2.87 — Advanced Vehicle Combat Effects

## Added
- Added an autoloaded `VehicleCombatEffects` presentation adapter connected to the authoritative vehicle explosion and fuel-leak signals.
- Added a bounded pool of eight reusable CPU particle effect roots for vehicle blast bursts and rising smoke, suitable for the existing mobile GL Compatibility renderer.
- Added bounded per-vehicle fuel-leak flame visuals attached to registered local vehicle replicas, with clean teardown when leakage stops or a vehicle visual is unregistered.
- Added optional exported 3D audio streams for explosion and fuel-fire presentation; no audio assets are fabricated or assumed.
- Added camera-shake and fire-visual signals so the camera and vehicle presentation layers can connect without coupling this adapter to gameplay state.

## Authority and safety boundaries
- This adapter is presentation-only. It does not calculate or apply player damage, vehicle damage, chain reactions, fuel depletion, or destruction.
- Explosion events continue to originate from the server-authoritative `VehicleReplication` event pipeline and its deduplication checks.
- Fuel leakage continues to be decided by the server-authoritative vehicle runtime. Clients only render the received presentation state.
- Effects are bounded (8 explosion roots and 64 simultaneous fuel-fire visuals) to limit mobile CPU, memory, and draw-call pressure.

## Validation
- Full Python backend suite: 711 passed with `PYTHONPATH=.`.
- Focused v2.87/v2.86/v2.85 contract tests: 12 passed.
- Godot 4.8 executable was not available in this environment; editor import, runtime rendering, Android profiling, and multi-device validation remain required.
