# v2.11 — GLOBAL CLOUD PROVIDER INTEGRATION

- Added a vendor-neutral cloud provisioning adapter contract.
- Added strict resource specification validation and explicit opt-in provisioning.
- Added durable SQLite provisioning requests and idempotent retry handling.
- Added provider state refresh with sanitized responses.
- Kept scale-down, termination, and cross-region player migration out of scope to protect active human matches.
- Documented provider IAM, secret management, networking, staging, and deployment requirements.
- No real provider credentials or live cloud deployment are included.
