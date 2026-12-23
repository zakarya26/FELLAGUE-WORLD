# FELLAGUE WORLD — Regional Dedicated Servers (v1.77)

## Initial launch regions

The first regional rollout is deliberately limited to two independent regions:

- `mena` — Middle East and North Africa (Arabic-speaking region)
- `europe` — Europe

The lobby reads `server/region_endpoints.json`, presents the region selector, and connects to the endpoint configured for that region. If an endpoint is blank, the player must enter that region's public IP/DNS manually. Blank endpoints are intentional: this repository does not contain cloud credentials or provisioned public infrastructure.

## Run the two regional server processes

Export the project as a Linux dedicated/headless server and deploy one or more independent instances in each region. Each instance must be configured with its own region ID:

```sh
# MENA host
./FELLAGUE_WORLD.x86_64 --headless -- --server --region=mena --port=24580

# Europe host
./FELLAGUE_WORLD.x86_64 --headless -- --server --region=europe --port=24580
```

Open UDP `24580` in the host firewall and cloud security group. Use separate public DNS records, for example `mena.<your-game-domain>` and `eu.<your-game-domain>`, and set those real deployed hostnames in `server/region_endpoints.json` before shipping the client. The example DNS names are naming guidance only, not live endpoints.

## Region isolation

- A client chooses `mena` or `europe` in the lobby.
- After ENet connects, the client sends its selected region ID to the dedicated server.
- The server admits the peer to the matchmaking queue only if the requested region matches the server's configured region.
- A mismatched region or full/started match is rejected; it is not silently routed into another region.
- Each regional server independently owns its 60-player queue and match allocation.
- Bot fill remains limited to empty seats after the regional queue closes. No additional bot-AI scope was added in this milestone.

## Deployment topology

For an initial production setup, deploy at least one dedicated match host in MENA and one in Europe. For real concurrency, run multiple match processes per region behind a regional matchmaking/allocation service; do not put several independent match processes behind one generic UDP load balancer unless it supports session-aware UDP routing. The current project milestone supplies region selection and server-region admission checks, not a cloud allocator or fleet manager.

## Still required before public launch

- Provision actual MENA and Europe Linux hosts and configure real DNS/IP endpoints.
- Add a regional match allocator that chooses a healthy process with free capacity.
- Add account authentication and bind account identity/progression to a region policy.
- Add persistent databases, backups, operational monitoring, DDoS protection, secrets management, and deployment automation.
- Test two clients against each live regional host, then test cross-region rejection, disconnects, full queues, and server restarts.

No public servers have been provisioned by this code change. A successful static audit is not a live-network test.
