# FELLAGUE WORLD v1.83 — Match Recovery & Player Reconnection

Built directly on v1.82 Smart Matchmaking & Load Balancing.

## Added

- Time-limited human seat reservations (`reservation_ttl_seconds`, default 120 seconds).
- Reservation expiry cleanup releases abandoned seats and removes stale account-to-match assignments.
- Authenticated player heartbeat endpoint renews the reservation lease.
- Authenticated reconnect endpoint returns the original match endpoint while the lease remains valid; it never silently moves the player to another region or match.
- Authenticated release endpoint frees a seat when a player intentionally leaves matchmaking/match allocation.
- Reservations are retained during the fleet supervisor's bounded dedicated-process restart attempts, allowing a reconnect to the same match ID/UDP port after the process returns.
- Reservations are released when the match exceeds its configured restart limit.
- All four matchmaking endpoints validate the same regional account JWT; MENA and Europe remain isolated.

## API

All endpoints require `Authorization: Bearer <regional-account-JWT>`:

- `POST /v1/matchmaking/queue` — allocate/reserve a seat.
- `POST /v1/matchmaking/heartbeat` — renew the seat lease.
- `POST /v1/matchmaking/reconnect` — retrieve the original match allocation during the valid lease.
- `POST /v1/matchmaking/release` — release the seat.

## Operational limits

- Reservation state remains in memory; restarting the fleet supervisor loses reservations and player assignments.
- The game client currently uses the queue endpoint. Heartbeat/reconnect/release endpoints are available for the next client lifecycle integration; they are not yet wired into every gameplay disconnect/leave event.
- A dedicated process restart restarts the match process, not its in-memory world/gameplay state. This is transport/session recovery to the same endpoint, not restoration of a previous combat state.
- Actual reconnection success still depends on the Godot dedicated server accepting the returning account/session and the client re-establishing ENet; this has not been tested with live Godot clients.
- No MENA/Europe production endpoints are provisioned in this package.
