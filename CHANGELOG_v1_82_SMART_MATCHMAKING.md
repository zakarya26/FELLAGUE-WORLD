# FELLAGUE WORLD v1.82 — Smart Matchmaking & Load Balancing

Built directly on v1.81 Regional Fleet Management.

## Added

- Public player matchmaking route: `POST /v1/matchmaking/queue`.
- Bearer JWT validation using the selected regional auth signing secret; validates HS256, issuer, audience, expiry, UUID account ID, and region claim.
- Automatic placement only within the player's authenticated region (MENA remains separate from Europe).
- Seat reservations per match, capped at 60 real-player reservations.
- Reuses an accepting match and selects the least-reserved eligible match in the region; starts another dedicated process when needed.
- Idempotent repeat queue requests for the same account and bounded match-join window aligned with the dedicated server's 25-second queue timer.
- Fleet dashboard and snapshots now show reserved real-player counts.
- Optional host admission guard rejects new matches when configured CPU-load or available-memory thresholds are exceeded; pressure details are included in the admin snapshot.
- Godot client `MatchmakingClient` calls the regional gateway with the account Bearer token, then connects to the returned UDP host/port.
- Manual direct-connect remains available as a fallback when a gateway endpoint has not yet been deployed.

## Security

- The fleet admin key is not sent to the game client.
- The queue endpoint accepts account Bearer tokens only and rejects invalid, expired, tampered, or cross-region tokens.
- Configure each region's `FELLAGUE_AUTH_SECRET` to exactly the same secret used by that region's account service. Never reuse the MENA secret in Europe.
- Publish only the gateway URL in `server/region_endpoints.json`; use HTTPS for the gateway and open the allocated UDP match-port ranges separately.

## Operational limits

- Reservations are in-memory and are not durable across fleet supervisor restarts.
- The gateway reserves seats before a client has completed the UDP handshake; failed/abandoned connection reservations are not yet released automatically.
- Reconnecting a player to an already-started match is not implemented. A process restart does not restore the match state.
- The matchmaker does not migrate a player between regions; the account's signed region claim is authoritative.
