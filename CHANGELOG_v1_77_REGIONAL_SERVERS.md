# v1.77 — MENA + Europe Regional Server Foundation

- Added a configurable region directory for MENA and Europe.
- Added a region selector to the lobby and region-specific endpoint/UDP-port lookup.
- Removed the unsafe localhost default from the online server address field; blank endpoints now require a real configured endpoint or manual IP/DNS entry.
- Added dedicated-server startup selection with `--region=mena` or `--region=europe`.
- Added a region handshake: clients declare their selected region and the server only admits matching-region peers into its queue.
- Region mismatch, full server, or already-started match is rejected instead of being silently accepted.
- Added deployment documentation for separate MENA and Europe dedicated-server fleets.
- Bot AI was not expanded; bots remain match-fill only.

## Explicit boundary

This is regional selection and admission groundwork. It does not provision cloud machines, DNS, public IPs, databases, account services, regional fleet allocation, or production monitoring. Both endpoint values are intentionally blank until real hosting is deployed. Godot runtime and live multi-device tests remain required.
