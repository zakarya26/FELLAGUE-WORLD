# SCRIPT REGISTRY

Generated from the scripts. `class_name` scripts are global; the others are loaded with `preload`.

| Script | Module | class_name | extends | Lines | Functions | Signals | Preloads |
|---|---|---|---|---|---|---|---|
| `scripts/core/game.gd` | scripts/core | - | Node3D | 874 | 38 | - | ammo_box.glb, backpack_large.glb, backpack_small.glb, heatpack.glb, map_data.gd, medkit.glb, plane.glb, settings.gd, touch_controls.gd, weapons.gd, world.gd |
| `systems/character/animation/breathing_modifier.gd` | systems/character/animation | - | SkeletonModifier3D | 23 | 1 | - | - |
| `systems/character/player/actor.gd` | systems/character/player | Actor | Node3D | 768 | 46 | died, scored, hurt, landed, dropped | backpack_large.glb, backpack_small.glb, fellague_character.tscn, holster.glb, parachute.glb, settings.gd, weapons.gd |
| `systems/character/skeleton/fellague_character.gd` | systems/character/skeleton | FellagueCharacter | CharacterBody3D | 191 | 14 | character_assembled, assembly_failed | body.glb, boots.glb, breathing_modifier.gd, head.glb, pants.glb, shirt.glb |
| `systems/combat/weapons/weapons.gd` | systems/combat/weapons | - | RefCounted | 58 | 3 | - | pistol.glb, rifle.glb, shotgun.glb, smg.glb, sniper.glb |
| `systems/controls/mobile/touch_controls.gd` | systems/controls/mobile | - | Control | 322 | 14 | pressed_button | map_data.gd |
| `systems/interaction/door.gd` | systems/interaction | - | Node3D | 58 | 4 | - | door.glb |
| `systems/optimization/settings.gd` | systems/optimization | - | RefCounted | 115 | 7 | - | - |
| `systems/terrain/terrain_generation/terrain_features.gd` | systems/terrain/terrain_generation | - | RefCounted | 96 | 2 | - | glacier.glb, ice_shards.glb, map_data.gd, serac_cluster.glb, snow_rock.glb, terrain_height.gd, world_config.gd |
| `systems/terrain/terrain_generation/terrain_height.gd` | systems/terrain/terrain_generation | - | RefCounted | 255 | 13 | - | map_data.gd |
| `systems/terrain/terrain_manager/terrain_chunk.gd` | systems/terrain/terrain_manager | - | Node3D | 213 | 12 | - | terrain_features.gd, terrain_height.gd, world_config.gd |
| `systems/terrain/terrain_manager/terrain_manager.gd` | systems/terrain/terrain_manager | - | Node3D | 148 | 8 | - | map_data.gd, terrain_chunk.gd, terrain_height.gd, world_config.gd |
| `systems/ui/lobby.gd` | systems/ui | - | Node3D | 105 | 6 | - | core.glb, fellague_character.tscn, hut.glb, polar_terrain.glb, settings.gd |
| `systems/world/world_generation/map_data.gd` | systems/world/world_generation | - | RefCounted | 79 | 6 | - | - |
| `systems/world/world_generation/world_config.gd` | systems/world/world_generation | - | RefCounted | 39 | 2 | - | - |
| `systems/world/world_manager/world.gd` | systems/world/world_manager | - | Node3D | 172 | 17 | pois_ready | map_data.gd, terrain_height.gd, terrain_manager.gd, world_config.gd |
| `systems/world/world_zones/zone.gd` | systems/world/world_zones | Zone | Node3D | 587 | 23 | - | ammo_box.glb, backpack_large.glb, backpack_small.glb, barrel.glb, cave.glb, communications_hub.glb, container_blue.glb, container_red.glb, core.glb, crate.glb, cryogenic_fuel_depot.glb, door.gd, field_laboratory.glb, geothermal_plant.glb, glacier.glb, heatpack.glb, hut.glb, ice_processing_plant.glb, ice_shards.glb, lake.glb, map_data.gd, medkit.glb, polar_barracks.glb, polar_greenhouse.glb, polar_radar_station.glb, research_hangar.glb, snow_rock.glb, snow_wall.glb, terrain_height.gd, tower.glb, weapons.gd |
| `tests/animation/animation_test.gd` | tests | - | SceneTree | 43 | 2 | - | - |
| `tests/controls/controls_test.gd` | tests | - | SceneTree | 76 | 5 | - | touch_controls.gd |
| `tests/integration/smoke_test.gd` | tests | - | SceneTree | 70 | 4 | - | - |
| `tests/terrain/terrain_test.gd` | tests | - | SceneTree | 108 | 2 | - | terrain_chunk.gd, terrain_height.gd, terrain_manager.gd, world_config.gd |
