# v2.96 — Garage UI & Persistent Vehicle Customization

## Added
- Added a touch-friendly Arabic garage panel reachable from the main lobby.
- Added inventory handoff points so the authenticated account inventory service supplies owned vehicle IDs; the UI deliberately does not fabricate owned vehicles.
- Added paint, rim-finish, and decal selectors using the v2.95 allowlists.
- Added server-side persistence and restoration of cosmetic selections keyed by hashed account and vehicle identifiers.
- Restored saved cosmetics only after trusted server-side vehicle registration and owner assignment.
- Kept customization cosmetic-only; no speed, damage, armor, collision, or hitbox attributes are persisted or exposed.

## Security and deployment notes
- Client requests still carry option IDs and a monotonically increasing sequence; the server derives account identity from the authenticated peer mapping and verifies ownership.
- The included `user://vehicle_garage_profiles.cfg` store is a durable local server cache for development/single-node deployments. A production multi-region fleet must connect the same persistence API to the authoritative account-profile database; local files are not a cross-region database or cloud sync mechanism.
- The lobby now exposes the garage UI, but owned-vehicle inventory retrieval remains an integration point because the current account service contract in this project does not expose a vehicle inventory endpoint.
- Godot 4.8 scene import, live ENet synchronization, database failover, and Android touch/render performance require runtime validation.
