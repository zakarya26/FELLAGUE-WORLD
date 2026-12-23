# Latest update: v3.07.8 — Combat-to-Progression Winner Integrity

See `CHANGELOG_v3_07_8_COMBAT_PROGRESSION_WINNER_INTEGRITY.md` and `TEST_REPORT_v3_07_8_COMBAT_PROGRESSION_WINNER_INTEGRITY.md`.

# Latest update: v2.84 — Vehicle Destruction & Passenger Survival

See `CHANGELOG_v2_84_VEHICLE_DESTRUCTION_PASSENGER_SURVIVAL.md` and `TEST_REPORT_v2_84_VEHICLE_DESTRUCTION_PASSENGER_SURVIVAL.md`.

# Latest update: v2.71 — Advanced Hit Registration & Lag Compensation

See `CHANGELOG_v2_71_ADVANCED_HIT_REGISTRATION_LAG_COMPENSATION.md` and `TEST_REPORT_v2_71_ADVANCED_HIT_REGISTRATION_LAG_COMPENSATION.md`.


# Previous update: v1.86 — Durable Fleet State & Recovery Audit

See `CHANGELOG_v1_86_DURABLE_FLEET_STATE.md` and `TEST_REPORT_v1_86_DURABLE_FLEET_STATE.md`.

See `CHANGELOG_v1_85_NETWORK_RESILIENCE.md` and `TEST_REPORT_v1_85_NETWORK_RESILIENCE.md`.

# FELLAGUE WORLD — Current Release Notes

## v1.40 — Polar Visual Stability & Ambient Motion
- Locked the sky and fog to a cool Antarctic palette and disabled global colour grading so authored terrain/material colours are not globally re-tinted.
- Added a lightweight, quality-scaled layer of unshaded white clouds with smooth horizontal drift that runs independently of player movement and camera rotation.
- Improved low/medium-quality fighter ground shadows: shadows are projected onto sampled terrain height, track the fighter in world space, and soften/fade as jump altitude increases.
- Kept existing terrain streaming, LOD, collision, region construction, gameplay and mobile/PC quality tiers intact.
- Validation status: static checks updated for the new visual systems; Godot 4.8 runtime and Android device testing are pending because the engine/device are not available in this environment.

## v1.29 — Validation Integrity & Cumulative Baseline
- Corrected the preservation audit to use a current, versioned approval manifest instead of stale v1.23 hashes.
- Pinned the cumulative approved source evolution through v1.29 and updated the README's test-report reference.
- No gameplay or visual systems were changed in this maintenance release.

## v1.28 — Bright Polar Colour Grade
- Adapted the reference's clear blue sky, vivid colour, readable contrast and bright daylight to the Antarctic palette.
- Refined snow, ice and rock albedo; reduced distance fog and excessive fine colour variation.
- Preserved existing world geometry, regional builds, weather, LOD and mobile quality settings.

## v1.24 — Full Regional Compound Build-out
- Extended the full facility-compound construction standard to the 20 previously underbuilt regions, while retaining their distinct Antarctic landforms and identities.
- Added two suitable imported facilities, three shelters, watch coverage, supply-yard props, defensive details, and facility access spurs per reinforced region.
- Reserved glacier wall and basin ice-wall footprints against later placement; split each POI into three construction slices for frame budgeting.

## v1.23 — Built Facility Compounds
- Added visible concrete foundations/aprons beneath major imported facilities.
- Added connected access-road geometry for all remaining region types while preserving specialized road layouts.

## v1.41 — Authored regional compounds
- Added 25 fixed-layout region scenes composed of real imported GLB models and integrated them into the persistent zone lifecycle.
- Preserved the existing gameplay POIs and terrain systems.
- Static validation: 238 passed, 0 failed. Godot runtime and Blender export were unavailable in this environment.


## v1.82 — Smart Matchmaking & Load Balancing
- Added account-token-authenticated matchmaking gateway with strict regional separation for MENA and Europe.
- Reserved human seats, distributed players across least-loaded accepting matches, and launched additional dedicated servers when a match reaches 60 reserved seats.
- Added optional host CPU-load and available-memory admission thresholds.
- Connected the Godot lobby to the regional matchmaking gateway; manual direct-connect remains a deployment fallback.

