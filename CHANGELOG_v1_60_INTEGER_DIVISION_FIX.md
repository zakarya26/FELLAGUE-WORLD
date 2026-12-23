# FELLAGUE WORLD v1.60 — Integer Division Fix

- Fixed `scripts/core/game.gd` bot squad assignment.
- Replaced integer division wrapped in `int()` with explicit floating-point division and `floori()`.
- Preserves the intended four-bots-per-squad grouping: indices 0–3 => team 1, 4–7 => team 2, etc.
- No gameplay systems, assets, scenes, project settings, or prior modules were otherwise changed.
