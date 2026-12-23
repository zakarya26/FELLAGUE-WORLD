# v1.78 — Regional Accounts and Server Admission

- Added a regional account API using Python's standard library and SQLite.
- Added salted scrypt password hashing; plaintext passwords are not persisted.
- Added signed, expiring, region-bound HMAC-SHA256 access tokens.
- Added register/login/profile API routes and basic per-IP throttling.
- Added account API, username and password controls to the Godot lobby.
- Added account token to the ENet region admission handshake.
- Dedicated server verifies token signature, expiry, issuer, audience and region before queue admission.
- Prevents one account from joining the same regional match server more than once concurrently.
- Added separate database paths and deployment guidance for MENA and Europe.
- Bot AI remains unchanged; bots remain fill-only.

## Not yet production complete

No cloud service was provisioned, no public DNS/TLS endpoint was deployed, and no real player database was hosted. Email verification, password recovery, social login, account migration, progression writes, backup/restore operations and live multi-device testing remain outstanding. Godot 4.8 runtime validation is required before deployment.
