# v2.47 — Global Esports Broadcast System

## Delivered
- Added an authenticated broadcast event service tied to registered spectator matches.
- Added allow-listed public event types: multilingual caster commentary, public team/player scoreboard rows, highlight labels, and round/status labels.
- Added HMAC-SHA256 verification for trusted server/gateway writes.
- Added strict payload schemas, bounded text/score/player counts, contiguous event sequencing, timestamp monotonicity, duplicate rejection, and a SHA-256 hash chain.
- Added a public feed with server-enforced spectator delay; completed matches can release their remaining public broadcast metadata.
- Added an optional Godot broadcast overlay to the spectator viewer, with independent polling so broadcast failures do not interrupt spectator playback.
- The overlay polls only while visible and renders plain text to avoid treating public commentary as BBCode markup.
- Added API gateway integration documentation and automated service/client contract tests.

## Security boundaries
- No actor coordinates, hidden state, private account identifiers, inventory, or client-authored match results are accepted by the broadcast service.
- The HMAC secret remains server-side. The client only reads the delayed public feed.
- The production HTTP route, gateway rate limits, TLS deployment, secret rotation, multi-region replication, and production load tests remain deployment work.

## Validation scope
Automated tests validate the Python service and source-level client contracts. Godot 4.8 parsing/scene execution, Android device rendering, and real global broadcast network tests have not been run in this environment.
