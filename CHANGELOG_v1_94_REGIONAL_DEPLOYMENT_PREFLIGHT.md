# v1.94 — Regional Deployment Preflight

- Added a read-only deployment preflight for the independent MENA and Europe fleets.
- Checks that both regional blocks exist, use distinct public endpoints, have valid UDP ranges and positive instance limits, and define separate sufficiently long authentication/internal API secrets.
- Secret values are never printed; only pass/fail and a safe explanatory detail are returned.
- Added `--check-config` to validate a deployment config and exit with status 0 when ready or 2 when configuration is incomplete.
- Existing region isolation remains unchanged. No cross-region player migration, remote host provisioning, firewall changes, process launch, or automatic scale-down is performed by preflight.

The example configuration intentionally contains placeholders and is expected to fail preflight until operators provide real regional hosts and unique secrets.
