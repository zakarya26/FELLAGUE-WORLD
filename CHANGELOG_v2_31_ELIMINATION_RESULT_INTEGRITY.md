# FELLAGUE WORLD v2.31 — Elimination Result Integrity

## Changes
- Match elimination accounting now returns an explicit accepted/rejected result.
- The victim's placement entry is used as the idempotency guard, preventing duplicate kill progression and alive-count decrements.
- Self-eliminations do not award a kill to the victim.
- Authoritative elimination events now include a stable match/victim elimination ID, placement, killer kill total, and remaining alive count.
- Elimination event emission is gated on successful authoritative match accounting.

## Validation scope
- Added static contract tests for idempotent elimination accounting, stable event identity, authoritative progression fields, and self-kill handling.
- Static contract tests do not replace Godot 4.8 runtime tests or live multiplayer match validation.
