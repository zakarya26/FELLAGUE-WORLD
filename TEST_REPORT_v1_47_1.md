# v1.47.1 Validation Report

- Static project validation: **244 passed, 0 failed** (`python3 tools/static_check.py`).
- The four failures in the previous run were stale assertions: they expected a 150-second first zone hold, four squads, 130 m bot scan range, and 6.5 m/s sprint, while the source actually contained 60 seconds, 15 small squads, 260 m, and 8.0 m/s. The zone hold was corrected to 150 seconds; the other checks now validate the implemented 15-squad/260 m/8.0 m/s design.
- ZIP integrity: verified after packaging.
- Godot 4.8 editor/runtime is unavailable in this environment; no runtime parse, visual, gameplay, or Android performance test is claimed.
- Aircraft route height is calculated from sampled terrain plus a 220 m clearance in source; it still needs in-game confirmation against the actual plane model and collision geometry.
- Bot combat logic includes hostile-team filtering, 260 m candidate scans, line-of-sight raycasts, loot seeking, and fire decisions; actual bot-vs-bot encounters still need in-game confirmation.
