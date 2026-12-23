# FELLAGUE WORLD v2.25 — AUTHORITATIVE MOVEMENT INPUT VALIDATION

## Changes
- Added finite-number validation for every client movement sample (position, yaw, and pitch) before vector arithmetic or angle normalization.
- Enforced a shared world-coordinate envelope for every sample, not only the first spawn sample.
- Added a server-side movement-packet rate ceiling of 120 samples/second per peer. The normal client send cadence remains 20 Hz; the ceiling allows short bursts and high-refresh clients while limiting packet-flood work.
- Added a rejected movement packet counter for malformed, out-of-envelope, over-rate, and invalid-sequence samples.
- Cleared per-peer packet timing state on disconnect and reset it when a peer is registered/restored.
- Preserved server authority over accepted position, alive state, yaw/pitch normalization, and acknowledged input sequence.

## Security and gameplay behavior
- Invalid samples are rejected without mutating authoritative movement state.
- Valid but excessive displacement continues to be clamped by the existing horizontal/vertical movement limits.
- This is validation hardening, not a full deterministic input replay or anti-cheat verdict system. Thresholds require tuning against real network conditions in Godot 4.8 and live matches.

## Scope limitations
- Godot 4.8 is not installed in this environment; GDScript parsing and runtime behavior have not been verified in-engine.
- No public production servers or multi-device live match were available. The checks below are automated repository/backend tests only.
