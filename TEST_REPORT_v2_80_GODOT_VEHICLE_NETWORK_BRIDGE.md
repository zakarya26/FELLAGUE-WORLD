# Test report — v2.80

Automated contract coverage verifies that the vehicle replication bridge is registered in the Godot project, uses server-authoritative RPC boundaries, validates driver/replay rules, and releases occupants on peer disconnect.

Run:

```bash
pytest -q tests/backend/test_vehicle_godot_bridge_v280_contract.py tests/backend/test_vehicle_replication_v279.py tests/backend/test_vehicle_runtime_v278.py tests/backend/test_vehicle_operation_v277.py tests/backend/test_vehicle_damage_v276.py
```

Godot 4.8 editor/headless execution and real multi-client ENet soak tests were not available in this environment; no claim is made that those tests passed.
