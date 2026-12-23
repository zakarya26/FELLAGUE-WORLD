# TEST REPORT v1.4

## Verdict
**Static validation: PASSED. Godot 4.8 validation: NOT RUN.**
The build environment has no Godot (`which godot godot4` returns nothing and there is no network to fetch it), so nothing that needs the engine was executed: no headless import, no script parse by Godot, no scene opened, no gameplay, no touch test. The ZIP therefore does **not** meet the condition "entire project passes validation". It is delivered with that gap stated, plus a one-command runner for you to close it: `bash tests/run_godot_validation.sh`.

## What was executed, and the result

| # | Check | Command | Result |
|---|---|---|---|
| 1 | Static check: bracket balance, tab indentation, unique functions, `extends`, unique `class_name`, every `res://` path, cross-module member references, tree-free world, world constants (2000 m, chunk tiling, LOD ratios), zone table (25 zones, all kinds have layouts), streaming coverage and triangle budgets, asset validity, main scene | `python3 tools/static_check.py` | **134 passed, 0 failed** |
| 2 | Reorganisation proof | `python3 tools/verify_reorg.py` | **45 passed, 0 failed** |
| 3 | Dependency map and registries regenerated from the files | `python3 tools/gen_docs.py` | 52 module links, **0 cycles** |
| 4 | Fault injection into the static check (tree scatter call, tree asset, misspelled cross-module call, unclosed bracket, chunk size that no longer tiles the world, missing asset path, zone kind without layout, tree guard removed) | manual | **8 of 8 caught** |
| 5 | Fault injection into the reorganisation verifier (deleted file, altered `body.glb`, stray script edit, empty folder, wrong scene resource id, stale `res://` path) | manual | **6 of 6 caught** |
| 6 | Terrain shape, simulated with a stand-in noise (not Godot's FastNoiseLite, so approximate): height range, walkable share, flatness at points of interest | python simulation | about 93% of ground under 25 degrees, 99% under 45; points of interest flat (95th percentile under about 10 degrees); peaks about 100 m |

## Reorganisation proof (check 2 in detail)
- Original inventory: 65 files (SHA-256 recorded in `documentation/reorg/inventory_before.json`). Final project: 85 files.
- **Lost files: 0.** 54 files were moved (map in `documentation/reorg/move_map.json`), none renamed, none copied.
- **Binary assets changed: 0.** All 31 models, both icons and `body.glb` are byte-identical. `body.glb` still has exactly 57 animations; every clip named in code exists in it, including the `Rifle_` / `Pistol_` + `Idle, Walk, Run, Back, Left, Right` family.
- 47 files identical byte for byte. 18 text files differ only by repaired `res://` paths (the verifier rebuilds each original from the new file and matches the hash); the one intentional exception is `tools/static_check.py`, rewritten to look scripts up by name.
- Referrers were listed before moving (`move_map.json`, key `referenced_by`). Two moved scripts have no path referrer because they are global classes (`Actor`, `Zone`); their users were found by class name in the dependency map.
- All three scenes: every resource they load exists, every resource id is defined and used, each has a root node, each script has `extends`. The main scene is `scenes/main/lobby.tscn`; the two `change_scene_to_file` targets exist.
- No duplicate `class_name`, no duplicate script names, no empty folders. The character scene is instantiated from exactly two scripts: `actor.gd` (every fighter) and `lobby.gd` (the lobby preview).

## What was NOT executed

| Requested | Status |
|---|---|
| Godot 4.8 headless validation / import | Not run: Godot unavailable here |
| Every scene loading in the engine | Checked statically only |
| Running the project and playing it | Not done |
| Mobile controls and camera behaviour on a device | Not done. `tests/controls/controls_test.gd` simulates simultaneous joystick, look, fire, jump and heal touches; written, not run |
| Collision and physics behaviour | Not done. `tests/terrain/terrain_test.gd` builds real chunks and checks borders, collision and the manager; written, not run |
| Animation behaviour | Not done. `tests/animation/animation_test.gd` loads the character and plays all 57 clips; written, not run |
| Performance on Android | Not measured. Only a triangle budget estimate: at most 170,000 terrain triangles at high quality |
| Multiplayer | Does not exist, therefore not tested |

Errors Godot itself would report: unknown, because it was never run. The four tests and the runner were written without being able to execute them, so they themselves may need small fixes.

## Known issues and incomplete systems (found while inspecting)
- `actor.gd` and `game.gd` are large and tightly coupled (documented in `SYSTEM_DEPENDENCIES.md`).
- Bots far from the player stay frozen until ground streams in around them.
- No navigation mesh, audio system, occlusion culling, cave interiors, lake reflections, clouds or multiplayer.
- Google Play blockers from earlier (asset licences, head likeness, signing key) are unchanged: see `store/`.
