# Test report — v1.65

- Network autoload configured in project.godot: PASS (static inspection)
- Dedicated ENet server entrypoint and configurable UDP port: PASS (static inspection)
- 60-peer server capacity: PASS (static inspection)
- Server-side human peer tracking: PASS (static inspection)
- Server-side bot slot calculation (60 - connected humans): PASS (static inspection)
- 25-second queue timeout and full-room immediate allocation: PASS (static inspection)
- Lobby server address and connect/status UI: PASS (static inspection)
- Godot 4.8 parse/import test: NOT RUN (Godot executable unavailable)
- Two-device ENet connection test: NOT RUN
- Authoritative in-match actor replication/combat: NOT IMPLEMENTED in this milestone
- Public server deployment: NOT DONE (requires hosting account, public endpoint, and UDP access)
