# v1.2 changes
- body.glb: open joint rings sealed (see-through gaps at shoulders, elbows, wrists, hips, knees, neck, waist).
- fellague_character.gd: skin renders two-sided as a safety net.
- Heal button (cross icon, left side, key H): spends one carried medkit (+45 health, 1.5 s cooldown).
  Shown only while you carry a kit; pulses red and a hint appears when health is under 35.
- Medkits are now carried (max 4) instead of being used on pickup; you can pick one up at full health.
- Buttons: touch hit-test picks the nearest button with 14 px forgiveness instead of the first match.
Not run inside Godot in this session; test on device.

## Weapons (added)
- Held guns now follow the right-hand bone (grip orientation measured from the Aim / Pistol_Aim clips), so
  rifle and pistol poses match walk, run, reload and draw animations instead of staying world-aligned.
  Per-weapon grip point added to weapons.gd ("grip").
- The carried primary is slung diagonally across the back (muzzle up toward the left shoulder, sights out),
  centred and tilted by its length ("back_mid", "back_len"). Pistol stays in the right-hip holster.
- Swap button: works bare-handed too (draws the first carried weapon), cancels a reload, and shows the name
  of the weapon it will draw. Key X.
Not run inside Godot; if a gun looks rotated or offset in hand, tune GRIP_RIFLE / GRIP_PISTOL in actor.gd
and "grip" in weapons.gd.

## v1.4 World and terrain
- 2000 x 2000 m world, 25 zones (5 new: Titan Range, Windswept Plains, Arctic Highlands, Serac Field, Echo Gorge).
- New modular terrain system in scripts/world/ (see WORLD_SIZE doc WORLD_SYSTEM.md): chunk streaming with LOD,
  real trimesh collision, mountains, valleys, plains, glare ice, snow ripples, boulders, ice shards, glacier slabs.
- All trees removed (asset, prop, scatter calls) with a runtime guard and a static-check guard.
- Match scaled to the new size: safe-zone phases, plane path and speed, bot drop times, minimap.
- Static check: tools/static_check.py
