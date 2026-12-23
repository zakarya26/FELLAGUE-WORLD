# v1.82 — Player Matchmaking Gateway

## Player flow

1. Player signs into the selected regional account service.
2. Lobby sends `POST {matchmaking_endpoint}/v1/matchmaking/queue` with `Authorization: Bearer <access_token>`.
3. Fleet gateway validates the JWT using that region's `FELLAGUE_AUTH_SECRET`.
4. Gateway reserves one of 60 seats in the least-reserved match that is still accepting players in that same region. If none exists, it starts a new headless Godot match process.
5. Response includes `match_id`, `region`, `host`, `port`, `transport=udp`, and `reserved_players`.
6. Godot client connects to the returned host/port. The dedicated server independently validates the same account token and region during its ENet handshake.

## Route

`POST /v1/matchmaking/queue`

Headers:

- `Authorization: Bearer <regional account access token>`
- `Content-Type: application/json`

Body: `{}`

Success response example:

```json
{
  "match_id": "mena_...",
  "region": "mena",
  "host": "match-mena.example.net",
  "port": 24580,
  "transport": "udp",
  "max_players": 60,
  "reserved_players": 12,
  "state": "starting",
  "reused": true,
  "account_id": "..."
}
```

The account token, not a client-provided region field, determines the region. The route does not accept or require the fleet admin key.

## Deployment

- Set `FELLAGUE_AUTH_SECRET` in each region's `server_environment` to the matching auth service signing secret (minimum 32 random bytes).
- Set `matchmaking_endpoint` for each region in `server/region_endpoints.json` to that region's HTTPS fleet gateway base URL, e.g. `https://fleet-mena.example.net`.
- Keep `endpoint` as the game server address only for manual direct-connect fallback; matchmaking returns the actual host/port.
- Do not expose the fleet control API without HTTPS/VPN and a strong admin key.
- Keep MENA and Europe secrets, queues, processes, and account databases isolated.

## Limitations

Seat reservations are currently in memory. A client can reserve a seat and fail to connect, leaving that reservation counted until the match process exits. The matchmaker currently has no queue cancellation, reservation expiry, reconnect ticket, or match-state recovery. These are follow-up reliability tasks, not claims of production readiness.


## Host pressure admission

The fleet checks host load and available RAM before launching a new process when admission thresholds are configured. The example defaults are `max_load_per_cpu=2.5` and `min_available_memory_bytes=1073741824` (1 GiB). If a configured threshold is exceeded, allocation returns HTTP 503 with `error=host_overloaded`, a 10-second retry hint, and measured pressure. Existing matches continue to be monitored; this guard prevents adding another match to an overloaded host. If the OS does not expose a metric, that metric fails open and should be monitored operationally.
