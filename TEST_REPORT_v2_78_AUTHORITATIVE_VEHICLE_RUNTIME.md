# v2.78 Test Report

- Focused vehicle regression suite: **33 passed** (v2.76 damage, v2.77 operational profile, and v2.78 runtime tests).
- New v2.78 tests: **5 passed**.
- Verified healthy acceleration/steering, engine-damage acceleration penalty, wreck immobilization, stale-profile rejection, replayed-input rejection, and invalid delta rejection.
- Full repository test run was attempted with `PYTHONPATH=.` but exceeded the 300-second execution limit after reaching approximately 74%; it is not reported as a complete pass.
- Godot 4.8 runtime, Android build/device, live multiplayer replication, and production physics were not exercised.
