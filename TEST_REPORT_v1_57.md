# FELLAGUE WORLD v1.57 — Test report

| Check | Result |
|---|---:|
| Static project audit (`python tools/static_check.py`) | **249 passed, 0 failed** |
| Python tool compilation (`python -m py_compile tools/*.py`) | **Passed** |
| Source indentation hygiene | **Passed** |
| No-rock placement and surface checks | **Passed** |
| Animation clip and fallback resolution checks | **Passed** |
| GLB header/version checks (static audit) | **Passed** |
| Godot 4.8 import/GDScript parse/scene runtime | **Not run — Godot executable unavailable** |
| Android device performance and thermal tests | **Not run** |

## Notes

The 13 failures reported by the previous static audit were caused by obsolete expectations for rock placement/surfaces, an outdated aircraft look-ahead distance, an outdated sprint-speed expectation, an animation check that did not account for documented fallback aliases, and one indentation issue. The audit now tests the current v1.56/v1.57 design. Only the indentation issue required a gameplay-source edit; the other changes corrected stale validation assumptions.

The separate historical reorganisation audit still reports stale v1.32 checksum approvals and parser assumptions. It is not evidence of 8 current gameplay defects. Godot runtime validation remains outstanding and must be completed with Godot 4.8 before claiming runtime readiness.
