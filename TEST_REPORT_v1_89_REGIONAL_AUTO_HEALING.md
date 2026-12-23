# v1.89 Test Report — Regional Auto-Healing & Guarded Failover

- Backend unit tests: **43/43 passed**.
- Python compilation (`backend/fleet/fleet_manager.py`): passed.
- Regional circuit opens at configured consecutive-failure threshold: passed.
- Degraded region rejects new allocation and reports healthy alternative: passed.
- Half-open probe after cooldown recovers region: passed.
- Existing backend matchmaking, token, journal, recovery, and process ownership tests: passed.

## Not performed
- Live MENA/Europe infrastructure failover test.
- Cross-region account-token exchange or live player migration (not implemented; tokens remain region-bound).
- Godot 4.8 runtime/export validation.
- Production load and network-latency tests.
