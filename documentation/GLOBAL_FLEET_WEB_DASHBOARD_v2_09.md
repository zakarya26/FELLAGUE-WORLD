# FELLAGUE WORLD v2.09 — Global Fleet Web Dashboard

## Contents
The `dashboard/` directory contains a lightweight responsive operator dashboard:
- Global region/server totals, status/recovery counts, open incidents, players and matches.
- Dynamic region cards and per-server latency, CPU, memory, heartbeat, player and match telemetry.
- Administrative audit history.
- Confirm-before-send pause, resume, drain and restart actions.

## API contract
The dashboard calls the authenticated v2.08 endpoints:
- `GET /v1/admin/fleet`
- `GET /v1/admin/audit`
- `POST /v1/admin/actions`

The fleet snapshot now includes a `servers` array. Each server entry is an allowlisted telemetry projection; arbitrary health-row fields (including credentials/secrets) are not copied. Existing region aggregation remains dynamic and does not impose a region catalogue or fixed region count.

## Deployment
Serve `dashboard/` as static content behind the same HTTPS reverse proxy that routes `/v1/admin/*` to the Fleet Admin API. Configure the API base URL in the page to the API origin/path. The operator supplies a bearer token and operator ID at runtime. The token is held only in JavaScript memory, cleared from the password input after connection, and discarded by Clear session or page reload. Do not embed tokens in HTML, JavaScript, reverse-proxy configuration exposed to clients, or browser storage.

Production requirements: HTTPS, restrictive reverse-proxy access controls, strong per-operator credentials, secret-manager rotation, network restrictions, and a real fleet/provider adapter. The dashboard itself does not deploy servers, create cloud resources, or establish a live worldwide fleet.

## Safety and scope
DOM rendering uses `textContent` and constructed elements rather than injecting backend data as HTML. Fetch requests omit browser credentials, disable caching and reject redirects. API base URLs are restricted to HTTP(S); HTTPS pages reject HTTP API endpoints. Administrative operations require an explicit confirmation and use the v2.08 allowlist. This is an operator tool only: it does not ask players to select regions/servers and does not change matchmaking or player routing.
