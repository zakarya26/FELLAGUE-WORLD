# FELLAGUE WORLD v2.53 — Cinematic Team Framing

## Changes
- Added adaptive camera distance for cinematic two-actor shots using only already-approved public actor transforms.
- Framing widens proportionally to actor separation and is clamped to a safe 11–34 metre camera range.
- Single-actor shots retain a predictable minimum distance.
- Camera movement remains smoothed; the existing bounded director cut interval and priority hysteresis are unchanged.
- No gameplay authority, hidden-enemy data, inventory, or private player identifiers are exposed.

## Validation
- Added focused cinematic framing contract tests.
- Godot 4.8 runtime and Android device validation must be run in their target environments.
