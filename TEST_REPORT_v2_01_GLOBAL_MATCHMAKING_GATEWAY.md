# Test report — v2.01 Global Matchmaking Gateway

Executed: `python -m unittest discover -s tests/backend -v`

Result: **95 tests passed, 0 failures, 0 errors**.

The suite includes 14 focused gateway tests covering automatic region selection, federation-ticket validation/revocation, stale/future RTT rejection, no-eligible-region behavior, missing regional adapters, admission failure handling, request-ID validation/forwarding, and response secret filtering.

Additional checks:
- `python -m py_compile backend/fleet/global_play_gateway.py` — passed.
- `python -m json.tool backend/fleet/fleet_config.example.json` — passed.
- `unzip -t` on the release archive — passed.

Some pre-existing tests emit non-fatal SQLite `ResourceWarning` messages; they do not change the successful test result.

Scope limitation: the gateway orchestration contract and its decision logic are tested with injected regional adapters. Production HTTPS ingress, service-to-service authentication, live remote RTT measurement, regional adapters, and deployed dedicated servers were not available in this environment and are not claimed as live.
