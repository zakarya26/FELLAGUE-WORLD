# v3.07.6 — Test Lifecycle & Dependency Validation

## Scope

This maintenance release addresses the test-process shutdown hang observed after
pytest had printed its complete success summary. It also makes the structural
audit repeatable without creating Python bytecode or pytest cache artifacts.

## Changes

- Added `tools/run_tests_bounded.py`, which runs pytest in an isolated process
  group with bytecode generation and pytest cache disabled.
- The runner enforces a configurable wall-clock timeout. If pytest has emitted
  an all-passed summary but the interpreter remains alive, it terminates the
  isolated process group and reports the distinction explicitly. A timeout
  before a successful summary remains a failure.
- Kept the existing read-only project integrity audit; removed generated cache
  artifacts from the release tree after validation.
- No gameplay systems, production dependencies, legacy modules, or scenes were
  deleted. Static dependency evidence alone is not sufficient to prove that a
  runtime-loaded Godot script or dynamically imported Python module is unused.

## Validation

- Backend suite: 802 passed in the direct run; interpreter shutdown did not complete within the observed timeout. The new wrapper has not yet been verified end-to-end.
- Project integrity audit: 309 checks, 0 failures (after cache cleanup).
- Godot static check: 426 passed, 0 failed.
- Godot 4.8 executable was not available in this environment; parser/import,
  scene execution, Android export, and multiplayer runtime remain unverified.

## Remaining risks

- The root cause of the post-summary Python interpreter hang has not yet been
  isolated to a specific test fixture or imported module. The wrapper prevents
  CI/release jobs from hanging indefinitely but is a lifecycle containment
  measure, not proof that the underlying resource leak is fixed.
- The current structural audit validates resource paths and duplicate code
  basenames; it does not establish a complete runtime dependency graph.
- Production multi-region, multi-device networking and server load tests remain
  required before launch.
