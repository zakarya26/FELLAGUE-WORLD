import unittest
from backend.fleet.live_match_infrastructure import LiveMatchInfrastructureCoordinator

class Health:
    def __init__(self, rows): self.rows = rows
    def snapshot(self): return self.rows

class Recovery:
    def __init__(self): self.calls = 0
    def evaluate(self): self.calls += 1; return {"dispatched": 1, "skipped": 0, "errors": []}

class LiveMatchInfrastructureTests(unittest.TestCase):
    def test_dynamic_regions_and_ready_capacity(self):
        health = Health([
            {"server_id":"a", "region":"region-a", "status":"healthy", "active_matches":2, "active_players":20},
            {"server_id":"b", "region":"region-b", "status":"stale", "active_matches":1, "active_players":10},
            {"server_id":"c", "region":"region-c", "status":"healthy", "active_matches":10, "active_players":50},
        ])
        result = LiveMatchInfrastructureCoordinator(health, max_matches_per_server=10).snapshot()
        self.assertEqual(result["region_count"], 3)
        self.assertEqual(result["ready_server_count"], 1)
        states = {r["region"]: r["accepting_new_matches"] for r in result["regions"]}
        self.assertEqual(states, {"region-a": True, "region-b": False, "region-c": False})
    def test_no_healthy_capacity(self):
        result = LiveMatchInfrastructureCoordinator(Health([
            {"server_id":"a", "region":"x", "status":"overloaded", "active_matches":1, "active_players":1}
        ])).snapshot()
        self.assertEqual(result["status"], "no_healthy_capacity")
    def test_missing_recovery_adapter_is_safe(self):
        result = LiveMatchInfrastructureCoordinator(Health([])).run_recovery_cycle()
        self.assertEqual(result["errors"][0]["error"], "recovery_adapter_unavailable")
    def test_recovery_cycle_delegates_to_adapter(self):
        recovery = Recovery()
        result = LiveMatchInfrastructureCoordinator(Health([]), auto_recovery=recovery).run_recovery_cycle()
        self.assertEqual(result["dispatched"], 1)
        self.assertEqual(recovery.calls, 1)

if __name__ == "__main__": unittest.main()
