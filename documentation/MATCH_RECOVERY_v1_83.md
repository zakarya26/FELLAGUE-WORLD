# Match recovery and reconnect API — v1.83

The fleet gateway now maintains expiring seat leases for authenticated human accounts. Configure `reservation_ttl_seconds` in the fleet config (default: 120 seconds). A connected client should periodically call the heartbeat endpoint before the lease expires. After a network interruption, it can call reconnect to retrieve the same match allocation. If the server is still in its bounded restart cycle, reconnect responds with `503 match_recovering`; retry after the indicated delay. If the lease expired, it responds with `404 reconnect_window_expired`.

Every request uses the player's regional JWT:

```http
Authorization: Bearer <regional-account-JWT>
```

Endpoints:

| Method | Route | Purpose |
|---|---|---|
| POST | `/v1/matchmaking/queue` | Reserve a seat in the authenticated region |
| POST | `/v1/matchmaking/heartbeat` | Extend the seat lease |
| POST | `/v1/matchmaking/reconnect` | Return the original match allocation |
| POST | `/v1/matchmaking/release` | Release the reservation |

The current client calls `queue`. Integration of heartbeat/reconnect/release into the complete Godot gameplay lifecycle remains a required next step. Leases are in-memory and are lost if the fleet supervisor itself restarts. A restarted dedicated process does not recover the old combat/world state; it only reuses the match identity and UDP port for a bounded restart attempt. Do not describe this as full match-state restoration.
