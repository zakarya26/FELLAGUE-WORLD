# FELLAGUE WORLD v1.25 — Validation Report

## Scope
Region-specific facility architecture added cumulatively on top of v1.24. Five new GLB facilities are assigned across all 20 previously reinforced non-military regions.

## Automated validation
- `python3 tools/static_check.py`: **216 passed, 0 failed** (includes checks for all five new GLBs, region assignments, unique facility pairs, preloads, and foundation footprints).
- `python3 -m py_compile tools/*.py`: passed.
- `python3 tools/verify_reorg.py`: **47 passed, 0 failed**; all 65 original inventory entries preserved.
- All nine facility GLBs loaded successfully with trimesh; bounds were inspected to confirm foundation dimensions cover the model footprints.
- ZIP integrity: checked after packaging.

## Not verified in this environment
- Godot 4.8 import/parser/runtime: not run because a Godot executable is unavailable.
- Actual in-game collision behaviour, building/terrain intersections, Android frame time, memory use, and device gameplay: not run.
- Therefore, this report does not claim final runtime or phone-performance verification.

## Preservation
- Built only from the selected FELLAGUE WORLD v1.24 archive.
- No third-party repository files or other saved projects were imported.
