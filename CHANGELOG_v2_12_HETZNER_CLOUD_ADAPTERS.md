# v2.12 — Hetzner Cloud provider adapter

- Added an HTTPS REST adapter for Hetzner Cloud server create and status APIs.
- Added explicit internal-server-class to provider-server-type allowlisting.
- Added request-key labels and lookup-before-create retry reconciliation.
- Added safe status translation, bounded requests, and sanitized provider errors.
- Added mocked adapter tests; no live cloud account or paid instance was used.
- Production activation still requires operator credentials, network/security setup,
  game-server bootstrap registration, and live validation.
