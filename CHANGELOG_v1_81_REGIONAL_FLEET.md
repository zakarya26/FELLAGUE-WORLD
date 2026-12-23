# FELLAGUE WORLD v1.81 — Multi-match regional fleet foundation

## Implemented
- Added a Python fleet supervisor that launches one isolated headless Godot dedicated-server process per match, matching the v1.80 one-match-per-process design.
- Added separate MENA and Europe pools with independent public hosts, UDP port ranges, concurrent-instance limits, and server environment configuration.
- Added capacity-aware match allocation with unique region-scoped allocation IDs and UDP connection details.
- Added process monitoring, bounded exponential-backoff restart attempts, and administrative stop support.
- Added host load-average and memory pressure indicators plus active-match/capacity/process-state reporting.
- Added an authenticated private control API and live HTML operations dashboard.
- Added six automated fleet-supervisor tests.

## Validation
- Backend unit tests: 19/19 passed (including 6 fleet tests).
- v1.80 match-result static audit: 15/15 passed.
- v1.77 regional server static audit: 6/6 passed.
- v1.78 regional account static audit: 10/10 passed.
- Project static check: 335 passed, 0 failed.
- Python bytecode compilation: passed.

## Boundaries
- No public hosts, cloud machines, DNS, TLS, firewall rules, or production secrets were provisioned.
- The allocation API is private and must be called by a trusted matchmaking gateway; it is not safe to expose the admin key to game clients.
- Lobby-to-fleet allocation and player-account-aware queue orchestration are not yet wired into the game client.
- A process restart starts a fresh match process; it does not restore in-memory players or an interrupted match. Match journaling/reconnect migration are future work.
- Godot 4.8 runtime validation, live UDP tests, real load tests, and multi-device regional tests were not available.
