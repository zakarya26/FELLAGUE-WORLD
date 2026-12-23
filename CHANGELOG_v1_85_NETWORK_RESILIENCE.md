# FELLAGUE WORLD v1.85 — NETWORK RESILIENCE

## Added
- Client-side ENet round-trip probes every 2 seconds.
- Smoothed RTT and jitter estimates plus an estimated missed-probe percentage.
- Lobby network-quality readout (RTT / jitter / packet loss).
- Automatic matchmaking reconnect lookup after an ENet disconnect or initial connection failure, with bounded retries.
- Reservation heartbeat every 30 seconds while a matchmaking reservation is active.
- Server-side 45-second combat disconnect grace for authenticated real players.
- In-memory snapshots of position, combat, inventory, and loadout are restored when the same account reconnects to the still-running match process.

## Important limits
- The 45-second combat snapshot is in memory. It does not survive a dedicated-server process crash or host restart.
- A fleet process restart can restore the endpoint/reservation path, but cannot restore the old world/combat state without durable match snapshots or event journaling.
- RTT/jitter/loss are client-measured and shown in the lobby. They are not yet aggregated into the fleet admin dashboard.
- Packet loss is an estimate based on unanswered unreliable probe replies, not a full ENet transport loss counter.
- Reconnection depends on a published matchmaking gateway, a valid regional access token, and the reservation still being alive.
