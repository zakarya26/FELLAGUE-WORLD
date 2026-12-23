# Test Report — v1.86 Durable Fleet State

Date: 2026-12-22

| Check | Result |
|---|---:|
| Backend unit suite | **37 passed, 0 failed** |
| Static project check | **340 passed, 0 failed** |
| Python compilation | **Passed** |
| Fleet config JSON parse | **Passed** |
| Durable state restart test | **Passed** |
| Corrupt state startup safety test | **Passed** |
| Event journal hash-chain verification test | **Passed** |
| ZIP integrity | Pending packaging check |
| Godot 4.8 executable | Not available (`godot` not found) |
| GDScript parser/import/runtime | Not run |
| Actual dedicated-process crash recovery | Not run; live match-state persistence is not implemented |
| Multi-host MENA/Europe production deployment | Not run |

The Python suite emitted `ResourceWarning` messages for unclosed SQLite connections in existing auth tests; these warnings did not fail the suite and are not evidence of a clean resource-lifecycle audit.
