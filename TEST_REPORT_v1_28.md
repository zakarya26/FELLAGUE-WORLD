# Test Report — FELLAGUE WORLD v1.28

- Static project validation: **222 passed, 0 failed** (`python3 tools/static_check.py`).
- Python tool syntax validation: **passed** (`python3 -m py_compile tools/*.py`).
- ZIP integrity: checked after packaging.
- Godot 4.8 editor/runtime validation: **not run** (Godot executable unavailable in this environment).
- Shader compilation, in-game visual comparison, Android GPU performance and device frame rate: **not verified**.

The colour palette changes are source-level updates. Final visual matching must be confirmed in Godot on the target device.
