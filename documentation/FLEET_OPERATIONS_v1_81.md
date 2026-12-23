# FELLAGUE WORLD v1.81 — Regional Fleet Operations

## Topology

- MENA and Europe are separate fleets. Each has its own public DNS name, UDP port range, account API URL, signing secret, and match-result internal key.
- A fleet allocation starts one headless Godot dedicated-server process per match, consistent with v1.80's single-match process lifecycle.
- Each match process has a 60-human slot ceiling. The supervisor limits the number of concurrent processes per region and returns the chosen UDP host/port.
- The supervisor exposes an authenticated operations API and a small live dashboard. Host load average, available/total memory (Linux `/proc/meminfo`), active matches, configured fleet limits, process IDs, states, and restart counts are displayed.

## Configure and run

1. Copy `backend/fleet/fleet_config.example.json` to a private deployment path and set the actual Godot binary, project path, public DNS names, non-overlapping UDP port ranges, and per-region maximum instances.
2. Replace every `SET_*` placeholder. Use different random secrets for MENA and Europe. Do not commit the filled configuration.
3. Set `FELLAGUE_FLEET_ADMIN_KEY` to a random secret of at least 32 bytes.
4. Run from a private management host/interface:

```sh
python3 backend/fleet/fleet_manager.py --config /etc/fellague/fleet_config.json --host 127.0.0.1 --port 8090
```

5. Put the dashboard/API behind VPN or an HTTPS reverse proxy with strict access control. Do not expose port 8090 directly to the public internet.
6. Open each configured UDP match port range in the corresponding cloud firewall/security group. Configure the lobby's MENA/Europe public endpoints only after the DNS and hosts are deployed.

## API

All control routes except `/health` require `X-Fellague-Admin-Key`.

- `GET /health` — supervisor liveness.
- `GET /v1/fleet` — regional fleet and host pressure snapshot.
- `POST /v1/matches/allocate` with `{"region":"mena"}` or `{"region":"europe"}` — allocate a match process; returns `match_id`, `host`, `port`, and UDP transport.
- `POST /v1/matches/{match_id}/stop` — stop a process.
- `GET /admin` — live HTML dashboard; it requests the admin key in the browser.

The allocation route is a trusted control-plane endpoint, not a public player matchmaking API. A production matchmaking gateway must authenticate the player/account, choose the correct region, call this route over a private network, and return the allocation to the client. Do not embed the fleet admin key in the Android/PC client. Client lobby integration and account-token-aware queue allocation remain a subsequent integration step.

## Failure semantics and limitations

The supervisor polls child-process health and restarts a crashed process with bounded exponential backoff (two retries by default). It enforces per-region instance and port limits. Host pressure metrics are sampled from Linux host facilities; they are operational indicators, not a full metrics/alerting stack.

**A restarted Godot process is a fresh process, not a restoration of the in-memory match.** Existing players may be disconnected and the interrupted match may not produce a final result if it crashed before v1.80 finalized and persisted its outbox batch. The existing outbox only protects result batches already written to disk. Match-state journaling, reconnect migration, and recovery of an in-progress match are not implemented.

This is an operations/control-plane foundation. It does not provision cloud VMs, DNS, TLS, databases, or firewalls. No real MENA/Europe endpoints or secrets are supplied by this repository. Godot runtime, UDP reachability, real process load, and multi-device tests are still required before production.
