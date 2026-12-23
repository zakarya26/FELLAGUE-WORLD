# FELLAGUE WORLD — Initial Technical Risk Audit

**Baseline:** `v3.07.1_TEST_IMPORT_PATH_FIX`  
**Audit build:** `v3.07.2_RISK_AUDIT_AND_STATIC_FIX`  
**Audit date:** 2026-12-23  
**Scope inspected:** 788 packaged files; 173 Python files; 60 GDScript files; 32 Godot scenes; 800 collected backend tests.

## Executive assessment

The repository has meaningful safeguards already: server-side account verification, signed expiring account tokens, server-side match-result calculation, allow-listed fleet administration, bounded vehicle input/snapshot structures, and extensive contract tests. The current package is **not yet production-certified**. Python tests pass, but the project has not been parsed or run by Godot 4.8 in this environment, and there is no demonstrated dedicated-server/two-client/load-test result in this audit.

The audit found two high-priority gameplay/backend risks requiring engineering work, several production-operational risks, and one static-check issue. The static-check issue was fixed in this audit package. The other findings are recorded as open; they have not been silently treated as solved.

## Findings — ordered by risk

### R1 — Client-reported player position remains the movement input to authoritative state
- **Severity:** High (P1, anti-cheat / competitive integrity)
- **Evidence:** `systems/network/network_session.gd`, `_rpc_submit_state()`.
- **Observation:** The server validates finite values, world bounds, packet frequency, sequence progression, and clamps displacement/vertical movement. However, it still derives the accepted position from the client-submitted target and rate-limits it rather than simulating movement from server-validated inputs against authoritative collision, terrain, movement modes, and movement abilities.
- **Impact:** A modified client may be able to move continuously at the permitted speed cap through obstacles or exploit movement-state transitions while remaining inside the envelope.
- **Required action:** Move toward server-authoritative movement simulation (or a rigorously validated movement model); validate collision/terrain and allowed movement modes; add server-side speed/acceleration/airtime/teleport anomaly detection; add adversarial tests for wall clipping, vertical movement, parachute/fall states, and repeated maximum-rate movement.
- **Status:** Open — do not describe this as fully cheat-proof.

### R2 — Cloud provisioning idempotency does not bind a request key to the full specification
- **Severity:** High (P1, infrastructure correctness / cost control)
- **Evidence:** `backend/fleet/cloud_provider.py`, `CloudProvisioner.provision()`.
- **Observation:** A repeated request ID is treated as an idempotent replay when the region matches. The persisted request row does not store or compare a digest of the complete validated server specification.
- **Impact:** Reusing the same request ID in the same region with a different server class, image, capacity, or resource specification can return the earlier instance as though the new request had been honored. This can produce wrong-capacity servers and confusing provisioning state.
- **Required action:** Persist a canonical hash of every validated specification field and reject any replay whose hash differs. Add tests covering same-key/same-spec replay and same-key/different-spec conflicts.
- **Status:** Open.

### R3 — Authentication rate limiting is process-local and proxy-address sensitive
- **Severity:** High (P1, account abuse / availability)
- **Evidence:** `backend/auth/auth_server.py`, `AuthHandler._limited()` and `main()`.
- **Observation:** The limiter stores timestamps in an in-memory dictionary on each process and keys requests by `self.client_address[0]`. It is not shared between workers or regional instances. Behind a reverse proxy, the address may be the proxy address unless deployment topology explicitly preserves and safely resolves client IPs.
- **Impact:** Distributed or multi-instance deployments can multiply the effective request allowance. Conversely, many legitimate users behind one proxy/NAT can share a limit and be blocked together.
- **Required action:** Use a shared rate-limit store or edge gateway policy; define trusted-proxy handling explicitly; add account/credential-based throttling and abuse telemetry; test multi-instance and NAT scenarios. Never trust arbitrary forwarded-IP headers from untrusted clients.
- **Status:** Open.

### R4 — Godot runtime and multiplayer behavior are not yet validated
- **Severity:** High (P1, release readiness)
- **Evidence:** `project.godot` declares Godot 4.8; no Godot executable was available during this audit.
- **Observation:** Python contract tests cannot validate GDScript parsing, autoload initialization order, scene/resource references, physics behavior, RPC compatibility, dedicated-server startup, or real client replication.
- **Impact:** A green Python suite can coexist with startup failures, script parse errors, scene loading failures, physics divergence, or runtime RPC faults.
- **Required action:** Run headless editor/import and project startup on the exact Godot 4.8 build; then run a dedicated server plus at least two clients, followed by packet-loss/latency and soak tests. Preserve logs and test environment details as release evidence.
- **Status:** Open — runtime sign-off unavailable.

