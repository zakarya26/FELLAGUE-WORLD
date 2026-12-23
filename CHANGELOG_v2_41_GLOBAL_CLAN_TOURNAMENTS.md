# FELLAGUE WORLD v2.41 — Global Clan Tournaments

## Added
- Server-side tournament lifecycle: registration, active bracket, completion and champion record.
- Clan-leader-only registration and creator-only tournament start.
- Global single-elimination brackets for 2–128 clans, seeded by existing clan-war points/wins when that standings table is installed; deterministic clan-ID ordering is used otherwise.
- Automatic first-round byes and propagation of winners into later rounds.
- Signed match-server results (HMAC-SHA256), no draws in elimination matches, and replay protection for external match IDs.
- Bracket read API data with round, slot, participants, score, winner and status.
- SQLite schema migration for the external match ID replay guard.

## Validation
- New tournament tests cover authorization, duplicate registration, minimum entrants, seeding/bracket flow, byes, signature validation, draw rejection, champion completion and replay rejection.
- Tournament, clan-war and clan-core focused test suites pass.

## Not yet delivered
- Public HTTP route wiring and Godot tournament UI.
- Tournament calendar, automatic match scheduling, live spectator/broadcast service, cloud-region deployment and real multiplayer runtime validation.
- Double-elimination and group-stage formats; v2.41 uses single elimination.
