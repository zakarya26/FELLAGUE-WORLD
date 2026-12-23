# FELLAGUE WORLD v2.40 — Global Clan Wars

- Added leader-authorized global clan challenges, acceptance, and cancellation.
- Added server-signed match result ingestion with HMAC-SHA256 verification.
- Added idempotent match-result storage and duplicate match rejection.
- Added global clan-war standings (3 points for a win, 1 for a draw, 0 for a loss).
- Added war lifecycle completion checks and a 100-match safety cap per war.
- Match results are accepted only for an accepted war and must originate from a trusted match-server integration.

Deployment note: mount these service methods behind authenticated API routes and provision a unique 32+ byte match-server secret. This module does not deploy servers or create live clan-war matches by itself.
