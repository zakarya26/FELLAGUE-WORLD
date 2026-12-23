# Test Report — FELLAGUE WORLD v1.29

- Static project validation: **222 passed, 0 failed** (`python3 tools/static_check.py`).
- Cumulative preservation audit: **47 passed, 0 failed** (`python3 tools/verify_reorg.py`); all 65 original inventory entries retained.
- Python tool syntax validation: **passed** (`python3 -m py_compile tools/*.py`).
- GLB load and finite-bounds audit: **41/41 passed** using trimesh.
- ZIP integrity: checked after packaging and clean extraction.
- Godot 4.8 editor/runtime validation: **not run** (Godot executable unavailable in this environment).
- Shader compilation, in-game visual comparison, Android GPU performance, collision behaviour in runtime, and device frame rate: **not verified**.

This is a validation-integrity maintenance release. It does not claim new in-game visual or gameplay changes.
