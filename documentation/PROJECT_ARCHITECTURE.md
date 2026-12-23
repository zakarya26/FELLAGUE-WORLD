# PROJECT ARCHITECTURE

FELLAGUE WORLD, Godot 4.8. Open polar battle-royale prototype: 12000 x 12000 m streamed world, 25 zones, one player, 7 bots.
The reorganisation moved files into the module layout below. **No code was rewritten, no system was duplicated, no file was lost** (proof: `tools/verify_reorg.py`).

## Layout

| Folder | Holds |
|---|---|
| `scripts/core/` | `game.gd`: the match orchestrator (flow, safe zone, bots, weather, camera, HUD data). Depends on every system; nothing depends on it. |
| `systems/<domain>/<module>/` | One module per responsibility: scripts of that system (details below). |
| `scenes/main`, `scenes/world`, `scenes/characters/player` | The three scenes: lobby (main scene), match world, FELLAGUE character. |
| `assets/characters`, `assets/weapons`, `assets/vehicles`, `assets/environment/<kind>` | Models, grouped by what they are. The 57 animations are inside `assets/characters/player/body.glb`. |
| `tests/` | Godot headless tests (written, **not yet run**) and the runner script. |
| `tools/` | Python tools: `static_check.py`, `verify_reorg.py`, `gen_docs.py`, character mesh tools. |
| `documentation/` | This folder. `reorg/` keeps the before-inventory and the old-to-new path map. |
| `store/` | Google Play publishing material (ignored by Godot via `.gdignore`). |

## Modules in `systems/`

| Module | Files | Responsibility |
|---|---|---|
| `world/world_generation` | `world_config.gd`, `map_data.gd` | World constants (12000 m, chunks) and the 25-zone table. Pure data, depends on nothing. |
| `world/world_manager` | `world.gd` | Streams terrain and zones around the player, edge walls, `is_ready`, `on_ice`, `sheltered`. |
| `world/world_zones` | `zone.gd` | One zone's buildings, props and loot, by zone kind. Trees are refused (`FORBIDDEN_PROPS`). |
| `terrain/terrain_generation` | `terrain_height.gd`, `terrain_features.gd` | Height, snow/ice/rock classification and colours; wilderness rocks and ice. |
| `terrain/terrain_manager` | `terrain_manager.gd`, `terrain_chunk.gd` | Chunk streaming, level of detail, skirts, trimesh collision. |
| `character/player` | `actor.gd` | One fighter (player or bot): movement, stance, health, weapons in hand, inventory, shooting. |
| `character/skeleton` | `fellague_character.gd` | Builds the body from modules, head and clothes; sockets; plays the 57 clips. |
| `character/animation` | `breathing_modifier.gd` | Breathing on top of the animations. |
| `combat/weapons` | `weapons.gd` | Weapon table (damage, recoil, grip, back-carry) and spread maths. |
| `controls/mobile` | `touch_controls.gd` | Joystick, look area, buttons, HUD drawing. Emits `pressed_button`. |
| `interaction` | `door.gd` | Doors. |
| `ui` | `lobby.gd` | Lobby screen. |
| `optimization` | `settings.gd` | Saved options, quality level, sky/environment builder, sun, blob shadow. |

How modules talk: `game.gd` preloads the modules and connects signals (`pressed_button`, `died`, `dropped`, `landed`). Modules never reference `game.gd`. Full list: `SYSTEM_DEPENDENCIES.md` (no dependency cycles).

## Status of every branch of the requested tree

*Implemented* = has its own files. *Embedded* = works, but lives inside another module (named). *Partial* = some of it works. *Not implemented* = nothing exists, **no empty folder was created for it**.

| Branch | Status | Where / note |
|---|---|---|
| world/world_manager, world_zones, world_generation | Implemented | see table above |
| world/world_streaming | Embedded | `world.gd` (zones) + `terrain_manager.gd` (chunks) |
| terrain/terrain_manager, terrain_generation | Implemented | |
| terrain/terrain_collision, terrain_lod, terrain_materials | Embedded | `terrain_chunk.gd` (trimesh, 2 LODs, vertex-colour material), `terrain_height.gd` (colours) |
| environment/snow_system | Partial | snow/ripple ground shading in `terrain_height.gd`; falling snow particles in `game.gd`; no accumulation/footprints |
| environment/ice_system | Partial | glare-ice patches, slipping (`world.on_ice`), ice shards/glaciers; no cracking/breaking |
| environment/lake_system | Partial | `lake.glb` ice discs placed by `zone.gd`; no reflections |
| environment/weather_system, sky_system, lighting_system | Embedded | fog/blizzard/cold in `game.gd`; procedural sky, sun, shadows in `settings.gd`; no clouds |
| environment/cave_system | Partial | cave props with sheltered volume (`world.sheltered`); no internal passages |
| environment/vegetation_system | Intentionally none | all trees removed by order |
| character/player, skeleton, animation | Implemented | |
| character/movement, physics, equipment | Embedded | `actor.gd`; clothes in `fellague_character.gd` |
| camera/third_person, camera_collision | Embedded | `game.gd` (`SpringArm3D` camera) |
| controls/mobile | Implemented | joystick, touch camera and buttons share `touch_controls.gd`; no separate input manager |
| combat/weapons | Implemented | |
| combat/aiming, shooting, damage, recoil, ammunition | Embedded | `actor.gd`: spread/bloom, recoil kick, tracers, procedural shot sound, ammo |
| inventory | Embedded | `actor.gd`: two weapon slots, ammo, medkits (max 4) |
| interaction | Implemented | `door.gd`; pickups in `zone.gd`/`game.gd` |
| ai/perception, behaviour, combat_ai | Embedded | `game.gd` `_bot_brain` (line-of-sight ray, target choice) |
| ai/navigation | Not implemented | bots steer directly; no navmesh |
| vehicles, mechs | Not implemented | only the drop plane (`assets/vehicles/plane.glb`) |
| multiplayer/* | Not implemented | only hooks: `net_id` on actors, spread seeded per shot. **Multiplayer does not run.** |
| audio | Partial | procedural gunshot sound in `actor.gd`; no audio system, music or footsteps |
| ui | Implemented (lobby) | HUD is drawn by `touch_controls.gd` |
| save_system | Partial | options only (`settings.gd`, `user://settings.cfg`); no progress save |
| optimization | Partial | quality levels, chunk LOD and build budgets; no occlusion culling |

## Rules kept
One manager per job, one `Actor` class for player and bots, one character scene, no copies of systems, no empty folders, names unchanged (files were moved, never renamed).

## Next steps (not done)
Split `actor.gd` (movement / combat / inventory), split HUD from `touch_controls.gd`, navigation mesh for bots, audio system, server-authoritative networking, occlusion culling, cave interiors, lake reflections.
