# FELLAGUE WORLD v2.23 — CLIENT INPUT PREDICTION & SERVER RECONCILIATION

- Added a monotonic client movement-input sequence to each submitted movement sample.
- Added a bounded 64-entry local prediction history; oldest predictions are discarded under pressure.
- The server acknowledges only input sequences attached to movement states it accepted after its existing movement and alive-state validation.
- Authoritative state snapshots now carry the last accepted input sequence for each peer.
- Clients retire acknowledged prediction entries and emit `local_state_reconciled` with the authoritative position, residual position error, and acknowledged sequence so the player controller can apply a bounded visual/physics correction.
- Prediction bookkeeping resets when the network session resets.
- Existing server movement validation and server-owned combat/alive state remain authoritative. Global matchmaking and automatic region/server selection are unchanged.

This increment provides the sequence/acknowledgement and reconciliation contract. It does not yet apply a movement replay/correction inside the character physics controller; that requires in-engine integration and playtesting.
