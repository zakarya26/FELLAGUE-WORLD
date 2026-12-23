# Global Fleet Security & Admin API — v2.08

## Scope
Adds an authenticated administrative API around the existing read-only global fleet control center. It does not alter player matchmaking, select player servers, migrate matches, or expose game credentials.

## Endpoints
- `GET /v1/admin/fleet` — authenticated fleet snapshot.
- `GET /v1/admin/audit` — authenticated recent administrative audit events.
- `POST /v1/admin/actions` — authenticated allow-listed operation. Body must contain exactly `action`, `region`, and `server_id`. Supported actions: `pause_server`, `resume_server`, `drain_server`, `restart_server`.

All operations require `Authorization: Bearer <admin token>`; mutating actions also require `X-Admin-Id`. Tokens must contain at least 32 characters and are retained only as SHA-256 digests in service memory; they are never written to the audit database. Audit records store actor, action, target, outcome and a sanitized detail code, not credentials or request bodies.

## Adapter contract
Provide a trusted fleet adapter with one callable method for each action. Each method receives keyword arguments `region` and `server_id` and must return exactly `True` only after the underlying control plane confirms acceptance. Missing methods, exceptions, or non-`True` results are not reported as success. This API accepts requests; it does not itself implement provider-specific orchestration or guarantee that a machine restarted.

## Production deployment requirements
- Generate a unique high-entropy admin token (at least 32 characters) and inject it from a secret manager/environment; never commit it.
- Bind the service to a private interface/network. Put it behind an HTTPS reverse proxy; do not expose plain HTTP to the public internet.
- Restrict ingress to the operations network, add identity-provider/MFA controls at the proxy, rotate/revoke tokens, and back up/protect the audit database.
- Add per-identity rate limits and operational approval policy at the gateway before production use. The in-process rate limiter of the account service is not reused here.
- Keep fleet adapters least-privileged and scoped to the named region/server. Never pass arbitrary commands or user-provided method names to providers.

## Limitations
The module supplies the API/service boundary and audit persistence. A deployment must supply a real fleet adapter, HTTPS termination, secret distribution, operator identity integration, and provider permissions. Unit tests do not demonstrate production security certification or real server control.
