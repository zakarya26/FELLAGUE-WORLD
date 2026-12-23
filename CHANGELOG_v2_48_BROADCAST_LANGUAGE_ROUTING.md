# FELLAGUE WORLD v2.48 — Broadcast Language Routing

## Delivered
- Added an optional server-side language filter for public commentary (`ar`, `en`, `fr`, `es`).
- Kept scoreboard, highlight, and match-status events visible regardless of selected commentary language.
- Ensured pagination advances over filtered-out commentary to avoid cursor stalls and repeated polling.
- Added a language selector to the Godot spectator broadcast overlay, including an all-languages option.
- Preserved server-enforced spectator delay, HMAC-authenticated writes, and the existing allow-list of public broadcast fields.

## Integration boundary
The repository still requires production gateway route wiring, authentication/rate limiting, TLS, secret rotation, and live multi-region deployment. Godot 4.8 editor/runtime and Android device testing must be performed in the target environment.
