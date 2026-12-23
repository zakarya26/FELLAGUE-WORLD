# Test Report — v2.25

## Automated checks
- Backend unit tests: **286 passed, 0 failures, 0 errors**.
- Python backend compilation (`py_compile`): passed.
- Fleet configuration JSON validation: passed.
- ZIP integrity (`unzip -t`): passed.

## New contract coverage
Static contract tests cover:
- finite Vector3 and angle rejection before movement arithmetic;
- world-coordinate envelope validation on all submitted samples;
- 120 Hz per-peer packet-rate ceiling;
- rejected packet accounting;
- per-peer timing cleanup on disconnect/session reset;
- preservation of server-owned alive state, accepted position, and input acknowledgements.

## Runtime limitations
Godot 4.8 is not installed in this environment. GDScript engine parsing, physics timing, and live multiplayer behavior have not been executed or verified. The 120 Hz ceiling and movement bounds require real-device/network tuning before production use.
