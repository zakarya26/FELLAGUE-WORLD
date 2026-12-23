# v2.46 — Spectator Mobile Bandwidth & Runtime Efficiency

## Changes
- Added balanced and data-saver spectator profiles.
- Feed page size is profile-controlled (30 balanced / 10 data saver); the gateway must clamp all client limits.
- Added bounded adaptive polling (1.5–8 seconds balanced; minimum 5 seconds in data-saver mode).
- Live batches are rendered without accumulating them in the replay playback buffer; replay buffering remains available for completed matches.
- Changed the spectator SubViewport update policy to `UPDATE_WHEN_VISIBLE`.
- Added a 24 Hz camera/interpolation processing cap in data-saver mode.
- Preserved the server-enforced spectator delay, public-only actor snapshots, and actor-count bounds.

## Validation scope
Automated Python contract tests and static checks validate the client-side source contracts only. They do not prove Godot parsing, Android frame pacing, actual radio/network data usage, battery consumption, or production gateway behavior. Those require Godot 4.8 and device/server integration tests.
