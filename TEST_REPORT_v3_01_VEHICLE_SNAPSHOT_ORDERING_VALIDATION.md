# v3.01 Test Report

Scope: static source-contract tests for per-vehicle snapshot ordering and defensive packet validation.

Checks added:
- Server and client replica records initialize independent per-vehicle transport sequence state.
- Every snapshot publication increments that vehicle's transport sequence, including periodic snapshots where the state revision is unchanged.
- Client rejects duplicate/out-of-order packets before changing replica transforms or state.
- Validation rejects non-finite transforms/numeric fields, out-of-range speed/health/fuel values, malformed wheel arrays, and malformed occupant arrays.
- Per-vehicle ordering avoids incorrectly comparing independent vehicles against one global sequence.

Validation environment: Python contract tests only. Godot 4.8, live multiplayer peers, production matchmaking/account services, and Android runtime were not available; no engine parse or live-network success is claimed.
