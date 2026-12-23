# Test report — v2.07

- Backend unit suite: **156 passed, 0 failures, 0 errors**.
- New control-center tests: 4 passed (dynamic 17-region aggregation, empty fleet, required health adapter, malformed-row filtering).
- Python bytecode compilation: passed.
- Example fleet JSON validation: passed.
- ZIP integrity: passed.

The existing suite emitted ResourceWarnings for unclosed SQLite connections in legacy fleet-manager tests; these did not fail the suite. No Godot runtime or live regional infrastructure was available, so no live fleet integration or production deployment is claimed.
