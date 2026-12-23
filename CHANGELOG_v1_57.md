# FELLAGUE WORLD v1.57 — No-rock validation and consistency pass

## Fixed
- Updated the static audit to validate the v1.56 no-rock design instead of obsolete exposed-rock, rock-scatter, and rock-palette expectations.
- Updated validation for the current aircraft terrain look-ahead distance (2,200 m) and sprint tuning (9.2 m/s).
- Updated animation validation to resolve the six documented action aliases through the character's gameplay fallback clips rather than incorrectly requiring alias names inside `body.glb`.
- Corrected tab indentation in the `ACTION_FALLBACKS` dictionary in `fellague_character.gd`.

## Preserved
- No changes to combat, weapons, bots, storm schedule, world dimensions, region layouts, authored facilities, or the no-rock visual design.
- Existing animation assets and gameplay fallback mappings remain intact.

## Validation
- `python tools/static_check.py`: 249 passed, 0 failed.
- `python -m py_compile tools/*.py`: passed.
- ZIP integrity: checked after packaging.
- Godot 4.8 runtime/import validation: not run; Godot executable is unavailable in this environment.
- Historical `tools/verify_reorg.py`: still contains stale v1.32 baseline assumptions and is not treated as a v1.57 release gate; its remaining findings are documented separately rather than silently rewriting historical approval hashes.
