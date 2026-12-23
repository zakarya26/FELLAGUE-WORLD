# FELLAGUE WORLD v1.73 — Spectator Camera & Online Match Entry

## Implemented
- Added an in-match spectator panel for eliminated online players.
- Added previous/next controls to request a different spectator target.
- Target requests continue to pass through the existing server-side alive-player validation.
- The camera now follows the approved remote human actor and uses that actor's replicated yaw/pitch.
- Remote actor yaw/pitch are retained when state snapshots arrive.
- Added a compact elimination event feed driven by server-broadcast elimination events.
- Online clients now wait in the lobby while queued; successful match allocation automatically enters the world scene instead of requiring the local-training button.

## Not implemented / release blockers
- The dedicated server still does not simulate the 3D world or authoritative bot AI.
- The 59 bot slots are not yet server-owned replicated bot entities; bot combat/elimination is not authoritative online.
- Match winner, final placement, and full leaderboard are therefore not certified for online play.
- The spectator camera currently targets living human peers only; it cannot spectate bots.
- No Godot 4.8 runtime test or multi-device network test was possible in this environment.
