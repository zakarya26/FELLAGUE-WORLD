# Automatic Play Entry — v1.98

## Player experience
The normal player flow is one **Play** button. The client sends the authenticated bearer token to `POST /v1/play`; it does not request a region, server list, host, port, or match ID. The service reserves a seat in the least-loaded healthy match in the authenticated account region, or starts a match when capacity allows. The response contains the connection endpoint for the game client.

## API
- `POST /v1/play`
- Header: `Authorization: Bearer <access_token>`
- Body: `{}` (no server-selection fields)
- Success: match ID, host, UDP port, transport, reservation count, and `entry_mode: automatic`.
- Existing `/v1/matchmaking/queue` remains available for compatibility.

## Global routing boundary
The fleet API now supports the one-tap play contract. To make this one URL serve players worldwide, production must expose one global HTTPS ingress in front of the regional fleet gateways and route new sessions to a healthy nearby region using deployment-level latency and health routing. This cannot be truthfully marked live until real regional hosts, DNS, certificates, firewall rules, and health checks are deployed.

Current account JWTs are region-bound. This version does not silently migrate accounts, active matches, or tokens across regions. Global identity federation and cross-region account portability require a separately designed secure identity layer; do not fake this by accepting another region's JWT secret.

## Client contract
1. Show one Play button.
2. On tap, call the single configured global `/v1/play` URL with the player's bearer token.
3. Show a short connecting/loading state.
4. Connect to the returned game host and UDP port.
5. If the service returns `503`, retry with bounded backoff and show a friendly temporary-capacity message.

Do not show the region directory or server browser in the normal player flow. It remains an operational/discovery endpoint, not a player task.
