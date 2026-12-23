# Test Report — FELLAGUE WORLD v2.21

## Automated checks
- `python -m unittest discover -s tests/backend -q`: **261 tests passed, 0 failures, 0 errors**.
- Python source compilation: passed.
- Example fleet JSON validation with `python -m json.tool`: passed.
- Final ZIP archive integrity with `unzip -t`: passed.

## Not run
- Godot 4.8 editor/headless parser or runtime test: Godot executable unavailable in this environment.
- Real multiplayer session across separate devices/networks: not run.
- Production fleet deployment: not performed.

The Python tests include static GDScript contract checks. They do not substitute for parsing/running the GDScript in Godot or testing live network conditions.
