# v2.33 — Combat Statistics Integrity

- Added server-owned per-match counters for accepted shots, confirmed hits, and damage dealt by authenticated human accounts.
- Counted a shot only after server-side cadence, ammunition, alive-state, and equipped-weapon checks pass.
- Counted a hit only after authoritative server hit selection; client-reported hit or accuracy values are never accepted.
- Preserved combat counters when a reconnecting player is assigned a replacement peer ID.
- Included bounded shots, hits, and damage totals in authoritative match-result submissions.
- Added SQLite migrations and cumulative account-profile fields for shots, hits, and damage.
- Added validation requiring hits not to exceed shots and enforcing conservative per-match metric bounds.
- Extended duplicate-result integrity checks to include all combat metrics, preventing conflicting retries from altering account totals.

Accuracy is derived as hits divided by shots by the presentation layer; no client-supplied accuracy percentage is trusted or persisted.
