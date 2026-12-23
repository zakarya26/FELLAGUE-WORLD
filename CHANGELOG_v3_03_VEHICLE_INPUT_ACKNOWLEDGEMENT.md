# v3.03 — Vehicle Input Acknowledgement & Reconciliation Hooks

## Changes
- Server vehicle snapshots now include the authoritative driver peer ID and the highest accepted driver-input sequence for that driver.
- Client replicas validate the acknowledgement metadata before accepting a snapshot.
- The local driver receives `vehicle_input_acknowledged(vehicle_id, acknowledged_sequence)` only when the snapshot identifies the local peer as the current driver.
- Existing server-authoritative vehicle simulation remains unchanged; this adds an explicit acknowledgement hook for safe client-side input-buffer retirement and future reconciliation.

## Scope and limitations
- This release does not introduce client-side vehicle physics prediction or replay of unacknowledged inputs. Those require a separately validated prediction/controller integration.
- Godot engine runtime and live multiplayer tests were not available in this environment.
