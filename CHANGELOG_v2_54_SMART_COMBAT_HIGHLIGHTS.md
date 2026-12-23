# FELLAGUE WORLD v2.54 — Smart Combat Highlights

- Added a trusted match-server combat highlight detector for elimination events.
- Detects ordinary eliminations, double/triple eliminations within 20 seconds, and squad eliminations.
- Added strict event allowlisting, HMAC verification, ordered sequence checks, public-ID validation, and per-actor cooldowns.
- Output uses the existing public broadcast highlight schema and remains subject to the caster control-room publication gate.
- No gameplay authority or spectator visibility rules were changed.

## Validation
- Added focused unit tests for detection, signature rejection, replay rejection, malformed fields, and time-window expiry.
- Godot 4.8 runtime and Android device validation remain target-environment checks.
