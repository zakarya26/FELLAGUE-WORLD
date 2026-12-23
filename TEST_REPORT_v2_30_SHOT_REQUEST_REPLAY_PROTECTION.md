# Test Report — FELLAGUE WORLD v2.30

- Backend unit/contract suite: **304 passed, 0 failures, 0 errors**.
- Python compilation: **79 files passed**.
- JSON validation: **10 files passed**.
- New v2.30 replay-protection contract tests: **4 passed** (included in the 304-test suite).
- ZIP integrity: checked after packaging.
- Godot 4.8 editor/headless parser or runtime: not run; no Godot executable was available in this environment.
- Real multi-client packet replay, latency, and live match behavior: not run.

The new tests verify source contracts for monotonic shot request IDs, server-side duplicate/out-of-order rejection, consuming request IDs before cadence/ammunition rejection, and peer/match cleanup. They do not replace runtime or adversarial network testing.
