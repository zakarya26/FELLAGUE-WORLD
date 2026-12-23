# Global Fleet Control Center — v2.07

`GlobalFleetControlCenter` provides a read-only aggregate view over the existing fleet health monitor and optional guarded recovery controller. It groups servers dynamically by their reported region, summarizes health states, active matches/players, open incidents, and durable recovery-attempt states.

## Integration

Construct it with the existing `LiveMatchHealthMonitor` and, optionally, `LiveMatchAutoRecovery`. Call `snapshot()` from an authenticated administrative/control-plane API. Authentication, authorization, transport security, and rate limiting belong to that hosting API and are not implemented by this aggregation class.

## Safety boundaries

- No hard-coded region list or region-count ceiling.
- Does not expose credentials, join tokens, or reconnect tokens.
- Read-only: it does not dispatch recovery or alter match placement.
- Does not route players; normal automatic server selection remains the gateway's responsibility.
- Requires live regional agents to submit authenticated telemetry and a host API to expose the snapshot. No production fleet is connected by this package alone.
