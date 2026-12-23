# FELLAGUE WORLD — Regional Accounts v1.78

## What is included

- A standalone Python standard-library account API (`backend/auth/auth_server.py`).
- Separate SQLite account databases per region (`accounts_mena.sqlite3`, `accounts_europe.sqlite3`).
- Password hashing with salted `scrypt`; passwords are never stored in plaintext.
- Region-bound, HMAC-SHA256 signed access tokens with a 12-hour expiry.
- Account registration, login, profile lookup, duplicate-name protection, input limits and a basic per-IP request limiter.
- Godot lobby fields for account API URL, username and password, plus register/login actions.
- The access token is kept in memory for the current app session (the player logs in again after restarting the app).
- The ENet admission handshake now requires a valid token signed for the exact region. The dedicated server checks the signature, expiry, issuer, audience and region, and prevents the same account from joining that server twice concurrently.

## Start an account API (one instance per region)

Use a different database and a strong random secret for each region. The account API binds to loopback by default and should be exposed only through a TLS reverse proxy.

```bash
export FELLAGUE_AUTH_SECRET="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"
python3 backend/auth/auth_server.py --region mena --host 127.0.0.1 --port 8080
```

Run the Europe service on its own host or isolated service with its own secret and database:

```bash
export FELLAGUE_AUTH_SECRET="<different-random-secret-for-europe>"
python3 backend/auth/auth_server.py --region europe --host 127.0.0.1 --port 8080
```

Do not use the example/test secret from automated tests. Keep each region's secret private and configure the matching value in that region's dedicated game server as `FELLAGUE_AUTH_SECRET`. The account API and the matching dedicated game server must use the same region secret. Never put this secret in the client build or in `project.godot`.

## Deployment requirements

1. Put each API behind HTTPS (Caddy, Nginx, or a managed TLS load balancer). Public plain HTTP is intentionally rejected by the Godot client except localhost development.
2. Set that region's `auth_endpoint` in `server/region_endpoints.json` to its public HTTPS API base URL.
3. Set `endpoint` to the public DNS name of that region's ENet dedicated server.
4. Configure the dedicated server with the matching `FELLAGUE_AUTH_SECRET` and `--region=mena` or `--region=europe`.
5. Back up each region's SQLite database, restrict filesystem access, monitor disk space, and rotate secrets only with a planned token invalidation window.
6. Use separate service accounts and firewall rules. Expose HTTPS for the API and UDP 24580 for the game server; do not expose SQLite files.

## API

- `GET /health` — service and region health.
- `POST /v1/register` — JSON `{ "username": "Player_01", "password": "at-least-10-chars" }`.
- `POST /v1/login` — same JSON body.
- `GET /v1/profile` — requires `Authorization: Bearer <access_token>`.

Usernames are 3–24 ASCII letters, digits or underscores. Passwords are 10–128 characters. Usernames are unique within each region; the MENA and Europe account stores are separate by design.

## Important scope boundary

This is a first regional account/authentication foundation, not a fully operated production identity platform. It does not yet provide email verification, password reset, social login, two-factor authentication, account transfer between regions, refresh-token rotation, a permanent player progression API, database replication, automated backups, DDoS protection or production observability. Those must be added and operationally tested before a public commercial launch.

The dedicated-server token check is implemented in Godot but still requires a Godot 4.8 runtime test and a live API + ENet test. Do not publish the servers until those tests pass.
