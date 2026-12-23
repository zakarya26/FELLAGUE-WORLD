# FELLAGUE WORLD v1.32 — Visual quality pass (no more boxes and squares)

- `assets/weapons/pistol.glb`: replaced the 152-triangle box pistol with the real Sig P228 (9,812 triangles,
  3 PBR steel materials), same axes (barrel +Z, up +Y), 195 mm long, grip centred on the existing grip point.
  Converter: `tools/fbx_to_glb.py`, `tools/convert_sig_p228.py`; offline preview: `tools/preview_glb.py`.
- Snowflakes are round soft dots instead of hard squares; footprints are soft ovals.
- Muzzle flash now has a glowing additive sprite beside the light; tracers are additive and slightly thicker.
- Safe-zone wall: animated energy shader (rising bands, rim glow, vertical fade) instead of a flat tube.
- Environment: richer sky gradient and sun disc, soft bloom on medium/high quality.
- High quality: 4-split sun shadows to 220 m with blur and normal bias.
- Approval manifest `documentation/reorg/approved_evolution_v1_32.json`.

## Loadout, backpacks and bots
- Everyone (player and bots) now lands empty-handed; weapons are looted from the ground.
- Two weapon slots accept any weapon type (two rifles, rifle + sniper, two pistols...). A full inventory swaps the weapon in hand and drops the old one.
- New backpacks (small, large; procedural rounded models in `assets/equipment/`): raise medkit capacity (2/4/6) and ammo reserve (x1/1.5/2). Worn on the back and shown in third person.
- Carried guns hang on the back with the muzzle pointing DOWN (one toward each leg); a pistol rides in the hip holster; the holster only shows when a pistol is carried.
- Loot: weighted table (about half weapons), backpacks added, six supply drops around the apron of every facility.
- Bots loot (weapon first, then second weapon, backpack, ammo, heat, medkit), heal, and fight the nearest visible fighter, player or another bot. Dead fighters drop their weapons and pack.
- Tools: `tools/build_backpack_assets.py`.
