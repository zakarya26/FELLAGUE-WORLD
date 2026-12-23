# SYSTEM DEPENDENCIES

Generated from `preload`, `class_name` use, scene switches, signal connections and scene scripts. `A -> B` means *A uses B*.

## Dependency list

| From | To | How |
|---|---|---|
| `scenes/characters` | `systems/character/skeleton` | script: fellague_character.gd |
| `scenes/main` | `systems/ui` | script: lobby.gd |
| `scenes/world` | `scripts/core` | script: game.gd |
| `scripts/core` | `assets/environment/props` | asset: ammo_box.glb, heatpack.glb, medkit.glb |
| `scripts/core` | `assets/equipment` | asset: backpack_large.glb, backpack_small.glb |
| `scripts/core` | `assets/vehicles` | asset: plane.glb |
| `scripts/core` | `scenes/main` | scene switch: lobby.tscn |
| `scripts/core` | `systems/character/player` | class: Actor; signal: died, dropped, landed |
| `scripts/core` | `systems/combat/weapons` | preload: weapons.gd |
| `scripts/core` | `systems/controls/mobile` | preload: touch_controls.gd; signal: pressed_button |
| `scripts/core` | `systems/optimization` | preload: settings.gd |
| `scripts/core` | `systems/world/world_generation` | preload: map_data.gd |
| `scripts/core` | `systems/world/world_manager` | preload: world.gd; signal: pois_ready |
| `systems/character/player` | `assets/characters/equipment` | asset: parachute.glb |
| `systems/character/player` | `assets/equipment` | asset: backpack_large.glb, backpack_small.glb |
| `systems/character/player` | `assets/weapons` | asset: holster.glb |
| `systems/character/player` | `scenes/characters` | scene: fellague_character.tscn |
| `systems/character/player` | `systems/character/skeleton` | class: FellagueCharacter |
| `systems/character/player` | `systems/combat/weapons` | preload: weapons.gd |
| `systems/character/player` | `systems/optimization` | preload: settings.gd |
| `systems/character/skeleton` | `assets/characters/clothing` | asset: boots.glb, pants.glb, shirt.glb |
| `systems/character/skeleton` | `assets/characters/player` | asset: body.glb, head.glb |
| `systems/character/skeleton` | `systems/character/animation` | preload: breathing_modifier.gd |
| `systems/combat/weapons` | `assets/weapons` | asset: pistol.glb, rifle.glb, shotgun.glb, smg.glb, sniper.glb |
| `systems/controls/mobile` | `systems/world/world_generation` | preload: map_data.gd |
| `systems/interaction` | `assets/environment/props` | asset: door.glb |
| `systems/terrain/terrain_generation` | `assets/environment/ice` | asset: glacier.glb, ice_shards.glb, serac_cluster.glb |
| `systems/terrain/terrain_generation` | `assets/environment/rocks` | asset: snow_rock.glb |
| `systems/terrain/terrain_generation` | `systems/world/world_generation` | preload: map_data.gd, world_config.gd |
| `systems/terrain/terrain_manager` | `systems/terrain/terrain_generation` | preload: terrain_features.gd, terrain_height.gd |
| `systems/terrain/terrain_manager` | `systems/world/world_generation` | preload: map_data.gd, world_config.gd |
| `systems/ui` | `assets/environment/shelters` | asset: core.glb, hut.glb |
| `systems/ui` | `assets/environment/terrain` | asset: polar_terrain.glb |
| `systems/ui` | `scenes/characters` | scene: fellague_character.tscn |
| `systems/ui` | `scenes/world` | scene switch: arantika.tscn |
| `systems/ui` | `systems/optimization` | preload: settings.gd |
| `systems/world/world_manager` | `systems/terrain/terrain_generation` | preload: terrain_height.gd |
| `systems/world/world_manager` | `systems/terrain/terrain_manager` | preload: terrain_manager.gd |
| `systems/world/world_manager` | `systems/world/world_generation` | preload: map_data.gd, world_config.gd |
| `systems/world/world_manager` | `systems/world/world_zones` | class: Zone |
| `systems/world/world_zones` | `assets/environment/caves` | asset: cave.glb |
| `systems/world/world_zones` | `assets/environment/facilities` | asset: communications_hub.glb, cryogenic_fuel_depot.glb, field_laboratory.glb, geothermal_plant.glb, ice_processing_plant.glb, polar_barracks.glb, polar_greenhouse.glb, polar_radar_station.glb, research_hangar.glb |
| `systems/world/world_zones` | `assets/environment/ice` | asset: glacier.glb, ice_shards.glb |
| `systems/world/world_zones` | `assets/environment/lakes` | asset: lake.glb |
| `systems/world/world_zones` | `assets/environment/props` | asset: ammo_box.glb, barrel.glb, container_blue.glb, container_red.glb, crate.glb, heatpack.glb, medkit.glb, snow_wall.glb |
| `systems/world/world_zones` | `assets/environment/rocks` | asset: snow_rock.glb |
| `systems/world/world_zones` | `assets/environment/shelters` | asset: core.glb, hut.glb, tower.glb |
| `systems/world/world_zones` | `assets/equipment` | asset: backpack_large.glb, backpack_small.glb |
| `systems/world/world_zones` | `systems/combat/weapons` | preload: weapons.gd |
| `systems/world/world_zones` | `systems/interaction` | preload: door.gd |
| `systems/world/world_zones` | `systems/terrain/terrain_generation` | preload: terrain_height.gd |
| `systems/world/world_zones` | `systems/world/world_generation` | preload: map_data.gd |
| `tests` | `scenes/characters` | scene: fellague_character.tscn |
| `tests` | `systems/controls/mobile` | preload: touch_controls.gd; signal: pressed_button |
| `tests` | `systems/terrain/terrain_generation` | preload: terrain_height.gd |
| `tests` | `systems/terrain/terrain_manager` | preload: terrain_chunk.gd, terrain_manager.gd |
| `tests` | `systems/world/world_generation` | preload: world_config.gd |

