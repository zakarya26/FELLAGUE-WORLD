# FELLAGUE WORLD v2.03 — Match State Persistence

- Added SQLite-backed authoritative match checkpoint storage.
- Added atomic checkpoint writes, schema versioning, SHA-256 integrity verification, match/server identity binding, expiry and pruning.
- Added explicit capture and restore adapter hooks; missing or failed adapters return retryable errors.
- Added tests for normal restore, identity mismatch, expiry, corruption, schema mismatch, adapter failure/rejection, payload validation, supersession and pruning.
- Preserved worldwide dynamic region routing and automatic player entry from v2.02.

**Integration note:** Godot dedicated-server capture/restore adapters still need to be implemented and connected by the authoritative game server. This release supplies the backend persistence contract, not a claim of live-world recovery or global production deployment.
