# SCENE HIERARCHY

## Scene files (parsed from `.tscn`)

### `scenes/characters/player/fellague_character.tscn`
```
FELLAGUE (CharacterBody3D)  <- systems/character/skeleton/fellague_character.gd
  CollisionShape3D (CollisionShape3D)
  VisualRig (Node3D)
```

### `scenes/main/lobby.tscn`
```
LOBBY (Node3D)  <- systems/ui/lobby.gd
```

### `scenes/world/arantika.tscn`
```
ARANTIKA (Node3D)  <- scripts/core/game.gd
```

## Runtime hierarchy (built by `scripts/core/game.gd`; there is only one of each)
```
Arantika (Node3D)                      scenes/world/arantika.tscn + scripts/core/game.gd
├── World                              systems/world/world_manager/world.gd
│   ├── Terrain (TerrainManager)       systems/terrain/terrain_manager/terrain_manager.gd
│   │   └── Chunk_x_z (up to ~130)     terrain_chunk.gd: MeshInstance3D + StaticBody3D + Features
│   ├── Zone_n (persistent x25)         systems/world/world_zones/zone.gd: POI facilities, props, doors, loot
│   └── edge walls (4 StaticBody3D)
├── Player (Actor)                     systems/character/player/actor.gd, one instance
│   └── body: CharacterBody3D          scenes/characters/player/fellague_character.tscn
│       └── Skeleton3D + 15 body modules + head + garments (57 animations in AnimationPlayer)
├── Bots (Actor) x59                   same Actor class, same character scene
├── Camera rig (SpringArm3D + Camera3D)
├── Sun, WorldEnvironment, snow CPUParticles3D, safe-zone ring
├── World-loading overlay and POI/ground readiness gate
└── HUD (CanvasLayer)  TouchControls   systems/controls/mobile/touch_controls.gd
```

Lobby: `scenes/main/lobby.tscn` + `systems/ui/lobby.gd` (main scene). It starts a match with `change_scene_to_file(scenes/world/arantika.tscn)`.
