# v2.04 — Live Match Recovery

- Added same-region live match recovery orchestration using v2.03 durable checkpoints.
- Added explicit recovery authorization, replacement allocation validation and cross-region rejection.
- Added target-server restore callback; success requires an explicit positive restore acknowledgement.
- Added per-call restore adapter injection to checkpoint persistence, avoiding mutation of a shared adapter during concurrent recoveries.
- Added recovery tests for successful restore, authorization, allocation errors, invalid targets, cross-region rejection, missing adapters and missing checkpoints.
- No claim of production Godot dedicated-server failover; runtime adapters remain deployment integrations.
