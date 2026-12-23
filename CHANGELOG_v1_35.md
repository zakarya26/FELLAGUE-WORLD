# FELLAGUE WORLD v1.35 — Polar colour and readability pass

- Rebalanced the procedural sky gradient toward a natural cold-clear Antarctic daylight: deeper blue overhead, softer icy horizon, and a darker lower sky/ground transition.
- Refined terrain albedo separation: cleaner snow, more distinct high-altitude snow, deeper blue ice and crevasse tones, and darker slate exposed rock.
- Reduced the strength of procedural shader grain and ice sheen so distant terrain reads as landforms rather than noisy/glossy surfaces.
- Kept the existing lighting exposure, ambient grade, fog distance, gameplay systems, terrain geometry, collision, and mobile LOD budgets unchanged.
- Validation: `python tools/static_check.py` — 226 passed, 0 failed.
- Godot runtime rendering and Android device appearance were not tested in this environment.
