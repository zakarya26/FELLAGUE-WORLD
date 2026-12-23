# TESTING STATUS — v1.20

| Check | Status |
|---|---|
| Static project check (`tools/static_check.py`) | **Executed: 202 passed, 0 failed** |
| Python tool compilation | **Executed: passed** |
| Four facility GLBs | **Executed: parsed successfully; 7–8 merged material meshes each** |
| Offline world concept preview | **Executed: passed** (not an in-engine screenshot) |
| Historical reorganisation proof | **Executed: 47 passed, 0 failed**; intentional cumulative edits are hash-pinned in `documentation/reorg/approved_evolution_v1_21.json` |
| ZIP integrity | **Executed: archive test and extracted-project checks passed** |
| Godot 4.8 executable availability | **Not available** (`godot` not found) |
| Godot resource import and GDScript parsing | **Not run** |
| Godot scene, terrain, physics, animation, and controls tests | **Not run** |
| Exact in-engine facility/terrain collision overlap | **Not verified** |
| LOD transitions and visible streaming seams | **Not verified in Godot** |
| Android frame-time, memory, thermal, and long-session stability | **Not run** |

v1.20 adds a loading gate: the match does not start until all 25 persistent POIs have been built and the central LOD0 terrain chunk has a collider. This prevents the match from beginning while POI buildings are still appearing. Terrain chunks continue to stream under a per-frame work budget after the match starts. The exported ZIP was tested with `unzip -t`, extracted to a clean directory, and passed the 202-check static suite plus the 47-check reorganisation audit. This is a code-level readiness design, not proof of glitch-free Android performance. Run `bash tests/run_godot_validation.sh` with Godot 4.8 installed and profile on the target phone before marking runtime/device checks complete.

## v1.85 Network Resilience — 2026-12-22

| Check | Status |
|---|---|
| Backend unit suite | **Executed: 35 passed, 0 failed** |
| Static project check | **Executed: 340 passed, 0 failed** |
| Python compilation | **Executed: passed** |
| Fleet and region JSON parsing | **Executed: passed** |
| ZIP integrity | **Executed: passed** |
| Godot 4.8 executable | **Not available** (`godot` not found) |
| GDScript parser/import/runtime | **Not run** |
| ENet quality probes on real devices | **Not run** |
| 45-second reconnect during live combat | **Not run** |
| Android/PC regional production test | **Not run** |

The v1.85 reconnect snapshot is process-local and volatile. It preserves a disconnected living human's server-owned state only while the original dedicated-server process remains alive. A process crash still loses world/combat state. RTT, jitter, and missed-probe percentage are client-side estimates and are not yet aggregated in the fleet dashboard.


## v1.86 Durable Fleet State — 2026-12-22

| Check | Status |
|---|---|
| Backend unit suite | **Executed: 37 passed, 0 failed** |
| Static project check | **Executed: 340 passed, 0 failed** |
| Python compilation | **Executed: passed** |
| Durable supervisor restart and interrupted-state test | **Executed: passed** |
| Corrupt state-file startup safety | **Executed: passed** |
| SHA-256 event journal chain verification | **Executed: passed** |
| ZIP integrity | Pending final archive validation |
| Godot 4.8 parser/import/runtime | **Not run** — executable unavailable |
| Live Godot battle snapshot/restore | **Not implemented** |
| Dedicated-server process crash battle recovery | **Not run / not supported** |
| MENA/Europe production deployment | **Not run** |

Existing auth tests continue to emit SQLite `ResourceWarning` messages for unclosed connections; all 37 tests pass, but this remains a cleanup item. v1.86 persists fleet control-plane metadata only, not the active Godot world or combat state.
