# Live Server Monitoring & Admin Control (v1.84)

## Admin dashboard
- `GET /admin` — authenticated HTML dashboard.
- `GET /v1/fleet` — authenticated JSON snapshot.
- Header: `X-Fellague-Admin-Key: <FELLAGUE_FLEET_ADMIN_KEY>`.

## Controls
- `POST /v1/admin/admission` with `{"enabled": false}` pauses new matchmaking and match allocations. Set `true` to resume.
- `POST /v1/matches/{match_id}/drain` stops new player assignments to that match while preserving current player reservations for heartbeat/reconnect.
- `POST /v1/matches/{match_id}/stop` terminates the dedicated process and releases its reservations.

## Player endpoints unchanged
- `POST /v1/matchmaking/queue`
- `POST /v1/matchmaking/heartbeat`
- `POST /v1/matchmaking/reconnect`
- `POST /v1/matchmaking/release`

These require `Authorization: Bearer <regional account JWT>`.

## Dashboard telemetry
The snapshot includes regional active match counts, reserved human seats, process state/PID/UDP port/restart count, host load average, available memory, admission pressure, and supervisor counters. It is not a substitute for in-game telemetry such as latency, packet loss, tick rate, or player-level connection health.

## Deployment security
Bind the fleet service to a private interface and expose it only through a trusted HTTPS reverse proxy or VPN. Never put the admin key in the Godot client or a public game build.
