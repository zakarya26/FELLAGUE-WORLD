# v1.47 Static Validation Report

- Static project validation: **244 passed, 0 failed** (`python3 tools/static_check.py`).
- New squad deployment, combat scanning, close-range movement, and safe-zone pacing: source-level checks passed.
- Friendly-fire protection remains enforced by `Actor.team_id` checks in target selection and damage application.
- ZIP integrity: verified after packaging.
- Godot editor/runtime launch: not available in this environment; GDScript runtime parsing and gameplay still require Godot 4.8.
- Android FPS, match-entry time, and actual bot firefights: not device-tested and must be confirmed in-game.
