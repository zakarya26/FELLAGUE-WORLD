# FELLAGUE WORLD v2.20 — ADVANCED HIT DETECTION & LAG COMPENSATION

## Changes
- Added a server-owned per-player position/view history buffer, capped at 12 samples and a 250 ms history window.
- History is recorded only after movement samples pass the existing server-side movement validation.
- Added server-initiated latency probes with sequence and send-time validation; the server maintains an RTT estimate per peer.
- Shot rewind is calculated by the server as RTT / 2 and clamped to 150 ms. Clients cannot submit timestamps or choose rewind duration.
- Shot origin, yaw and pitch are evaluated from the server's historical shooter state; player target centers are interpolated from historical samples.
- Current server combat state remains authoritative for alive/team eligibility, weapon cadence, ammunition and damage.
- Preserved automatic worldwide matchmaking and player-facing one-action entry; no manual region/server selection was introduced.

## Scope note
This is bounded position-based lag compensation, not full physics rewind. It does not rewind collision geometry, moving doors, cover, or terrain, and it requires in-engine multiplayer validation before production use.
