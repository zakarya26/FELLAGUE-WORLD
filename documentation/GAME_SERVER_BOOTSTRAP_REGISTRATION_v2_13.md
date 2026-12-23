# Game-server bootstrap and registration — v2.13

A cloud VM is **not** eligible for matchmaking merely because the provider says it is running. The dedicated game-server process must register and then send authenticated health heartbeats.

## Flow
1. The trusted fleet control plane calls `GameServerRegistry.issue_bootstrap(server_id, region)` after provisioning. The region is a dynamic infrastructure identifier, not a player-facing choice.
2. Inject the returned one-time bootstrap token into the server process through the deployment secret channel. It expires after 15 minutes by default and is stored only as a SHA-256 digest.
3. The game-server process posts `server_id`, `region`, `bootstrap_token`, and `build` to `POST /v1/register`.
4. The registry returns a one-time `server_secret`. Keep it in process memory or a protected secret store; never log it or put it in a game client.
5. Send periodic `POST /v1/heartbeat` calls with server identity, secret, state, latency, active human players, active matches, and build.
6. Only a fresh `ready` heartbeat makes a server `matchmaking_eligible`. A stale heartbeat marks it unhealthy and removes it from eligibility.

## Service

`build_registry_server(host, port, registry)` exposes:
- `GET /health`
- `GET /v1/servers` (operator/internal network only)
- `POST /v1/register`
- `POST /v1/heartbeat`

The handler has a 16 KiB JSON body limit, no-store responses, and no secret fields in snapshots. Put it behind an HTTPS reverse proxy, restrict the snapshot endpoint to the control plane, apply firewall rules/rate limits, and use a durable protected SQLite volume or a production database with backups. The bootstrap-issuing method must only be called by the authenticated provisioning control plane; it is deliberately not exposed as a public HTTP route.

## Matchmaking integration boundary

The registry publishes readiness eligibility; the fleet/matchmaking control plane must consume this trusted snapshot before assigning new matches. It must not move active players between regions or interrupt active matches. This module does not itself implement the game protocol, start a Godot dedicated-server process, configure firewall ports, or establish live cloud credentials.

## Security and production limits

- Tokens and server secrets are random and only their SHA-256 digests are persisted.
- Bootstrap tokens are one-use and time-limited; heartbeat authentication uses constant-time digest comparison.
- Regions are data-driven and have no fixed MENA/Europe list.
- Heartbeats validate state and bounded metrics; secrets are excluded from snapshots and error payloads.
- Deploy behind TLS; the built-in HTTP server is not an Internet-facing TLS server.
- A real cloud deployment, provider account, game-server image, firewall policy, secret injection, and matchmaking adapter are still required. Local tests do not demonstrate live production connectivity.
