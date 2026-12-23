# v3.07.3 — Cloud Provisioning Idempotency Specification Binding

- Bind each cloud provisioning idempotency key to a canonical SHA-256 digest of the full validated server specification.
- Reject same-key/different-spec replays with HTTP 409.
- Fail closed for legacy request rows without a stored specification digest.
- Add SQLite schema migration and regression tests.
- Focused cloud provider tests: 12 passed.
- Static check: 426 passed, 0 failed.
- Full pytest run reached 100% with all displayed items passing, but process shutdown timed out; clean full-suite exit remains unverified.
