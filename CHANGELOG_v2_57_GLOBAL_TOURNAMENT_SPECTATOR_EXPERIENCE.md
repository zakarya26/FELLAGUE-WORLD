# v2.57 — Global Tournament Spectator Experience

- Added a privacy-filtered public tournament spectator feed.
- Exposes bracket rounds, public clan labels, completed scores, upcoming pairings, leaderboard, champion and final-match spotlight.
- Explicitly distinguishes bracket status from a live gameplay stream; no fake schedules or stream URLs are emitted.
- Excludes player/account identifiers, coordinates, hidden positions and match-server authentication material.
- Added focused contract tests for public visibility, privacy, completed finals and invalid tournament IDs.
