# v2.32 — Assist Attribution Integrity

- Added a server-owned per-victim damage contribution ledger populated only after authoritative hit validation.
- Credited assists only to authenticated human accounts that dealt at least 20 damage within the 30-second contribution window.
- Excluded the eliminated player and final killer from assist credit; bot damage never earns account assists.
- Added assist counts to elimination events and authoritative match result payloads.
- Extended account result validation and persistence with assist totals, including SQLite migrations for existing databases and idempotent duplicate-result checks.
- Reset assist and contribution state when a new match is allocated.

All thresholds and timestamps are evaluated by the server. Client-provided assist values are not trusted.
