# FELLAGUE WORLD v3.08.2 — Character Animation & Hitbox Synchronization

## Scope
Synchronize server-approved character pose metadata with remote animation presentation and make lag-compensated hit volumes follow historical posture transitions.

## Implemented
- Server derives coarse locomotion state, horizontal speed, and vertical speed from accepted movement samples. No client-supplied animation clip name or animation timing is accepted.
- Server rejects stance values outside the supported standing/crouching/prone range instead of silently clamping malformed requests into a different posture.
- Server records aiming, stance, locomotion metadata, and a bounded hitbox posture scale in its movement history.
- Stance hitbox height transitions are blended over 0.18 seconds and the historical interpolated scale is used during lag-compensated hit evaluation.
- Authoritative snapshots now carry bounded stance/aiming/locomotion/speed fields. Older or shorter snapshots remain backward-compatible through safe defaults.
- Client presentation interpolates the animation metadata alongside position and rotation and emits a separate animation-state signal.
- Remote actors map the server-derived coarse state to local animation clips; clip names remain local presentation choices and are never trusted by hit validation.
- Remote loadout visuals are applied when available so weapon-specific animation prefixes can be selected.
- No database migration or persistent player-data rewrite was required.

## Important boundary
This is coarse pose synchronization, not full skeletal animation replication. The server still uses its own bounded anatomical volumes, historical root/yaw, and blended stance profile. Exact bone-driven hitboxes, jump/landing ground-contact validation, and animation-rig calibration remain follow-up runtime work.
