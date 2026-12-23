# v2.01 — GLOBAL MATCHMAKING GATEWAY

- Added a global one-tap play orchestration service.
- Federation ticket validation precedes routing.
- Fresh measured RTT samples select the best configured and available region.
- Admission is delegated to a trusted regional adapter with an idempotency request ID.
- Missing adapters, stale telemetry, revoked identities, and unavailable regions fail closed.
- The player is never asked to choose a region or server.
- Added focused tests for routing, validation, failure modes, secret filtering, and adapter delegation.
