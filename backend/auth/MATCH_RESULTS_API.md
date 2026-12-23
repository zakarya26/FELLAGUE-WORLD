# FELLAGUE WORLD — Server-authoritative progression API

The regional account service stores progression only after receiving a result from a trusted dedicated game server. The mobile client must never call this endpoint and must never receive the internal service key.

## Internal endpoint

`POST /internal/v1/match-result`

Required header: `X-Fellague-Internal-Key: <region-specific secret>`

Example body:

```json
{
  "match_id": "mena_match_20261222_000123",
  "results": [
    {"account_id": "00000000-0000-0000-0000-000000000001", "kills": 4, "placement": 1, "won": true},
    {"account_id": "00000000-0000-0000-0000-000000000002", "kills": 1, "placement": 2, "won": false}
  ]
}
```

The service validates that every account belongs to its own region, accepts 1–60 unique accounts, and requires combat counters (`kills`, `assists`, `shots`, `hits`, `damage`, and `placement`) to arrive as JSON integers (not booleans, floats, or numeric strings). It also enforces `hits <= shots` and bounded per-match values. Damage is the server-calculated effective health removed, capped at the victim's remaining health for each impact; overkill is not counted toward damage statistics or assist thresholds. Assists require a real account attacker, at least 20 effective damage within the preceding 30 seconds, and exclude the killer and victim. The service computes XP itself (100 participation + 20 per kill + 5 per placement point + 150 only when the trusted server explicitly marks `won: true`). New dedicated-server builds send the boolean `won` field; it must be a JSON boolean and may be true only for placement 1. This avoids awarding a win merely because a final player died with placement 1 in a draw/no-survivor completion. Legacy internal callers that omit `won` retain the historical placement-1 inference during migration. The client cannot submit XP, wins, level, or match totals. Each `(match_id, account_id)` is unique; an identical retry (including `won`) is safe and does not double-award progress. A conflicting retry is rejected. Existing databases add the `won` column through a non-destructive migration and preserve historical first-place win records.

## Required secrets

Set both environment variables on the regional account API:

- `FELLAGUE_AUTH_SECRET`: at least 32 random bytes, used only for signed account sessions.
- `FELLAGUE_INTERNAL_API_KEY`: a separate, at least 32-byte random secret shared only with the dedicated game-server service that reports match results.

Do not put either secret in a Godot client export. Use separate secrets for MENA and Europe. Restrict this endpoint at the reverse proxy/firewall to dedicated-server egress IPs where possible, and serve the API only behind HTTPS.

## Integration boundary — v1.80

The Godot dedicated-server lifecycle now builds the final human-player result batch from server-side elimination/forfeit events and submits it to this endpoint. A region-specific local outbox retains failed batches and uses the idempotent `(match_id, account_id)` key for safe retries. This code has static checks and backend API tests, but the Godot runtime and live dedicated-server-to-API flow have not yet been tested end-to-end. Do not claim production-verified progression until that test passes.

## Public regional leaderboard

`GET /v1/leaderboard?metric=wins&limit=20&offset=0` returns public ranked statistics for this account service's configured region. `metric` may be `wins`, `kills`, `assists`, `damage`, `xp`, or `matches`; `limit` is 1–50 and `offset` is 0–10000. Entries omit account IDs and private authentication data. `accuracy_percent` is derived from server-persisted hits/shots and is not an authoritative input. This endpoint is regional, not a global cross-region ranking.

## Federated global leaderboard — v2.35

The global ranking is an aggregation service, separate from regional account databases. Each regional account service periodically exports a bounded snapshot containing `global_subject`, public username, region, and server-persisted totals (`wins`, `kills`, `assists`, `damage`, `xp`, `matches`, `shots`, `hits`). The regional service signs the canonical JSON payload (UTF-8, sorted keys, compact separators) with its own region-specific secret using HMAC-SHA256. The aggregator accepts only configured regions and verifies signatures in constant time.

Snapshots are timestamped and limited to 5,000 entries. The aggregator rejects stale/future timestamps, replayed or older snapshots, duplicate global subjects within a region snapshot, invalid metrics, and cross-region metadata mismatches. A global subject appearing in more than one regional snapshot is counted once; the newest snapshot wins, with region name as a deterministic tie-breaker. Public results never expose global subjects or regional account IDs. Regions with no fresh snapshot are explicitly reported in `stale_regions_excluded` and do not contribute stale ranks.

The reusable implementation is `backend/fleet/global_leaderboard.py`. Regional export scheduling, secret distribution, HTTPS deployment, and live multi-region operations remain deployment tasks; unit tests validate the aggregator contract but do not constitute production federation verification.

### Global leaderboard HTTP service

Run `python backend/fleet/global_leaderboard.py --host 127.0.0.1 --port 8090 --database data/global_leaderboard.sqlite3` with `FELLAGUE_REGION_LEADERBOARD_KEYS` set to a JSON object mapping every enabled region ID to a distinct random secret of at least 32 bytes. Regional publishers send `POST /internal/v1/region-snapshot` with JSON `{ "payload": <signed-payload> }` and header `X-Fellague-Region-Signature`. Public clients read `GET /v1/global-leaderboard?metric=wins&limit=20&offset=0`. The internal route must be firewalled to regional service egress and all traffic must be HTTPS in production.


## Federated global squad leaderboard — v2.36

The same federation service now accepts a separate squad snapshot stream. Each regional publisher sends `POST /internal/v1/region-squad-snapshot` with a signed payload containing `region`, `generated_at`, and up to 1,000 `squads`. Each squad contains `global_squad_subject`, `squad_name`, `region`, `wins`, `matches`, `kills`, `total_points`, and an optional roster of up to four members. Roster members contain `global_subject`, public `username`, and server-persisted `kills`, `assists`, and `damage`. Member and squad identity subjects are validated but stripped from public output. A player may appear only once across all rosters in a regional snapshot.

The aggregator uses the same region-specific HMAC-SHA256 key, freshness window, and monotonic timestamp/replay protection as the individual leaderboard. Cross-region squad identity duplicates resolve to the newest authoritative regional snapshot. Public clients read `GET /v1/global-squad-leaderboard?metric=wins&limit=20&offset=0`; supported metrics are `wins`, `matches`, `kills`, and `total_points`. Stale regions are excluded and reported.

These routes are implemented and covered by local unit/HTTP tests. Regional squad snapshot production, secret provisioning, HTTPS/firewall deployment, and live game integration remain unverified deployment tasks.
