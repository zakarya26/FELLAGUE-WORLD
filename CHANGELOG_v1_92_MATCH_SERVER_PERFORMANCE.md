# v1.92 — INTELLIGENT MATCH SERVER PERFORMANCE CONTROL

## Added
- Per-match Linux process resource sampling from `/proc/<pid>/status`: resident memory (RSS), peak RSS, and thread count.
- Per-match performance classification (`healthy`, `degraded`, `unknown`, or `unavailable`) exposed in the fleet snapshot for the admin dashboard.
- Configurable `match_performance.max_rss_mb` and `max_threads` thresholds.
- New human assignments skip a match whose measured process resources exceed configured limits; matchmaking may start a fresh match in the same region if regional capacity and host admission allow it.
- Existing players remain on their current match. No forced migration, cross-region transfer, or automatic process termination is performed by this policy.
- Existing host-level load and available-memory admission checks remain in place.

## Operational notes
- Process-level resource sampling currently uses Linux `/proc`; on unsupported platforms or inaccessible PIDs the state is `unknown`, not assumed healthy or overloaded.
- CPU pressure remains measured at host level through load average per CPU; per-process CPU percentage is not claimed by this release.
- Suggested defaults in `backend/fleet/fleet_config.example.json`: 2048 MiB RSS and 256 threads per match. Tune these against real server hardware and actual Godot dedicated-server profiles before production enforcement.
- This is backend fleet telemetry and matchmaking protection. It does not prove live MENA/Europe deployment readiness.
