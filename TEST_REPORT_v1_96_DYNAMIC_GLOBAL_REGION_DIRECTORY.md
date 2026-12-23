# v1.96 test report — Dynamic Global Region Directory

## Automated backend tests

Command: `python -m unittest discover -s tests/backend -v`

Result: **61 tests passed, 0 failed**.

The new contract tests verify that:
- Fleet preflight accepts 25 distinct independently configured region IDs in one test configuration.
- The client region directory no longer contains a hard-coded MENA/Europe fallback.
- The lobby uses the configured default region and handles an empty region directory safely.
- The published region directory is a unique-ID data-driven array with an explicit unbounded scaling policy.

## Additional checks

- Python bytecode compilation: passed for fleet manager, auth server, and backup utility.
- JSON parsing: passed for `server/region_endpoints.json` and `backend/fleet/fleet_config.example.json`.
- ZIP integrity: passed (`unzip -t`).
- Godot editor/runtime validation: **not run**; a Godot executable is not installed in this execution environment.
- Production/global reachability: **not tested**; real region endpoints, DNS, hosts, and UDP deployment must be provisioned.
