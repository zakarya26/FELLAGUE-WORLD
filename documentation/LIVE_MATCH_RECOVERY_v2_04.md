# Live Match Recovery — v2.04

## Scope
Adds a backend orchestration layer for recovering a match on a replacement dedicated server in the **same configured region**. It builds on the integrity-checked, match/server-bound checkpoints from v2.03.

## Recovery sequence
1. A regional control-plane adapter authorizes recovery for the exact match, region, failed source server and recovery request ID.
2. The adapter allocates a replacement server in that same region.
3. The coordinator rejects missing/invalid targets and any cross-region allocation.
4. The checkpoint store verifies that a non-expired, supported-schema checkpoint exists for the exact match and failed source server, and validates its SHA-256 integrity.
5. The target restore adapter receives the snapshot and target server metadata. Recovery is reported successful only when that adapter explicitly returns `True`.

## Safety and boundaries
- No client region selection, cross-region player migration, or automatic matchmaking fallback is introduced.
- No join/access credentials are persisted by this recovery coordinator.
- Missing adapters, allocation failures, absent checkpoints, corruption and rejected restores do not report a successful recovery.
- The checkpoint is tied to the failed source server; the replacement target is separately supplied to the restore adapter.
- The coordinator is backend orchestration, not a live Godot server implementation. Production recovery still requires authenticated regional authorization/allocation adapters and a dedicated-server adapter capable of reconstructing authoritative world state, player states, timers, loot and match phase. Those runtime integrations and real infrastructure failover have not been exercised here.
- Recovery orchestration should be invoked by a trusted regional control plane, not exposed directly as an unauthenticated public endpoint.
