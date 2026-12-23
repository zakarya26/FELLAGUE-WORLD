# v2.46 Validation Report — Spectator Mobile Bandwidth & Runtime Efficiency

## Automated checks
- Backend unittest discovery: **421 passed, 0 failed** (415 baseline + 6 new contract tests).
- Project static check (`python tools/static_check.py`): **360 passed, 0 failed**.
- Python `compileall` for backend and backend tests: passed.
- ZIP integrity: verified after archive creation.

## Delivered
- Balanced and data-saver profiles for spectator feed polling.
- Feed request page size adapts to the selected profile (30 balanced / 10 data saver); the gateway is explicitly required to clamp client-provided limits.
- Adaptive polling in balanced mode is bounded from 1.5 to 8 seconds; data-saver mode enforces a minimum 5-second interval.
- Live batches are rendered without accumulating in the replay buffer, preventing unbounded growth during long live spectator sessions.
- Spectator SubViewport now updates only while visible.
- Data-saver mode caps camera/interpolation processing at 24 updates per second.
- Existing server-enforced spectator delay, public-only snapshot rules, and 64-actor cap are unchanged.

## Not run / remaining integration
- Godot 4.8 editor import, GDScript parser, scene load and rendered runtime tests.
- Android device measurements for frame pacing, network bytes, battery, memory, and thermal behavior.
- Production gateway verification of requested-limit clamping, rate limits, and delayed public feed behavior.
- End-to-end tests under packet loss and changing mobile network conditions.

Python contract tests and static checks validate source-level expectations only. They do not establish that GDScript compiles or that data/battery savings have been measured on a real device.
