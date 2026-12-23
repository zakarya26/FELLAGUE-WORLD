# TEST REPORT v1.6 — Daylight depth and warning cleanup

- `python3 tools/static_check.py`: **144 passed, 0 failed**.
- The two exact warning sources shown in the user's Godot screenshot were corrected without changing gameplay math.
- Static checks cover project paths, cross-module references, world/map consistency, terrain streaming budgets, asset references and the new lighting/warning guards.
- Runtime validation not performed: Godot 4.8 executable is unavailable in this environment. No engine parse, scene run, visual result or phone FPS result is claimed.
