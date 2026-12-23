# v1.90 — REAL-TIME FLEET TELEMETRY & REGIONAL LOAD BALANCING

## Added
- Authenticated player RTT telemetry endpoint: `POST /v1/matchmaking/telemetry` with `Authorization: Bearer <regional account token>` and JSON `{ "rtt_ms": 42 }`.
- RTT samples are accepted only for an account with an active fleet assignment, and only in the region encoded in its signed account token.
- Input is bounded to 0–5000 ms. Regional summaries expose sample count, median RTT, and p95 RTT.
- Samples older than 90 seconds are excluded automatically; telemetry is observational and cannot move a player between account regions.
- Fleet dashboard API snapshot now includes per-region telemetry under `regions.<region>.telemetry`.
- Existing least-reserved-match selection remains the balancing policy within each player's own region. MENA and Europe remain isolated.

## Client integration
Send a lightweight RTT sample periodically (for example every 15–30 seconds) after queue assignment, using a measured round-trip to the assigned match endpoint. Do not report a locally guessed value. The current endpoint records RTT for fleet monitoring; it does not yet dynamically migrate live players or automatically choose a cross-region destination.

## Safety boundaries
- No unauthenticated telemetry writes.
- No arbitrary account/region fields accepted from clients.
- No cross-region account migration or live-match transfer.
- Stale samples are excluded from summaries.
