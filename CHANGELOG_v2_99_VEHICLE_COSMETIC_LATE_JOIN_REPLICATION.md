# FELLAGUE WORLD v2.99 — Vehicle Cosmetic Late-Join Replication

- Added a client snapshot request after a vehicle's visual replica is registered.
- Added a server-side request handler that replies only to the requesting peer with the current vehicle customization and its revision.
- Snapshot requests are rate-limited per vehicle on each client to avoid repeated request spam.
- Removed the global-revision receive gate from cosmetic application. Ordering is now evaluated per vehicle, so an update for one vehicle cannot incorrectly suppress a valid update for another vehicle.
- Kept the existing server-authoritative ownership checks, cosmetic whitelist, reliable transport, and compact paint/rim/decal payload.

This is a Godot-side replication contract improvement. It does not implement cross-region profile replication or prove live multiplayer transport behavior; those require the production account/session services and a Godot 4.8 multi-client runtime test.
