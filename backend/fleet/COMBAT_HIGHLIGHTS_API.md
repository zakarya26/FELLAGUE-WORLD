# Combat Highlights Detector

`CombatHighlightDetector` turns trusted match-server elimination events into public highlight candidates. It is deliberately separate from client gameplay APIs and must only be called by the authenticated match-event gateway.

## Event contract

The signed event contains exactly: `match_id`, `sequence`, `captured_at`, `event_type` (`elimination`), `killer_public_id`, `victim_public_id`, `killer_team`, `victim_team`, and `victim_team_alive_after` (0–4). Sign canonical JSON with `sign_match_event(event, secret)`; the shared secret must contain at least 32 bytes.

## Detection

- Emits an ordinary elimination candidate.
- Detects double/triple eliminations within a rolling 20-second window.
- Detects a squad elimination when the authoritative remaining-player count reaches zero.
- Enforces ordered per-match event sequence and an 8-second per-label/actor cooldown.
- Returns the existing broadcast `highlight` payload shape, ready for the broadcast service's normal HMAC signing and control-room publication gate.

No coordinates, hidden opponents, inventory, private identifiers, or client-supplied event claims are accepted. This in-memory detector must be recreated per match-service process; production deployments should persist sequence and rolling-window state in the trusted event store before enabling multi-instance processing.
