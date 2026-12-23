import tempfile
import unittest
from pathlib import Path
from backend.fleet.global_server_failover import GlobalServerFailover


class GlobalServerFailoverTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.now = [1000.0]
        self.service = GlobalServerFailover(Path(self.tmp.name) / "failover.db",
            failure_threshold=3, cooldown_seconds=30, clock=lambda: self.now[0])
        self.match = {"match_id": "match-123", "region": "eu-west", "server_id": "srv-eu-1", "state": "running"}
        self.targets = [
            {"region": "us-east", "server_id": "srv-us-1", "healthy": True, "available_slots": 20, "latency_ms": 120},
            {"region": "ap-south", "server_id": "srv-ap-1", "healthy": True, "available_slots": 30, "latency_ms": 180},
            {"region": "eu-west", "server_id": "srv-eu-2", "healthy": True, "available_slots": 50, "latency_ms": 5},
        ]
        self.calls = []
        self.recover = lambda m, t: self.calls.append((m, t)) or {"recovered": True, "fencing_token": "fence-123"}

    def tearDown(self): self.tmp.cleanup()

    def tick(self, healthy=False, targets=None, adapter=None):
        return self.service.tick([self.match], lambda _: healthy,
            lambda _: self.targets if targets is None else targets, adapter or self.recover)

    def test_waits_for_consecutive_confirmed_failures(self):
        self.assertEqual(self.tick()["results"][0]["status"], "suspect")
        self.assertEqual(self.tick()["results"][0]["status"], "suspect")
        self.assertEqual(self.tick()["results"][0]["status"], "failed_over")
        self.assertEqual(len(self.calls), 1)

    def test_healthy_probe_resets_failure_counter(self):
        self.tick(); self.tick()
        result = self.tick(healthy=True)
        self.assertEqual(result["results"][0]["status"], "healthy")
        self.assertEqual(self.service.snapshot()["matches"][0]["consecutive_failures"], 0)

    def test_unknown_probe_does_not_count_as_failure(self):
        result = self.service.tick([self.match], lambda _: (_ for _ in ()).throw(TimeoutError()),
            lambda _: self.targets, self.recover)
        self.assertEqual(result["results"][0]["status"], "unknown")
        self.assertEqual(self.service.snapshot()["tracked_matches"], 0)

    def test_selects_lowest_latency_eligible_other_region(self):
        self.tick(); self.tick(); result = self.tick()
        self.assertEqual(result["results"][0]["target_region"], "us-east")

    def test_no_target_blocks_failover(self):
        self.tick(targets=[]); self.tick(targets=[]); result = self.tick(targets=[])
        self.assertEqual(result["results"][0]["status"], "blocked")
        self.assertEqual(self.calls, [])

    def test_failed_restore_is_retryable_after_cooldown(self):
        fail = lambda *_: False
        self.tick(adapter=fail); self.tick(adapter=fail)
        self.assertEqual(self.tick(adapter=fail)["results"][0]["status"], "retryable_failure")
        self.assertEqual(self.tick(adapter=self.recover)["results"][0]["status"], "cooldown")
        self.now[0] += 31
        self.assertEqual(self.tick(adapter=self.recover)["results"][0]["status"], "failed_over")

    def test_rejects_unfenced_restore_confirmation(self):
        self.tick(adapter=lambda *_: False); self.tick(adapter=lambda *_: False)
        result = self.tick(adapter=lambda *_: {"recovered": True})
        self.assertEqual(result["results"][0]["status"], "retryable_failure")

    def test_inactive_matches_are_ignored(self):
        match = dict(self.match, state="finished")
        result = self.service.tick([match], lambda _: False, lambda _: self.targets, self.recover)
        self.assertEqual(result["processed_matches"], 0)

    def test_arbitrary_number_of_matches(self):
        matches = [dict(self.match, match_id=f"match-{i}") for i in range(25)]
        result = self.service.tick(matches, lambda _: True, lambda _: self.targets, self.recover)
        self.assertEqual(result["processed_matches"], 25)

    def test_database_state_survives_restart(self):
        self.tick(); self.tick()
        reopened = GlobalServerFailover(Path(self.tmp.name) / "failover.db", failure_threshold=3,
                                        cooldown_seconds=30, clock=lambda: self.now[0])
        result = reopened.tick([self.match], lambda _: False, lambda _: self.targets, self.recover)
        self.assertEqual(result["results"][0]["status"], "failed_over")

    def test_cooldown_prevents_repeated_failover_attempts(self):
        self.tick(adapter=lambda *_: False); self.tick(adapter=lambda *_: False)
        self.tick(adapter=lambda *_: False)
        result = self.tick(adapter=self.recover)
        self.assertEqual(result["results"][0]["status"], "cooldown")
        self.assertEqual(len(self.calls), 0)

if __name__ == "__main__": unittest.main()
