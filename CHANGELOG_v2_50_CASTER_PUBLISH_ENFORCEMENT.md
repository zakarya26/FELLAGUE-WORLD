# v2.50 — Caster control enforcement at publish boundary

- Connected the optional caster control-room service to the trusted broadcast publisher.
- When configured, commentary and highlight events are rejected if their respective control-room switch is disabled.
- Scoreboard and status events remain unaffected by commentary/highlight switches.
- Existing deployments remain backward compatible, but production gateways should always inject the control-room service.
- Added integration tests for disabled commentary, disabled highlights, and unaffected scoreboard publication.
