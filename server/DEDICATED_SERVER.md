# FELLAGUE WORLD — Dedicated Matchmaking Server (v1.65)

This build adds an ENet dedicated-server process and a 60-slot matchmaking queue.
The server, not the client, counts connected human peers and computes `bot_slots = 60 - human_count` when the queue fills or the 25-second queue window expires. Empty queues do not launch matches.

## Start a server

Use a Godot 4.8 export of the project on a Linux host:

```sh
godot --headless --path /path/to/FELLAGUE_WORLD -- --server --port=24580
```

For a production deployment, export a Linux dedicated-server build and run it under systemd/container orchestration. Open UDP port 24580 (or the configured port) in the host firewall and cloud security group. ENet uses UDP.

## Client

The game lobby now has a server-address field and a Connect button. Enter the public DNS/IP of the dedicated server; the default `127.0.0.1` is only for local LAN testing. The client connects through ENet and is queued automatically.

## Important implementation boundary

v1.65 implements transport connection, server-side peer tracking, queue timeout/capacity, disconnect handling, and authoritative human/bot slot allocation. It does **not** yet implement authoritative in-match movement, replicated actor state, server-side hit validation, anti-cheat, reconnect/session persistence, regional matchmaking, accounts, or production deployment. Do not advertise this build as a fully playable online Battle Royale until those systems are implemented and tested with multiple devices.

The dedicated server must be deployed on infrastructure with a public IP/DNS and UDP access. No cloud account or server credentials were supplied, so no public server is provisioned by this project edit.

## v1.66 state replication increment

The server now relays a 20 Hz state snapshot for each connected human peer. Clients submit position/orientation/alive samples; the server checks roster membership and clamps movement deltas before broadcasting accepted states. The match scene renders other human peers as remote fighter actors and uses the allocated bot-slot count instead of always spawning 59 local bots.

This is a prototype transport/replication step only. Since the server does not yet simulate the full world collision and actor controller, position samples are still client-originated. Firing, hit validation, health, inventory, loot, zone damage, parachute state, bot simulation, anti-cheat, account services, matchmaking regions, and production deployment remain future work. A public server still requires separately provisioned Linux hosting with UDP access.

## v1.79 regional account progression service

The regional account API now exposes a private `POST /internal/v1/match-result` endpoint for saving verified match results. Configure `FELLAGUE_AUTH_SECRET` and a separate `FELLAGUE_INTERNAL_API_KEY` (both at least 32 random bytes) on the account API. The internal key must remain server-side and must never be placed in the Android/client export. Use unique secrets for MENA and Europe. See `backend/auth/MATCH_RESULTS_API.md` for the request contract and current integration boundary.

A SQLite online-backup utility is available at `backend/ops/backup_sqlite.py`; schedule it separately for each regional database and arrange encrypted off-host storage and restore drills. See `backend/ops/BACKUPS.md`.

**Important:** this revision adds and tests the progression API and backup tool, but the Godot match-end lifecycle is not yet wired to submit verified placements and kills. Do not represent live match progress as saved until that integration is complete and tested.
