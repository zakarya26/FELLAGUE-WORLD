import tempfile
import unittest
from pathlib import Path
from backend.fleet.network_performance_intelligence import NetworkPerformanceIntelligence


class NetworkPerformanceIntelligenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.now = [1000.0]
        self.monitor = NetworkPerformanceIntelligence(Path(self.tmp.name) / "network.db",
            window_seconds=180, freshness_seconds=60, minimum_samples=3,
            clock=lambda: self.now[0])

    def tearDown(self): self.tmp.cleanup()

    def add(self, sid, server="srv-a", region="region-a", rtt=40, loss=0, jitter=5, at=None):
        return self.monitor.ingest(sample_id=sid, region=region, server_id=server,
            rtt_ms=rtt, packet_loss_percent=loss, jitter_ms=jitter, sampled_at=at)

    def seed(self, server, region, rtt):
        for i in range(3): self.add(f"{server}-{i}", server, region, rtt+i)

    def test_ingest_and_aggregate_good_quality(self):
        self.seed("srv-a", "region-a", 40)
        item = self.monitor.snapshot()["servers"][0]
        self.assertEqual(item["quality"], "good")
        self.assertEqual(item["sample_count"], 3)

    def test_duplicate_sample_is_idempotent(self):
        self.add("same"); self.assertEqual(self.add("same")["result"], "duplicate_ignored")
        self.assertEqual(self.monitor.snapshot()["server_count"], 1)

    def test_rejects_non_finite_and_out_of_range_metrics(self):
        self.assertEqual(self.add("nan", rtt=float("nan"))["status"], 400)
        self.assertEqual(self.add("loss", loss=101)["status"], 400)
        self.assertEqual(self.add("jitter", jitter=-1)["status"], 400)

    def test_rejects_future_and_stale_timestamps(self):
        self.assertEqual(self.add("future", at=1006)["status"], 400)
        self.assertEqual(self.add("old", at=700)["status"], 400)

    def test_minimum_sample_count_required(self):
        self.add("one"); self.add("two")
        self.assertEqual(self.monitor.snapshot()["servers"][0]["status"], "insufficient_data")

    def test_stale_samples_not_used(self):
        self.seed("srv-a", "region-a", 30)
        self.now[0] += 61
        self.assertEqual(self.monitor.snapshot()["servers"][0]["status"], "insufficient_data")

    def test_poor_quality_detected_from_loss_jitter_or_tail_latency(self):
        for i in range(3): self.add(f"poor-{i}", rtt=300, loss=6, jitter=120)
        self.assertEqual(self.monitor.snapshot()["servers"][0]["quality"], "poor")

    def test_recommendation_uses_measured_quality_and_capacity(self):
        self.seed("slow", "region-a", 100)
        self.seed("fast", "region-b", 35)
        result = self.monitor.recommend_server([
            {"region": "region-a", "server_id": "slow", "healthy": True, "available_slots": 5},
            {"region": "region-b", "server_id": "fast", "healthy": True, "available_slots": 2},
        ])
        self.assertEqual(result["selected_server"], "fast")
        self.assertTrue(result["advisory_only"])

    def test_unhealthy_or_full_servers_excluded(self):
        self.seed("srv-a", "region-a", 30)
        result = self.monitor.recommend_server([
            {"region": "region-a", "server_id": "srv-a", "healthy": False, "available_slots": 5},
            {"region": "region-a", "server_id": "srv-a", "healthy": True, "available_slots": 0},
        ])
        self.assertIsNone(result["selected_server"])

    def test_persists_across_instances(self):
        self.seed("srv-a", "region-a", 40)
        other = NetworkPerformanceIntelligence(Path(self.tmp.name) / "network.db",
            window_seconds=180, freshness_seconds=60, minimum_samples=3, clock=lambda: self.now[0])
        self.assertEqual(other.snapshot()["server_count"], 1)

    def test_dynamic_regions_are_not_hardcoded(self):
        self.seed("srv-x", "arbitrary-region-x", 40)
        self.seed("srv-y", "arbitrary-region-y", 50)
        self.assertEqual(self.monitor.snapshot()["region_count"], 2)


if __name__ == "__main__": unittest.main()
