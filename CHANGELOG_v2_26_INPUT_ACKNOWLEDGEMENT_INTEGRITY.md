# FELLAGUE WORLD v2.26 — INPUT ACKNOWLEDGEMENT INTEGRITY

## Changes
- Client reconciliation now rejects server snapshot acknowledgements that claim an input sequence greater than the client has actually issued.
- Acknowledgement advancement remains strictly monotonic; duplicate and stale acknowledgements cannot retire prediction history or trigger another correction.
- Prediction history lookup is explicit. If the bounded 64-entry history has rolled over before an acknowledgement arrives, reconciliation uses the authoritative server pose as its safe baseline rather than fabricating a historical prediction.
- Added session-scoped counters for impossible acknowledgements and prediction-history misses; both reset with the network session.
- Invalid local acknowledgements do not prevent the same snapshot from updating remote-player replication.

## Scope and limitations
- This hardens acknowledgement/reconciliation integrity; it does not claim full deterministic re-simulation of movement commands.
- Movement remains server-authoritative. Full command replay requires matching deterministic movement simulation and must be validated in Godot 4.8 with live network latency and packet-loss tests.
- Godot 4.8 runtime and multi-device live-match validation were not available in this environment.
