# FELLAGUE WORLD

FELLAGUE WORLD is a multiplayer Battle Royale project for Android and PC, built with Godot 4.8 and a regional Python matchmaking/account backend.

## Current package

- 25-region Antarctic world and region architecture
- Dedicated-server matchmaking, fleet operations, and reconnection
- Authoritative movement, shot, projectile, combat, and hit registration
- Rig-calibrated skeletal hit volumes with 183-joint GLB validation
- Vehicle replication, damage, handling, repair, and garage systems
- Spectator replay, cinematic cameras, public minimap, and broadcast feeds
- Clan, tournament, leaderboard, season, battle-pass, and progression systems

## Run

Open `project.godot` in Godot 4.8. The main scene is `scenes/main/lobby.tscn`.

## Validation

```bash
python3 tools/static_check.py
python3 tools/audit_project_integrity_v3075.py
python3 tools/audit_skeletal_hitbox_calibration_v3083.py
python3 -m pytest -q tests/backend
```

Static and contract checks do not replace Godot 4.8 runtime, Android, or live multiplayer testing.

## Latest release notes

- `CHANGELOG_v3_08_3_PRECISION_HITBOX_SKELETAL_VALIDATION.md`
- `TEST_REPORT_v3_08_3_PRECISION_HITBOX_SKELETAL_VALIDATION.md`
- `CHANGELOG_v3_07_9_COMBAT_DAMAGE_STATISTICS_INTEGRITY.md`
- `CHANGELOG.md`
