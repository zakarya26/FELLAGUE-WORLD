# v2.60 — Global Match Recovery Preflight

- Added fail-closed validation before a recovery adapter attempts state restoration.
- Requires a healthy replacement server in the original match region.
- Verifies replacement capacity against the expected live-player count.
- Verifies checkpoint match/source identity, completeness, timestamp validity, and maximum age.
- Rejects source-as-target and cross-region recovery.
- Added focused tests for valid recovery and seven unsafe/invalid conditions.

## Operational boundary
This is a reusable control-plane safety gate. Deployment code must call it with authenticated,
current server observations and a durable checkpoint descriptor before invoking allocation/restore.
It does not itself transfer a Godot process, guarantee zero downtime, or reconnect Android clients.
Those require regional adapters and end-to-end deployment tests.