## Graph

```mermaid
flowchart LR
  assets_characters_clothing["assets/characters/clothing"]
  assets_characters_equipment["assets/characters/equipment"]
  assets_characters_player["assets/characters/player"]
  assets_environment_caves["assets/environment/caves"]
  assets_environment_facilities["assets/environment/facilities"]
  assets_environment_ice["assets/environment/ice"]
  assets_environment_lakes["assets/environment/lakes"]
  assets_environment_props["assets/environment/props"]
  assets_environment_rocks["assets/environment/rocks"]
  assets_environment_shelters["assets/environment/shelters"]
  assets_environment_terrain["assets/environment/terrain"]
  assets_equipment["assets/equipment"]
  assets_vehicles["assets/vehicles"]
  assets_weapons["assets/weapons"]
  scenes_characters["scenes/characters"]
  scenes_main["scenes/main"]
  scenes_world["scenes/world"]
  scripts_core["scripts/core"]
  systems_character_animation["systems/character/animation"]
  systems_character_player["systems/character/player"]
  systems_character_skeleton["systems/character/skeleton"]
  systems_combat_weapons["systems/combat/weapons"]
  systems_controls_mobile["systems/controls/mobile"]
  systems_interaction["systems/interaction"]
  systems_optimization["systems/optimization"]
  systems_terrain_terrain_generation["systems/terrain/terrain_generation"]
  systems_terrain_terrain_manager["systems/terrain/terrain_manager"]
  systems_ui["systems/ui"]
  systems_world_world_generation["systems/world/world_generation"]
  systems_world_world_manager["systems/world/world_manager"]
  systems_world_world_zones["systems/world/world_zones"]
  tests["tests"]
  scenes_characters -->|script| systems_character_skeleton
  scenes_main -->|script| systems_ui
  scenes_world -->|script| scripts_core
  scripts_core -->|asset| assets_environment_props
  scripts_core -->|asset| assets_equipment
  scripts_core -->|asset| assets_vehicles
  scripts_core -->|scene switch| scenes_main
  scripts_core -->|class/signal| systems_character_player
  scripts_core -->|preload| systems_combat_weapons
  scripts_core -->|preload/signal| systems_controls_mobile
  scripts_core -->|preload| systems_optimization
  scripts_core -->|preload| systems_world_world_generation
  scripts_core -->|preload/signal| systems_world_world_manager
  systems_character_player -->|asset| assets_characters_equipment
  systems_character_player -->|asset| assets_equipment
  systems_character_player -->|asset| assets_weapons
  systems_character_player -->|scene| scenes_characters
  systems_character_player -->|class| systems_character_skeleton
  systems_character_player -->|preload| systems_combat_weapons
  systems_character_player -->|preload| systems_optimization
  systems_character_skeleton -->|asset| assets_characters_clothing
  systems_character_skeleton -->|asset| assets_characters_player
  systems_character_skeleton -->|preload| systems_character_animation
  systems_combat_weapons -->|asset| assets_weapons
  systems_controls_mobile -->|preload| systems_world_world_generation
  systems_interaction -->|asset| assets_environment_props
  systems_terrain_terrain_generation -->|asset| assets_environment_ice
  systems_terrain_terrain_generation -->|asset| assets_environment_rocks
  systems_terrain_terrain_generation -->|preload| systems_world_world_generation
  systems_terrain_terrain_manager -->|preload| systems_terrain_terrain_generation
  systems_terrain_terrain_manager -->|preload| systems_world_world_generation
  systems_ui -->|asset| assets_environment_shelters
  systems_ui -->|asset| assets_environment_terrain
  systems_ui -->|scene| scenes_characters
  systems_ui -->|scene switch| scenes_world
  systems_ui -->|preload| systems_optimization
  systems_world_world_manager -->|preload| systems_terrain_terrain_generation
  systems_world_world_manager -->|preload| systems_terrain_terrain_manager
  systems_world_world_manager -->|preload| systems_world_world_generation
  systems_world_world_manager -->|class| systems_world_world_zones
  systems_world_world_zones -->|asset| assets_environment_caves
  systems_world_world_zones -->|asset| assets_environment_facilities
  systems_world_world_zones -->|asset| assets_environment_ice
  systems_world_world_zones -->|asset| assets_environment_lakes
  systems_world_world_zones -->|asset| assets_environment_props
  systems_world_world_zones -->|asset| assets_environment_rocks
  systems_world_world_zones -->|asset| assets_environment_shelters
  systems_world_world_zones -->|asset| assets_equipment
  systems_world_world_zones -->|preload| systems_combat_weapons
  systems_world_world_zones -->|preload| systems_interaction
  systems_world_world_zones -->|preload| systems_terrain_terrain_generation
  systems_world_world_zones -->|preload| systems_world_world_generation
  tests -->|scene| scenes_characters
  tests -->|preload/signal| systems_controls_mobile
  tests -->|preload| systems_terrain_terrain_generation
  tests -->|preload| systems_terrain_terrain_manager
  tests -->|preload| systems_world_world_generation
```

## Coupling review

Dependency cycles between code modules: none.

Most depended-on modules: `systems/world/world_generation` (7), `systems/terrain/terrain_generation` (4), `systems/optimization` (3), `systems/combat/weapons` (3), `systems/controls/mobile` (2).

Known tight spots (documented, not hidden):
- `scripts/core/game.gd` is the orchestrator: match flow, safe zone, bots, weather, camera and HUD data all live in it. It depends on every system on purpose; no system depends on it.
- `systems/character/player/actor.gd` bundles movement, stance, combat, inventory and weapon placement in one class. Splitting it is future work (see PROJECT_ARCHITECTURE.md).
- `systems/controls/mobile/touch_controls.gd` draws both the controls and the HUD.
- `systems/optimization/settings.gd` holds player options and also builds the sky/environment.
