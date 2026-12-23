# FELLAGUE WORLD v2.06 — Guarded Live Match Auto-Recovery

- Added a durable coordinator that consumes live health snapshots and looks up active matches on each affected server.
- Automatically dispatches recovery only for stale/overloaded servers by default; degraded-only recovery is an explicit opt-in.
- Preserves the failed match's region and delegates to the existing same-region `LiveMatchRecovery` contract.
- Persists deterministic recovery IDs and attempt state, prevents duplicate successful dispatch, and applies a retry cooldown.
- Missing/failed adapters, invalid lookup results, blocked cross-region attempts, and retryable failures are surfaced without claiming success.

## Integration boundary
A deployment must supply authenticated health ingestion, `list_active_matches(server_id)`, and the existing authorization, replacement-allocation, checkpoint-store, and target-restore adapters. This coordinator does not itself detect OS process death, launch servers, or restore a Godot world. Those actions only occur through real deployment adapters.
