# Spectator & Replay Godot Client Contract (v2.43)

The Godot viewer expects the authenticated/public gateway to expose these read-only routes:

- `GET /v1/spectator/matches/{match_id}/feed?after_sequence={n}&limit=50`
- `GET /v1/spectator/matches/{match_id}/replay?after_sequence={n}&limit=250`

Response fields consumed by the client:

- Feed: `{match_id, status, delay_seconds, batches, next_sequence}`
- Replay: `{match_id, completed_at, final_sequence, final_hash, batches, next_sequence}`
- Each batch: `{sequence, captured_at, events, hash}`
- Events should expose only safe public fields, preferably `{type, public_text}`. Never send hidden enemy positions, unrevealed loot, anti-cheat internals, account tokens, private party data, or personal information.

The gateway must enforce tournament visibility, spectator permissions, rate limits, HTTPS, privacy filtering, and the configured live delay. The client deliberately does not receive or store match-server HMAC secrets. Replay availability is controlled by the server and is expected only after trusted finalization.

This client currently renders a safe public event timeline and supports pause/resume plus 0.5x/1x/2x playback. It does not yet reconstruct 3D player transforms or provide a free camera; those require a versioned public replay event schema containing approved transforms and a dedicated replay-world scene.

## Optional 3D public replay snapshots (v2.44)

A batch may additionally contain `public_actors`, an array of spectator-approved transform records:

```json
{
  "actor_id": "match-scoped-pseudonymous-id",
  "label": "Player 1",
  "position": [12.5, 0.0, -8.25],
  "yaw_degrees": 90.0
}
```

Rules for the gateway/replay producer:

- `actor_id` must be a match-scoped pseudonymous identifier, never an account ID, email, or platform identifier.
- Include only actors explicitly permitted by the match's spectator visibility policy. Never include hidden enemies, unrevealed positions, or anti-cheat data.
- Live batches must already satisfy the server-enforced spectator delay. The client cannot enforce or reduce that delay.
- Positions are display-only replay transforms, not authoritative gameplay state. The server remains authoritative for movement, hits, damage, and outcomes.
- Omit `public_actors` when no transform snapshot is available. An explicitly present empty array clears previously displayed actor proxies.
- The client caps each snapshot at 64 actors and rejects malformed/non-finite/out-of-bounds coordinates.

The v2.44 client adds a lightweight 3D replay stage with follow-next-actor and free-orbit camera modes. If a batch contains only the existing public event timeline, the timeline remains usable and the 3D stage stays empty.


## Public camera-director metadata (v2.45)

A public actor snapshot MAY include `spectator_priority` as a numeric value from 0 to 100. It is a presentation hint only, computed and emitted by the trusted match gateway. The client clamps the value and may use it to select a public camera focus or compose a cinematic two-actor frame. It MUST NOT encode hidden-enemy positions, private combat state, unrevealed loot, or any information unavailable to the delayed spectator audience. Missing or invalid values are treated as zero.

The client minimap is derived exclusively from the same `public_actors` array and is a coarse visual overview, not a tactical live-match map. It MUST never be populated from gameplay replication or hidden actor data.


## Mobile bandwidth and rendering profile (v2.46)

- The client may request a smaller feed page using `limit` (data-saver profile: 10; balanced profile: 30). The gateway MUST clamp the requested limit to its own safe maximum (no more than 50 for the documented feed route) and apply normal per-account/IP rate limits.
- The client adaptively polls between 1.5 and 8 seconds in balanced mode: active feeds shorten the next interval, quiet feeds back off. Data-saver mode enforces at least a 5-second interval and requests smaller pages. This is a client efficiency hint, not a change to the server-enforced spectator delay.
- Live batches are rendered as they arrive and are not retained in the replay queue. Only completed-match replay batches are buffered for playback. This prevents unbounded live-session memory growth.
- The 3D replay world supports a balanced update profile and a data-saver profile that caps camera interpolation processing at 24 updates per second. The public actor cap and visibility filtering remain unchanged.
- `SubViewport` uses `UPDATE_WHEN_VISIBLE`; clients should avoid keeping the spectator scene active while it is not displayed.

## Spectator camera presets (client-side)

The replay viewer exposes `follow`, `free`, `overhead`, `broadcast`, and `cinematic` camera presets. Presets operate only on actors present in the latest server-approved `public_actors` snapshot. `set_follow_actor(actor_id)` rejects identifiers that are not in that snapshot. Camera zoom is clamped to a bounded range; mouse wheel and on-screen controls adjust zoom. Free-camera drag rotates the spectator view and does not send gameplay input to the match server. These controls are presentation-only and never grant access to hidden opponents or authoritative match state.
