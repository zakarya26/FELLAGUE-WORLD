# v2.88 — Vehicle Audio Runtime

## Added
- Added a dedicated Godot 4.8 `VehicleAudioRuntime` autoload for client-side 3D vehicle audio presentation.
- Added per-replica engine loop registration and speed/throttle-driven pitch and volume updates.
- Added tire-skid audio driven by replicated/presentation skid intensity and vehicle speed.
- Added 3D collision audio with impact scaling, per-vehicle cooldown, distance attenuation, and a bounded concurrent voice count.
- Added vehicle damage response hooks and immediate engine/skid shutdown when a wreck event is received.
- Exposed optional `AudioStream` resources so production engine, skid, and collision recordings can be assigned without shipping fabricated placeholder sounds.

## Integration contract
- Vehicle spawn code should call `register_vehicle_audio(vehicle_id, vehicle_node)` after creating each local replica.
- The vehicle physics/presentation adapter should call `update_vehicle_audio(vehicle_id, speed_mps, throttle, skid_amount, health_ratio)` on its physics tick.
- Local collision presentation should call `present_vehicle_collision(vehicle_id, impact_speed, world_position)`.
- Vehicle despawn code should call `unregister_vehicle_audio(vehicle_id)`.
- These functions are presentation-only. Server-authoritative movement, collision validation, damage, and destruction remain unchanged.

## Asset and runtime notes
- No audio assets were fabricated. Assign loopable engine streams and suitable skid/collision streams in project content setup.
- Engine stream assets should be configured to loop; one-shot collision assets should be non-looping.
- Actual Godot editor import, audio playback, spatial attenuation, and Android device profiling remain required validation steps.
