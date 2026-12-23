# v1.88 — Safe Fleet Recovery & Orphan Process Reconciliation

## Added
- Every newly launched dedicated match process receives explicit fleet ownership markers: match ID, region, and UDP port.
- Startup reconciliation scans Linux `/proc/*/environ` for those exact markers.
- A process is eligible for termination only when its match ID resolves to a restored `interrupted` record and its region and port match that record exactly.
- Unknown processes, marker mismatches, and processes belonging to non-interrupted matches are left untouched.
- Reconciliation outcomes are recorded in the in-memory recent operational event feed.
- Process scanning and termination are injectable for deterministic tests and platform-specific deployments.

## Safety
- No process is killed based only on executable name, PID reuse assumptions, port occupancy, or partial marker matches.
- Interrupted matches remain interrupted; this change does not claim to restore an old Godot world or player session.
- Existing interrupted match port reservations remain held until an operator resolves the match record.
- The feature is Linux `/proc`-based; on unsupported systems the scan safely returns no candidates.

## Validation
- Backend unit suite: 41 tests passed.
- Python compilation: passed.
- Live production-host process termination and Godot 4.8 runtime validation were not performed in this environment.
