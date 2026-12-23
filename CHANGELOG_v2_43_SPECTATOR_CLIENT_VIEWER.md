# v2.43 — Spectator Client Viewer

- Added a Godot 4.8 Control scene for viewing the server-delayed public match feed.
- Added completed-match replay timeline loading with pause/resume and 0.5x, 1x and 2x playback.
- Added sequence tracking, bounded visible event output and explicit HTTP/API error states.
- Added a client/gateway contract documenting expected read-only routes and strict public-event privacy filtering.

Limitations: the viewer renders public event text only. 3D follow cameras, player-transform reconstruction, replay scrubbing and live production gateway routes remain future integration work. No Godot editor/runtime or live server test was available in this build environment.
