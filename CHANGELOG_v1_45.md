# FELLAGUE WORLD v1.45 — Faster Start & Exploration

- The match now starts as soon as the world manager and initial flight are ready; terrain collision and POI construction continue in the background during the plane route.
- Removed the startup dependency on the central high-detail collision chunk, which previously delayed the start of gameplay.
- Optimized the distant full-world base mesh: normals are derived from sampled vertex heights and distant vertex colors use a lightweight altitude tint instead of repeated procedural color-noise evaluations.
- Increased sprint speed from 5.8 to 6.5 m/s.
- Extended the first safe-zone waiting period from 4 to 10 minutes and lengthened later phases to allow more exploration.
- Kept the existing 25-region layout, streamed collision system, and combat systems.

Runtime testing in Godot and on an Android device is still required.