### R5 — Fleet administration relies on a single bearer secret and deployment-layer transport security
- **Severity:** Medium–High (P1/P2 depending on exposure)
- **Evidence:** `backend/fleet/fleet_admin_api.py`, `FleetAdminService` and `build_server()`.
- **Observation:** The API uses one shared bearer token and a caller-supplied admin ID; the module's own HTTP server does not terminate TLS. The module documentation expects an HTTPS reverse proxy, but the repository cannot prove that the production proxy, network ACLs, token rotation, and operator identity controls are deployed correctly.
- **Impact:** A leaked shared token can authorize all allow-listed fleet actions; a misconfigured deployment can expose privileged endpoints over an untrusted network.
- **Required action:** Keep the service on a private interface/network; enforce TLS at a trusted proxy; use per-operator credentials or a stronger identity provider with roles, rotation and revocation; rate-limit actions; audit authentication failures and bind the admin ID to the authenticated principal rather than trusting a header.
- **Status:** Open pending deployment controls.

### R6 — Thread-per-request HTTP services need production resource and timeout controls
- **Severity:** Medium (P2, availability)
- **Evidence:** `backend/auth/auth_server.py` and `backend/fleet/fleet_admin_api.py` use `ThreadingHTTPServer`.
- **Observation:** The inspected handlers bound request-body sizes, but the service-level design does not demonstrate bounded worker concurrency, request read timeouts, graceful shutdown, or overload shedding.
- **Impact:** Slow clients or request bursts may consume threads and file descriptors and degrade account or admin service availability.
- **Required action:** Put a hardened reverse proxy/API gateway in front; configure connection/read/body timeouts and concurrency limits; add graceful shutdown and load/slow-client tests. Consider a production-grade ASGI/WSGI server where appropriate.
- **Status:** Open.

### R7 — Vehicle prediction is presentation-oriented and requires Godot physics verification
- **Severity:** Medium (P2, gameplay feel / consistency)
- **Evidence:** `systems/network/vehicle_network_replication.gd`, `_predict_local_driver_input()` and `_apply_predicted_vehicle_input()`.
- **Observation:** Local prediction applies a simplified transform/speed approximation and explicitly skips native `VehicleBody3D` prediction. This is not equivalent to replaying the same authoritative vehicle physics simulation.
- **Impact:** Differences in collision, slopes, suspension, wheel contact and braking may cause visible corrections or diverging vehicle state, especially on mobile hardware and under latency.
- **Required action:** Validate each supported vehicle body type in Godot; define the exact prediction support matrix; reconcile using authoritative physics state and acknowledged input history; test collisions, slopes, rollover, packet loss and varying frame rates. Do not claim deterministic cross-device physics without evidence.
- **Status:** Open pending runtime tests.

## Fixed during this audit

### F1 — GDScript indentation static-check failure
- **File:** `systems/combat/environment/surface_impact_visuals.gd`
- **Change:** Converted space-based indentation to the repository's tab indentation convention.
- **Before:** `tools/static_check.py` reported 425 passed / 1 failed.
- **After:** `tools/static_check.py` reports **426 passed / 0 failed**.
- **Status:** Fixed and rechecked.

## Validation results

| Check | Result | Interpretation |
|---|---:|---|
| Pytest collection | 800 collected | All tests discover successfully; prior five `backend` import errors are not present. |
| Full Python test suite | **800 passed** | Completed in 33.81 seconds in this environment. |
| Repository static checker | **426 passed, 0 failed** | One indentation issue fixed in this audit package. |
| Godot 4.8 headless parse/import | Not run | Godot executable unavailable. |
| Dedicated server + two real clients | Not run | Requires Godot runtime and multiplayer test environment. |
| WAN latency / packet loss / soak / load | Not run | No live infrastructure or test harness evidence in this audit. |

## Audit coverage and remaining work

The repository contains substantial systems for accounts/authentication, fleet orchestration, matchmaking, match persistence/recovery, combat, inventory/progression, spectators/broadcast, vehicles, world/regions, and mobile controls. This first pass inspected representative high-impact paths and repository-wide test/static-check signals; it is **not a line-by-line security certification of every one of the 788 files**.

Continue the audit in this order:
1. Authentication, identity federation, session lifecycle, admin APIs, secrets and account-data privacy.
2. Matchmaking, global region discovery, fleet provisioning, failover, persistence and disaster recovery.
3. Authoritative movement, weapons, hit registration, damage, loot, inventory, elimination and result submission.
4. Vehicle physics, replication, collision, damage, recovery and late-join state.
5. All 25 world regions, spawn/drop fairness, collision/navigation, zone behavior and mobile performance.
6. Spectator/replay/broadcast, anti-abuse, telemetry, operations, backups and deployment readiness.

Each finding must be closed with a code change, a regression test, and runtime evidence where the behavior depends on Godot or live networking. Feature expansion should not outrun closure of P1 risks.
