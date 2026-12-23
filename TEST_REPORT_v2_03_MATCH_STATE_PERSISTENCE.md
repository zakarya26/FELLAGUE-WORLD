# Test Report — v2.03

- Command: `python -m unittest discover -s tests/backend -v`
- Result: **122 tests passed, 0 failures, 0 errors**.
- `python -m py_compile backend/fleet/match_state_persistence.py`: passed.
- `python -m json.tool backend/fleet/fleet_config.example.json`: passed.
- ZIP archive integrity (`unzip -t`): checked after packaging.
- Godot runtime validation: not performed; a Godot 4.8 executable was not available in this test environment.

The tests validate backend checkpoint logic with injected adapters. They do not prove a live Godot match can be captured or restored until the dedicated server adapters are connected and tested in an actual server runtime.
