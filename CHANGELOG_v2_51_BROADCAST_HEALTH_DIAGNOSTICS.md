# v2.51 — Broadcast Health Diagnostics

- Added a read-only `get_broadcast_health(match_id)` diagnostic for the trusted operations dashboard.
- Reports hash-chain integrity, sequence head, total events, per-kind counts, latest event metadata, match lifecycle, and live delay.
- Keeps the response restricted to public broadcast metadata; no actor coordinates or private match state are exposed.
- Added coverage for empty feeds, populated feeds, unknown matches, and malformed match IDs.
