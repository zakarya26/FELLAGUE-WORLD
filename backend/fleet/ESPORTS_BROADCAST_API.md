# Global Esports Broadcast API — v2.47

The broadcast service adds a public presentation feed alongside the delayed spectator actor feed. It publishes **commentary, public scoreboard rows, highlight labels, and round/status labels only**. It is not a game-state or match-result authority.

## Gateway integration

Use `EsportsBroadcastService` from `esports_broadcast.py` with the **same SQLite database and match-server secret** used by `SpectatorReplayService`. The corresponding `spectator_matches` row must already exist. The trusted API gateway should expose the service methods below; this repository does not include a production HTTP router or deployment credentials.

### Trusted write

`POST /v1/internal/broadcast/matches/{match_id}/events`

The gateway passes the exact payload and its HMAC-SHA256 signature to `publish_event(payload, signature)`. Canonical JSON uses sorted keys, compact separators, and UTF-8. The signing secret must be at least 32 bytes and must never be shipped to a client.

Payload shape:

```json
{
  "match_id": "globalmatch_0001",
  "sequence": 0,
  "captured_at": 1700000000,
  "kind": "commentary",
  "data": {"caster": "Caster", "language": "ar", "text": "A close engagement"}
}
```

Supported kinds and exact public fields:

- `commentary`: `caster`, `language` (`ar`, `en`, `fr`, `es`), `text` (maximum 500 characters).
- `scoreboard`: `teams`; each team has `team_id`, `team_name`, `score`, and up to four players. Each player has `public_id`, `display_name`, `kills`, `assists`, and `alive`.
- `highlight`: `label`, `team_name`, `public_actor_id`.
- `status`: `label`, `round`.

Unknown keys are rejected. Coordinates, hidden actor state, inventory, private account identifiers, and client-supplied match outcomes are not accepted. Events are HMAC-authenticated, sequence-checked, append-only, and hash-chained. Duplicate, stale, or skipped sequences are rejected.

### Public read

`GET /v1/broadcast/matches/{match_id}/feed?after_sequence=-1&limit=20&language=ar`

The gateway calls `get_public_feed(match_id, now, after_sequence, limit, language)`. `limit` must be clamped to 1–100 at the gateway. The optional `language` filter accepts `ar`, `en`, `fr`, or `es`; omit it (or use `all` at the client) to receive all commentary languages. The filter applies only to commentary: scoreboard, highlight, and status events remain visible in every language. The page cursor advances across filtered-out commentary so clients do not repeatedly scan the same events. Live broadcasts use the configured server delay; completed matches may release the remaining public broadcast feed. The client cannot reduce or override the delay.

Example response:

```json
{
  "match_id": "globalmatch_0001",
  "status": "live",
  "delay_seconds": 30,
  "language": "ar",
  "events": [],
  "next_sequence": -1
}
```

## Security and operational requirements

- Authenticate internal writes as a trusted match-server/gateway operation; never expose the HMAC secret to Godot clients.
- Apply per-match and per-IP read rate limits at the gateway.
- Keep the broadcast endpoint on the same public-delay policy as the spectator feed.
- The public overlay is optional: failure to load it must not stop the underlying match spectator feed.
- Run `verify_chain(match_id)` during integrity audits.
- Production HTTP routing, TLS, secret rotation, multi-region replication, and load testing remain deployment tasks.


## Read-only broadcast health

The trusted operations dashboard may call `get_broadcast_health(match_id)` to inspect the public broadcast pipeline. The response includes match lifecycle status, hash-chain validity, last sequence, total events and counts by public event kind, latest event metadata, and the configured live delay. It never returns player coordinates, hidden inventory, private identifiers, or raw match snapshots. An empty feed is reported as a valid `empty` chain.
