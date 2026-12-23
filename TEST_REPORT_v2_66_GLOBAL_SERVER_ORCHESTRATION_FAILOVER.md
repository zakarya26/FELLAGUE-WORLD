# v2.66 Test Report — Global Server Orchestration & Guarded Automatic Failover

- Full backend unittest discovery: **554 passed, 0 failed**.
- New failover-controller tests: **11 passed**.
- New global-orchestrator integration tests: **2 passed**.
- Coverage includes failure thresholds, healthy-probe reset, unknown probe handling, cross-region target eligibility, latency selection, no-capacity blocking, retry cooldown, failed restore handling, fencing-token confirmation, inactive-match exclusion, arbitrary match counts, and persistence across controller restart.
- Existing cross-region disaster recovery, replicated storage, matchmaking, fleet, combat, spectator and gameplay contract tests remain green.
- Python emitted ResourceWarnings for unclosed SQLite connections in pre-existing test paths; the suite still completed successfully. These warnings are not reported as test failures.
- Godot 4.8 runtime, Android hardware, external cloud providers, distributed fencing and real multi-region failover were not available in this environment and remain unverified.
