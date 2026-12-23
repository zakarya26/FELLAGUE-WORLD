# FELLAGUE WORLD v1.80 — Authoritative Match Result Submission

## Implemented

- The dedicated server creates a unique region-scoped match ID when allocating a match.
- It snapshots the authenticated account IDs for human participants. Bot identities are never sent to the account service.
- The server records each participant's placement at elimination/forfeit time and credits kills only when the killer is a human account in the match roster.
- When one fighter remains (or the match reaches zero living fighters), the server closes the match and creates the final result batch itself.
- The dedicated server posts the result batch to the region's private `/internal/v1/match-result` endpoint using `FELLAGUE_PROGRESS_API_URL` and `FELLAGUE_INTERNAL_API_KEY` from its process environment.
- Results are written to a region-specific `user://match_result_outbox/` before transmission. Failed submissions remain on disk and are retried on the next dedicated-server start. Successful submissions remove the outbox file.
- The existing account API's `(match_id, account_id)` uniqueness makes retries safe and prevents duplicate XP/stat awards.
- The match host refuses new queue admissions after finalization; this server process is intended to host one match lifecycle.

## Dedicated-server environment

Set these on the dedicated server process only:

- `FELLAGUE_AUTH_SECRET`: same region's account-session signing secret (already required for token verification).
- `FELLAGUE_PROGRESS_API_URL`: base HTTPS URL for that region's account API, for example `https://auth-mena.example.invalid` (replace with the deployed URL).
- `FELLAGUE_INTERNAL_API_KEY`: region-specific 32+ byte secret shared with that region's account API.

For local development only, loopback HTTP URLs are accepted. Never put the internal key or auth secret in a client export. MENA and Europe must use different credentials and API URLs.

## Important limitations

- This is server-side integration code, not a deployed service. No public server, domain, database host, secrets, TLS certificate, or firewall rule was provisioned by this edit.
- Placement and kill totals depend on the current authoritative combat/elimination events. The broader game still needs full-world collision/line-of-sight validation and multi-client end-to-end testing before competitive use.
- If all fighters disconnect or a match process is terminated before the match-finalization path runs, the result batch may not be created. The outbox protects a batch once created; it is not a full crash-recovery match journal.
- A dedicated server process hosts one match and then closes admission. Production matchmaking should launch/allocate a fresh process for each match or add a supervised multi-match worker model.
- Godot 4.8 runtime/parser and live multi-device tests were not available in this environment.
