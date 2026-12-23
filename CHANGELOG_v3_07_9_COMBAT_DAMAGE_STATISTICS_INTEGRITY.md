# v3.07.9 — Combat Damage & Statistics Integrity

## Scope
Tighten the server-authoritative path from validated weapon impact through damage attribution, assist eligibility, account progression, and public statistics.

## Changes
- Combat damage totals now add only effective health removed (`min(remaining_health, weapon_damage)`). Overkill no longer inflates a player's damage statistic or the victim's assist-contribution ledger.
- Assist attribution continues to require a real authenticated account attacker, at least 20 effective damage within the 30-second contribution window, and excludes the killer and victim.
- Regional account match-result validation now requires JSON integer values for kills, placement, assists, shots, hits, and damage. Booleans, fractional numbers, and numeric strings are rejected instead of silently coerced by `int()`.
- Existing bounds and the `hits <= shots` invariant remain enforced.
- Updated the account match-result API contract and refreshed regression tests whose source assertions previously expected unbounded weapon damage to be counted.
- No production systems, old scenes, assets, or legacy runtime dependencies were deleted.

## Compatibility
The match-result payload shape is unchanged. Existing valid dedicated-server payloads already send integer counters. Legacy callers that send numeric strings, floats, or booleans for counters will now receive `400 invalid_result_entry`; this is intentional input hardening.

## Validation
- Focused combat/account/elimination tests: 49 passed (including 6 subtests).
- GDScript static checker: 426 passed, 0 failed.
- Project integrity audit: 309 checks, 0 failures after generated caches were removed.
- Full suite: 811 tests collected. The verbose run reached the final integration tests and all displayed tests passed, but the pytest process remained alive after the final test and was terminated by the execution timeout before pytest printed its final summary. Therefore a clean full-suite exit is not claimed.
- Godot 4.8 runtime, multi-client combat, packet-loss soak, and live account API submission remain unverified.
