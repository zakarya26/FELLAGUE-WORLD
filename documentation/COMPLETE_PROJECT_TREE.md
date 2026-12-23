# COMPLETE PROJECT TREE

Every actual directory and file (generated from disk by `tools/gen_docs.py`, not a proposal).

```
FELLAGUE_WORLD/
├── assets/
│   ├── characters/
│   │   ├── clothing/
│   │   │   ├── boots.glb  (93 KB)
│   │   │   ├── pants.glb  (276 KB)
│   │   │   └── shirt.glb  (310 KB)
│   │   ├── equipment/
│   │   │   └── parachute.glb  (30 KB)
│   │   └── player/
│   │       ├── body.glb  (7047 KB)
│   │       └── head.glb  (1267 KB)
│   ├── environment/
│   │   ├── caves/
│   │   │   └── cave.glb  (776 KB)
│   │   ├── facilities/
│   │   │   ├── communications_hub.glb  (56 KB)
│   │   │   ├── cryogenic_fuel_depot.glb  (46 KB)
│   │   │   ├── field_laboratory.glb  (15 KB)
│   │   │   ├── geothermal_plant.glb  (39 KB)
│   │   │   ├── ice_processing_plant.glb  (23 KB)
│   │   │   ├── polar_barracks.glb  (38 KB)
│   │   │   ├── polar_greenhouse.glb  (124 KB)
│   │   │   ├── polar_radar_station.glb  (62 KB)
│   │   │   └── research_hangar.glb  (109 KB)
│   │   ├── ice/
│   │   │   ├── glacier.glb  (312 KB)
│   │   │   ├── ice_shards.glb  (19 KB)
│   │   │   └── serac_cluster.glb  (12 KB)
│   │   ├── lakes/
│   │   │   └── lake.glb  (20 KB)
│   │   ├── props/
│   │   │   ├── ammo_box.glb  (18 KB)
│   │   │   ├── barrel.glb  (20 KB)
│   │   │   ├── container_blue.glb  (57 KB)
│   │   │   ├── container_red.glb  (57 KB)
│   │   │   ├── crate.glb  (64 KB)
│   │   │   ├── door.glb  (33 KB)
│   │   │   ├── heatpack.glb  (19 KB)
│   │   │   ├── medkit.glb  (27 KB)
│   │   │   └── snow_wall.glb  (128 KB)
│   │   ├── rocks/
│   │   │   └── snow_rock.glb  (138 KB)
│   │   ├── shelters/
│   │   │   ├── core.glb  (40 KB)
│   │   │   ├── hut.glb  (132 KB)
│   │   │   └── tower.glb  (55 KB)
│   │   └── terrain/
│   │       └── polar_terrain.glb  (538 KB)
│   ├── equipment/
│   │   ├── backpack_large.glb  (55 KB)
│   │   └── backpack_small.glb  (45 KB)
│   ├── vehicles/
│   │   └── plane.glb  (49 KB)
│   └── weapons/
│       ├── holster.glb  (15 KB)
│       ├── pistol.glb  (418 KB)
│       ├── rifle.glb  (55 KB)
│       ├── shotgun.glb  (41 KB)
│       ├── smg.glb  (33 KB)
│       └── sniper.glb  (62 KB)
├── documentation/
│   ├── reorg/
│   │   ├── approved_evolution_v1_20.json  (2 KB)
│   │   ├── approved_evolution_v1_21.json  (2 KB)
│   │   ├── approved_evolution_v1_22.json  (2 KB)
│   │   ├── approved_evolution_v1_23.json  (2 KB)
│   │   ├── approved_evolution_v1_29.json  (2 KB)
│   │   ├── approved_evolution_v1_32.json  (2 KB)
│   │   ├── inventory_before.json  (6 KB)
│   │   └── move_map.json  (8 KB)
│   ├── ASSET_REGISTRY.md  (5 KB)
│   ├── CHANGES_v1_2.md  (2 KB)
│   ├── CHARACTER_INSPECTION_REPORT.md  (883 B)
│   ├── COMPLETE_PROJECT_TREE.md  (8 KB)
│   ├── PROJECT_ARCHITECTURE.md  (6 KB)
│   ├── SCENE_HIERARCHY.md  (2 KB)
│   ├── SCRIPT_REGISTRY.md  (4 KB)
│   ├── SYSTEM_DEPENDENCIES.md  (11 KB)
│   ├── TESTING_STATUS.md  (2 KB)
│   └── WORLD_SYSTEM.md  (5 KB)
├── scenes/
│   ├── characters/
│   │   └── player/
│   │       └── fellague_character.tscn  (494 B)
│   ├── main/
│   │   └── lobby.tscn  (164 B)
│   └── world/
│       └── arantika.tscn  (168 B)
├── scripts/
│   └── core/
│       └── game.gd  (33 KB)
├── store/
│   ├── .gdignore  (0 B)
│   ├── play_icon_512.png  (7 KB)
│   ├── privacy_policy.md  (1 KB)
│   ├── PUBLISH_AR.md  (2 KB)
│   └── RIGHTS_AND_PLAY_VERIFICATION_AR.md  (5 KB)
├── systems/
│   ├── character/
│   │   ├── animation/
│   │   │   └── breathing_modifier.gd  (851 B)
│   │   ├── player/
│   │   │   └── actor.gd  (28 KB)
│   │   └── skeleton/
│   │       └── fellague_character.gd  (7 KB)
│   ├── combat/
│   │   └── weapons/
│   │       └── weapons.gd  (4 KB)
│   ├── controls/
│   │   └── mobile/
│   │       └── touch_controls.gd  (15 KB)
│   ├── interaction/
│   │   └── door.gd  (2 KB)
│   ├── optimization/
│   │   └── settings.gd  (4 KB)
│   ├── terrain/
│   │   ├── terrain_generation/
│   │   │   ├── terrain_features.gd  (3 KB)
│   │   │   └── terrain_height.gd  (12 KB)
│   │   └── terrain_manager/
│   │       ├── antarctic_surface.gdshader  (2 KB)
│   │       ├── terrain_chunk.gd  (6 KB)
│   │       └── terrain_manager.gd  (6 KB)
│   ├── ui/
│   │   └── lobby.gd  (4 KB)
│   └── world/
│       ├── world_generation/
│       │   ├── map_data.gd  (6 KB)
│       │   └── world_config.gd  (2 KB)
│       ├── world_manager/
│       │   └── world.gd  (6 KB)
│       └── world_zones/
│           └── zone.gd  (26 KB)
├── tests/
│   ├── animation/
│   │   └── animation_test.gd  (2 KB)
│   ├── controls/
│   │   └── controls_test.gd  (3 KB)
│   ├── integration/
│   │   └── smoke_test.gd  (2 KB)
│   ├── terrain/
│   │   └── terrain_test.gd  (5 KB)
│   └── run_godot_validation.sh  (2 KB)
├── tools/
│   ├── build_backpack_assets.py  (4 KB)
│   ├── build_facility_assets.py  (22 KB)
│   ├── cap_open_rings.py  (5 KB)
│   ├── character_inspector.py  (3 KB)
│   ├── convert_sig_p228.py  (5 KB)
│   ├── fbx_to_glb.py  (8 KB)
│   ├── gen_docs.py  (12 KB)
│   ├── preview_glb.py  (2 KB)
│   ├── render_world_preview.py  (6 KB)
│   ├── static_check.py  (30 KB)
│   └── verify_reorg.py  (9 KB)
├── CHANGELOG.md  (1 KB)
├── CHANGELOG_v1_13.md  (479 B)
├── CHANGELOG_v1_19.md  (617 B)
├── CHANGELOG_v1_20.md  (1 KB)
├── CHANGELOG_v1_21.md  (2 KB)
├── CHANGELOG_v1_22.md  (700 B)
├── CHANGELOG_v1_23.md  (1 KB)
├── CHANGELOG_v1_24.md  (2 KB)
├── CHANGELOG_v1_25.md  (1 KB)
├── CHANGELOG_v1_26.md  (1 KB)
├── CHANGELOG_v1_27.md  (1 KB)
├── CHANGELOG_v1_28.md  (1007 B)
├── CHANGELOG_v1_29.md  (1008 B)
├── CHANGELOG_v1_30.md  (1 KB)
├── CHANGELOG_v1_32.md  (2 KB)
├── CHANGELOG_v1_4.md  (1 KB)
├── CHANGELOG_v1_5.md  (1 KB)
├── CHANGELOG_v1_6.md  (1 KB)
├── CREDITS.md  (361 B)
├── export_presets.cfg  (541 B)
├── godot-validation.2HxDC9.log  (0 B)
├── godot-validation.f16VWX.log  (0 B)
├── godot-validation.iLbYEL.log  (0 B)
├── godot-validation.P063DV.log  (0 B)
├── icon.png  (6 KB)
├── project.godot  (809 B)
├── README.md  (1 KB)
├── TEST_REPORT_v1_10.md  (2 KB)
├── TEST_REPORT_v1_11.md  (2 KB)
├── TEST_REPORT_v1_12.md  (2 KB)
├── TEST_REPORT_v1_13.md  (2 KB)
├── TEST_REPORT_v1_19.md  (2 KB)
├── TEST_REPORT_v1_20.md  (4 KB)
├── TEST_REPORT_v1_21.md  (2 KB)
├── TEST_REPORT_v1_22.md  (915 B)
├── TEST_REPORT_v1_23.md  (680 B)
├── TEST_REPORT_v1_24.md  (804 B)
├── TEST_REPORT_v1_25.md  (1 KB)
├── TEST_REPORT_v1_26.md  (2 KB)
├── TEST_REPORT_v1_27.md  (1 KB)
├── TEST_REPORT_v1_28.md  (595 B)
├── TEST_REPORT_v1_29.md  (839 B)
├── TEST_REPORT_v1_30.md  (1 KB)
├── TEST_REPORT_v1_31.md  (2 KB)
├── TEST_REPORT_v1_32.md  (848 B)
├── TEST_REPORT_v1_4.md  (5 KB)
├── TEST_REPORT_v1_5.md  (1 KB)
├── TEST_REPORT_v1_6.md  (569 B)
├── TEST_REPORT_v1_9.md  (2 KB)
└── WORLD_OVERVIEW_PREVIEW.png  (1979 KB)
```

153 files in 41 directories. No directory is empty.
