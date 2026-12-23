# Professional Caster Control Room — v2.49

`caster_control_room.py` stores per-match caster assignments, commentary/highlight enable flags, and a bounded audit view. It is a control-plane component only: it does not publish broadcast events, change match results, or bypass the HMAC checks in `esports_broadcast.py`.

## Trusted gateway routes

The deployment gateway may expose:

- `GET /v1/internal/broadcast/matches/{match_id}/control-room` → `get_state(match_id)`.
- `POST /v1/internal/broadcast/matches/{match_id}/control-room/actions` → `apply_control(match_id, principal_id, verified_role, action, value)`.

These are integration contracts, not a production HTTP router supplied by this repository. The gateway MUST authenticate the operator, derive `principal_id` and `verified_role` from its trusted identity/session layer, enforce TLS, rate limits, CSRF protection where applicable, and log access. Never accept a role or principal as trusted merely because a Godot/browser client submitted it.

## Permissions and actions

Only verified `producer` and `admin` roles may perform control changes. `caster` is a recognized read/operator role but cannot change production controls through this service. Actions:

- `assign_primary` / `assign_secondary`: a valid public caster principal ID, or `null` to clear.
- `set_commentary_enabled` / `set_highlights_enabled`: strict JSON boolean.

State defaults to commentary and highlights enabled, with no assigned casters. Each accepted change appends an audit record. The latest 50 audit entries are returned newest-first.

## Important boundary

The flags and assignments are control-room metadata; the gateway/match broadcast producer must enforce them before signing/publishing events. The HMAC secret remains exclusively server-side. Godot clients must never receive write credentials or be allowed to submit match outcomes, scoreboard authority, or hidden game state.
