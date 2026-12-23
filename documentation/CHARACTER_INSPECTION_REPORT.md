# FELLAGUE character inspection

Run: `python3 tools/character_inspector.py FELLAGUE_WORLD/assets/mobile/*.glb`
Fix: `python3 tools/cap_open_rings.py body.glb body_fixed.glb --skip PELVIS`

| Asset | Before | After |
|---|---|---|
| body.glb | 13 of 15 modules had open joint rings (shoulders, elbows, wrists, hips, knees, neck, waist) | 12 modules sealed; 2 small leftovers: PELVIS (flat back panel, skipped on purpose) and one 16-vertex ring on HAND_R |
| head.glb | skull and face open at neck base; nose, ears, lips are overlay pieces | not edited; body and head skin now render two-sided at runtime |
| shirt / pants / boots | open hems, collars, cuffs | OK, double-sided by design |

Head sits at world y 1.44–1.68 and the neck top is at 1.49, so there is no gap between head and neck.
Skeleton, skin joints and all 57 body animations are unchanged. Not tested inside Godot.
