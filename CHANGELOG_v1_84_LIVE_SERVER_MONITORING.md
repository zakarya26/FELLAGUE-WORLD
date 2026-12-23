# FELLAGUE WORLD v1.84 — LIVE SERVER MONITORING & ADMIN CONTROL

## Added
- Live fleet snapshot includes regional match counts, reserved human-player seats, host load/memory pressure, and operational counters.
- Admin dashboard refreshes every three seconds and shows MENA/Europe separately.
- Admin can pause/resume new matchmaking admissions without disconnecting current matches.
- Admin can drain a match: new players are no longer assigned to it, while existing reservations can heartbeat/reconnect until the match is stopped.
- Dashboard offers per-match Drain and Stop controls.
- Admin controls remain protected by `X-Fellague-Admin-Key`; player matchmaking remains protected by regional bearer JWTs.

## Operational notes
- Keep the fleet service on a private interface behind a trusted HTTPS reverse proxy/VPN.
- Set `FELLAGUE_FLEET_ADMIN_KEY` to a random secret of at least 32 bytes.
- This dashboard reports supervisor/process-level telemetry. It does not yet report in-match ping, packet loss, tick rate, GPU usage, or per-player live network quality.
- Metrics and reservations are in-memory; a fleet supervisor restart resets its counters and active allocation registry. Durable fleet state and external alerting remain future work.
