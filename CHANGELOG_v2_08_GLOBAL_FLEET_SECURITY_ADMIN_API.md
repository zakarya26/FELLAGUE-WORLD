# v2.08 — Global Fleet Security & Admin API

- Added bearer-token authenticated fleet snapshot and audit endpoints.
- Added strict allow-listed pause/resume/drain/restart actions.
- Added SQLite administrative audit persistence with sanitized outcomes.
- Added constant-time token digest comparison and minimum token length enforcement.
- Added request size limits and security response headers.
- Kept player routing and regional match placement outside the admin API.
- Documented HTTPS proxy, secret manager, least privilege, identity/MFA and adapter requirements.
