import unittest
from types import SimpleNamespace
from backend.fleet.global_fleet_orchestrator import GlobalFleetOrchestrator


class FakeSupervisor:
    def __init__(self, region, demand=False):
        self.region = region
        self.calls = []
        self.matches = {"match-123456789012": SimpleNamespace(region=region)}
        self.demand = demand
    def refresh(self): self.calls.append("refresh")
    def snapshot(self):
        return {"regions": {self.region: {"active_matches": 1, "reserved_human_players": 48,
            "capacity_planning": {"scale_up_recommended": self.demand}}},
            "matches": [{"match_id": "match-123456789012", "region": self.region,
                         "state": "running", "pid": 123, "environment": {"SECRET": "x"}}]}
    def allocate(self, region): self.calls.append(("allocate", region)); return 201, {"match_id": "new"}
    def pause(self, match_id): self.calls.append(("pause", match_id)); return True
    def resume(self, match_id): self.calls.append(("resume", match_id)); return True
    def drain(self, match_id): self.calls.append(("drain", match_id)); return True
    def restart(self, match_id): self.calls.append(("restart", match_id)); return True


class GlobalFleetOrchestratorTests(unittest.TestCase):
    def test_arbitrary_number_of_regions(self):
        supervisors = {f"region-{i}": FakeSupervisor(f"region-{i}") for i in range(12)}
        result = GlobalFleetOrchestrator(supervisors).tick()
        self.assertEqual(result["region_count"], 12)
        self.assertTrue(all("refresh" in s.calls for s in supervisors.values()))

    def test_scale_up_is_opt_in(self):
        sup = FakeSupervisor("north", True)
        GlobalFleetOrchestrator({"north": sup}).tick()
        self.assertNotIn(("allocate", "north"), sup.calls)

    def test_scale_up_when_enabled_and_recommended(self):
        sup = FakeSupervisor("north", True)
        result = GlobalFleetOrchestrator({"north": sup}, policy={"auto_scale_up_enabled": True}, clock=lambda: 1000).tick()
        self.assertIn(("allocate", "north"), sup.calls)
        self.assertTrue(result["scale_up_enabled"])
        self.assertFalse(result["scale_down_enabled"])

    def test_no_scale_down_or_cross_region_migration(self):
        result = GlobalFleetOrchestrator({"north": FakeSupervisor("north")}).snapshot()
        self.assertFalse(result["policy"]["scale_down_enabled"])
        self.assertFalse(result["policy"]["cross_region_migration"])

    def test_snapshot_redacts_process_environment(self):
        result = GlobalFleetOrchestrator({"north": FakeSupervisor("north")}).snapshot()
        self.assertNotIn("environment", result["matches"][0])

    def test_actions_require_exact_region_and_match(self):
        sup = FakeSupervisor("north")
        fleet = GlobalFleetOrchestrator({"north": sup})
        self.assertTrue(fleet.pause_server(region="north", server_id="match-123456789012"))
        self.assertFalse(fleet.pause_server(region="south", server_id="match-123456789012"))
        self.assertFalse(fleet.restart_server(region="north", server_id="unknown"))

    def test_admin_actions_delegate(self):
        sup = FakeSupervisor("north")
        fleet = GlobalFleetOrchestrator({"north": sup})
        self.assertTrue(fleet.resume_server(region="north", server_id="match-123456789012"))
        self.assertTrue(fleet.drain_server(region="north", server_id="match-123456789012"))
        self.assertTrue(fleet.restart_server(region="north", server_id="match-123456789012"))

    def test_run_failover_delegates_current_global_match_snapshot(self):
        class Controller:
            def tick(self, matches, health_probe, candidate_provider, failover_adapter):
                return {"processed_matches": len(matches), "results": []}
        fleet = GlobalFleetOrchestrator({"north": FakeSupervisor("north")})
        result = fleet.run_failover(Controller(), lambda _: True, lambda _: [], lambda *_: False)
        self.assertEqual(result["processed_matches"], 1)

    def test_run_failover_fails_closed_on_partial_fleet_snapshot(self):
        class BrokenSupervisor(FakeSupervisor):
            def snapshot(self): raise RuntimeError("unavailable")
        class Controller:
            def tick(self, *args): raise AssertionError("must not run with partial fleet state")
        fleet = GlobalFleetOrchestrator({"north": BrokenSupervisor("north")})
        result = fleet.run_failover(Controller(), lambda _: False, lambda _: [], lambda *_: False)
        self.assertEqual(result["error"], "fleet_snapshot_incomplete")

    def test_supervisor_map_required(self):
        with self.assertRaises(ValueError): GlobalFleetOrchestrator({})

    def test_invalid_supervisor_rejected(self):
        with self.assertRaises(ValueError): GlobalFleetOrchestrator({"north": object()})


if __name__ == "__main__": unittest.main()
