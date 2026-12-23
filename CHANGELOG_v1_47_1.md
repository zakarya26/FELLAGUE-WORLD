# FELLAGUE WORLD v1.47.1 — Baseline Consistency Repair

- Corrected the first safe-zone wait to 150 seconds, matching the v1.47 design note and the intended longer opening for looting and region rotation.
- Kept the existing 15 small bot squads (four fighters per squad, with the final squad smaller) rather than changing the match into four oversized teams.
- Kept the existing 260 m bot enemy scan range and 8.0 m/s player sprint speed; updated stale static-check expectations to validate the actual design.
- Corrected the deployment comments so they describe the implemented 15-squad layout.
- Re-ran `python3 tools/static_check.py`: 244 passed, 0 failed.

Godot 4.8 is not installed in this environment. Plane clearance over terrain, bot-vs-bot encounters, region traversal feel, and Android performance still require an actual Godot runtime/device playtest; they are not claimed as verified by static checks.
