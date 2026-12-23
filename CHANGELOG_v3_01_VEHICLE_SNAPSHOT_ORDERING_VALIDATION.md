# FELLAGUE WORLD v3.01 — Vehicle Snapshot Ordering & Validation

- Added a monotonically increasing transport sequence per vehicle. It advances for every published snapshot, including periodic movement snapshots, independently of the global diagnostic sequence and the state-change snapshot revision.
- Client replicas reject duplicate or stale per-vehicle snapshots before applying transforms or gameplay state. Independent vehicles do not block one another when packets arrive in different orders.
- Added strict snapshot validation for finite transforms and numeric state, plausible speed/health/fuel bounds, exactly four wheel-integrity entries, and exactly four non-negative occupant IDs.
- Kept server authority over vehicle simulation and preserved the existing unreliable-ordered movement transport and reliable event paths.

This change improves stale-packet resilience and malformed-state rejection. It does not claim live multiplayer, Godot engine, or Android validation.
