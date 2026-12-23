# Test Report — v1.87 Fleet Journal Integrity Gate

Date: 2026-12-22

| Check | Result |
|---|---:|
| Backend unit suite | **39 passed, 0 failed** |
| Python bytecode compilation | **Passed (32 files)** |
| Static project check | **340 passed, 0 failed** |
| Fleet/config JSON parse | **1 passed, 0 failed** |
| Corrupt journal fail-closed regression | **Passed** |
| Snapshot/journal head mismatch regression | **Passed** |
| ZIP integrity | **Passed after packaging** |
| Godot 4.8 parser/import/runtime | Not run; executable unavailable |
| MENA/Europe production deployment | Not run |

Existing auth tests still emit SQLite ResourceWarning messages for unclosed connections; they do not fail the suite and remain outside this release's scope.