## v1.84 — Live Server Monitoring & Admin Control
- Added live regional fleet telemetry and operational counters.
- Added authenticated admin controls to pause/resume matchmaking, drain matches, and stop dedicated-server processes.
- Draining matches no longer receive new players; existing reservations can still reconnect.
- See `CHANGELOG_v1_84_LIVE_SERVER_MONITORING.md` and `documentation/LIVE_SERVER_MONITORING_v1_84.md`.


## v1.85 — Network Resilience
- Added client-side ENet RTT, jitter, and estimated packet-loss diagnostics.
- Added automatic reservation lookup and bounded reconnect attempts after connection failures.
- Added periodic authenticated reservation heartbeats.
- Added a 45-second in-memory live-match disconnect grace and same-process restoration of position, combat, inventory, and loadout for real players.
- Full match-state recovery after a dedicated process crash is not implemented. Godot 4.8 runtime and multi-device tests remain pending.
- See `CHANGELOG_v1_85_NETWORK_RESILIENCE.md` and `documentation/NETWORK_RESILIENCE_v1_85.md`.


## v1.86 — Durable Fleet State & Recovery Audit
- Added atomic durable snapshots for fleet supervisor metadata and a hash-chained append-only operational journal.
- Added authenticated recent-event inspection and journal integrity verification.
- On supervisor restart, previously active matches become `interrupted`; stale reservations are not restored and old processes are never assumed alive.
- This does not recover live Godot battle state after a dedicated-process crash.


## v1.87 — Fleet Journal Integrity Gate
- Validate the durable event journal against the snapshot sequence and hash head during supervisor startup.
- Fail closed: malformed, truncated, missing, or divergent journal state disables new matchmaking admission.
- Expose integrity status and failure reason through the authenticated fleet snapshot.
- Preserve interrupted-match and orphan-process safety behavior; no battle-state recovery is claimed.

## v2.39 — Global Clans Core
- Added persistent clan creation, unique tags, one-time expiring invitations, membership roles, and safe leave/leadership rules.
- Added a deterministic global clan leaderboard service.
- Clan wars, tournaments, cross-region score federation, and Godot UI integration remain future work.

## v2.40 — Global Clan Wars
- Added signed match-server result ingestion and global clan-war standings.
- Added leader-only challenge/accept/cancel and idempotent result accounting.

## v2.41 — Global Clan Tournaments
- Added registration and single-elimination tournament brackets for 2–128 clans.
- Added clan-leader registration, creator-controlled tournament start, deterministic seeding, first-round byes, bracket progression and champion recording.
- Added HMAC-authenticated match-server results, elimination tie rejection and external match-ID replay protection.
- Added bracket retrieval data and service contract documentation.
- HTTP route wiring, tournament UI, scheduling, spectator broadcasting and live global deployment remain pending.


## v2.42 — Spectator Replay Integrity
- Added signed, ordered, bounded spectator replay batches and delayed public-feed contracts.

## v2.43 — Spectator Client Viewer
- Added a Godot spectator viewer for delayed event feeds and completed-match replay playback.

## v2.44 — Spectator 3D Follow Camera
- Added a 3D replay stage with follow/free camera controls and server-approved public actor snapshots.

## v2.45 — Spectator Cinematic Director & Public Minimap
- Added automatic cinematic focus selection using optional server-authored public priority hints.
- Added a coarse minimap derived exclusively from approved public spectator actors.
- Added eight new contract tests; Godot runtime and Android validation remain pending.

## v2.47 — Global Esports Broadcast System
- Added a signed, delayed public broadcast feed for multilingual commentary, public scoreboards, highlights, and match status.
- Added hash-chain integrity checks and a spectator broadcast overlay independent from core playback.
- Production gateway and Godot/Android runtime validation remain pending.

## v2.48 — Broadcast Language Routing
- Added server-side commentary language filtering for Arabic, English, French, and Spanish while retaining language-neutral scoreboard/highlight/status events.
- Added a language selector to the Godot spectator broadcast overlay.
- Fixed filtered-page cursor progression so clients do not repeatedly fetch commentary in unselected languages.
- Godot 4.8 runtime, Android device, production gateway, and multi-region tests remain pending.

