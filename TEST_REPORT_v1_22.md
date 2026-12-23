# FELLAGUE WORLD v1.22 — Validation Report

## Change under test
Wilderness terrain features are now suppressed inside the complete 620 m radial POI construction blend. The previous implementation only excluded features within 60 m beyond the 460 m POI perimeter, allowing props in the outer construction shoulder.

## Validation
- `python3 tools/static_check.py`: **210 passed, 0 failed**.
- `python3 tools/verify_reorg.py`: **47 passed, 0 failed**; all 65 original inventory entries preserved.
- `python3 -m py_compile tools/*.py`: passed.
- ZIP integrity and clean extraction: passed after packaging (see final package audit).
- Godot 4.8 import/runtime: not run; executable unavailable.
- Android device performance and gameplay: not run.

## Scope preservation
No external repository files were copied into the project. The change is limited to wilderness feature exclusion and its validation/documentation.
