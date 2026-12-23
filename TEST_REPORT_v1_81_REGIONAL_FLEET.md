# Test report — v1.81 Regional Fleet Foundation

- Fleet allocation and region separation: PASS
- Per-region concurrent-instance capacity: PASS
- Invalid region rejection: PASS
- Crashed process restart: PASS
- Bounded restart count: PASS
- Administrative stop state: PASS
- Backend suite: 19/19 passed
- v1.80 match-result audit: 15/15 passed
- v1.77 regional server audit: 6/6 passed
- v1.78 regional account audit: 10/10 passed
- Static project check: 335 passed, 0 failed
- Python compile check: PASS
- ZIP integrity: checked after packaging

Not executed: Godot 4.8 runtime/parser, live fleet process launch against a real Godot export, UDP/firewall/DNS tests, public HTTPS deployment, account-token matchmaking gateway, Android/PC multi-client tests, and production load/soak testing.

Restart note: automated restart verifies process supervision only. It does not recover a running match's memory state; an interrupted match may be lost.
