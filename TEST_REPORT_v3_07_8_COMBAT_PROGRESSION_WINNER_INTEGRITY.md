# Test Report — v3.07.8 Combat-to-Progression Winner Integrity

| Validation | Result |
|---|---:|
| Full backend pytest suite | 810 passed in 34.06s |
| Focused account API + elimination contract tests | 28 passed in 13.00s |
| GDScript static checks | 426 passed, 0 failed |
| Project integrity audit | 309 checks, 0 failures |
| Python bytecode/cache artifacts in package | 0 |

## Added regression coverage
- A first-place row explicitly marked `won: false` does not increment wins or receive the win XP bonus.
- A true winner receives the win bonus and an identical retry does not double-award progression.
- Non-boolean winner values and `won: true` with placement other than 1 are rejected.
- Existing SQLite match-result rows migrate without losing historical first-place wins; legacy idempotent retries remain accepted.
- Godot match-result construction derives `won` from the server-selected `winner_peer_id`.

## Not verified here
- Godot 4.8 editor/headless runtime import and scene execution.
- Live dedicated-server to regional account API HTTPS submission.
- Multi-client combat, packet-loss, and simultaneous-elimination soak tests.

Passing backend/static tests do not replace those runtime and deployment validations.
