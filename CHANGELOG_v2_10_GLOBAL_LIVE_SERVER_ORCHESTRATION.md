# v2.10 — Global Live Server Orchestration

- Added region-count-agnostic coordinator for independently configured regional supervisors.
- Added periodic refresh, global operational snapshot, safe match metadata projection, and optional human-demand scale-up with cooldown.
- Added explicit regional admin adapter methods for pause, resume, drain, and guarded empty-match restart.
- Added paused match lifecycle state to fleet capacity accounting.
- Kept scale-down and cross-region player migration disabled.
- Added orchestration unit tests and deployment/integration documentation.