## v2.55 — Professional Instant Replay
- Added a bounded HMAC-authenticated instant replay clip index with pre-roll/post-roll windows.
- Clips wait for post-roll completion and publish only ordered authoritative batch references with a manifest hash.
- Added timestamp monotonicity, trigger-to-buffer matching, duplicate prevention, public-label allowlisting, and bounded per-match buffers.
- Video encoding/rendering and live gateway/Godot/Android integration remain pending validation.

## v2.65 — Cross-Region Disaster Recovery
- Added fail-closed remote checkpoint candidate validation across distinct regions, including match/server identity, schema, expiry, size, payload digest, and generation checks.
- Added deterministic newest-valid checkpoint selection and mandatory external fencing before authoritative restore.
- Added durable recovery audit/idempotency tracking, stale-generation rejection, and retryable adapter failures.
- Production multi-region transport, distributed fencing service, Godot 4.8/Android runtime integration, and fault-injection validation remain deployment tasks.

## v2.66 — Global Server Orchestration & Guarded Automatic Failover
- Added durable, threshold-based cross-region server failover orchestration with retry cooldowns and strict UNKNOWN health-probe handling.
- Selects healthy cross-region targets by latency and available capacity; refuses same-region or capacity-starved targets.
- Requires fenced restore confirmation and fails closed on incomplete global fleet snapshots.
- Automatic failover remains adapter-driven; production health probes, distributed fencing, replicated storage and live restore deployment are required.
- See `CHANGELOG_v2_66_GLOBAL_SERVER_ORCHESTRATION_FAILOVER.md` and `TEST_REPORT_v2_66_GLOBAL_SERVER_ORCHESTRATION_FAILOVER.md`.

## v2.75 — Advanced Explosions & Environmental Destruction
- Added a server-authoritative radial blast resolver for destructible environment props, with quadratic distance falloff and trusted server-physics cover attenuation.
- Added bounded radius/damage/target limits, full target validation before mutation, duplicate-target rejection, and per-explosion idempotency.
- Reuses v2.74 material resistance and durability rules; player/vehicle damage, physics impulses, debris rendering, and replication remain separate integration tasks.
- Godot 4.8 runtime, server raycasts, Android profiling, and live multiplayer validation remain pending.
- See `CHANGELOG_v2_75_ADVANCED_EXPLOSIONS_ENVIRONMENT_DESTRUCTION.md` and `TEST_REPORT_v2_75_ADVANCED_EXPLOSIONS_ENVIRONMENT_DESTRUCTION.md`.

## v2.76 — Advanced Vehicle Damage & Destruction
- Added server-authoritative component damage for vehicle body, engine, fuel tank, and individual wheels.
- Added component scaling, wreck-state rules, revision checks, replay protection, and validated snapshots.
- Requires trusted server physics confirmation; Godot physics, handling, persistence, visual damage, and live replication remain integration work.

## v2.78 — Authoritative Vehicle Runtime
- Added revision-aware server vehicle runtime policy with bounded movement inputs, damage-derived acceleration/traction/steering limits, wreck immobilization, and replay protection.
- Focused vehicle regression suite: 33 passed. Full suite timed out during execution; see `TEST_REPORT_v2_78_AUTHORITATIVE_VEHICLE_RUNTIME.md`.

## v2.79 — Vehicle Multiplayer Replication
- Added a transport-neutral authoritative replication service for vehicle driver input, passenger occupancy, and versioned state snapshots.
- Enforced exclusive seats, one vehicle per player, and driver-only control.
- Added replay-safe snapshot publication with monotonic server ticks.
- Godot 4.8 scene/physics and live socket transport integration remain separate follow-up work.

## v3.07.9 — Combat Damage & Statistics Integrity
- Count only effective health removed for damage statistics and assist contribution; overkill is excluded.
- Require strict JSON integer combat counters in regional match-result submissions; reject bool/float/string coercions.
- Preserve existing bounded metrics, hit/shot consistency, server authority, and idempotent result handling.
- Added regression tests and updated the match-result API contract.
- Validation: 49 focused tests + 6 subtests passed; static checks 426/426; integrity audit 309/309. Full 811-test run reached the final integration tests but did not exit before timeout, so no clean full-suite summary is claimed. Godot runtime and live multiplayer remain unverified.
