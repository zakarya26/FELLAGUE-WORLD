# v2.76 — Advanced Vehicle Damage & Destruction

- Added a server-authoritative vehicle component damage service for body, engine, fuel tank, and individually addressable wheels.
- Added component-specific damage scaling, bounded damage inputs, revision checks, duplicate-event protection, and vehicle wreck state when body or engine health reaches zero.
- Added validated snapshots for durable state transfer/recovery.
- The service requires both server confirmation and trusted server physics confirmation. It deliberately does not trust client collision claims.
- This is a backend state primitive: vehicle physics, handling penalties, fire/fuel effects, visual deformation, persistence wiring, and live replication remain integration work.
