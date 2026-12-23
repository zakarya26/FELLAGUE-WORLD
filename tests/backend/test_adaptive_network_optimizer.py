import unittest
from backend.fleet.adaptive_network_optimizer import AdaptiveNetworkOptimizer


class AdaptiveNetworkOptimizerTests(unittest.TestCase):
    def test_starts_with_bounded_excellent_policy(self):
        result = AdaptiveNetworkOptimizer().current()
        self.assertEqual(result["snapshot_rate_hz"], 20)
        self.assertTrue(result["advisory_only"])

    def test_degradation_requires_consecutive_bad_samples(self):
        opt = AdaptiveNetworkOptimizer(degrade_after=2)
        self.assertFalse(opt.update(rtt_ms=280, packet_loss_percent=0, jitter_ms=5)["changed"])
        result = opt.update(rtt_ms=280, packet_loss_percent=0, jitter_ms=5)
        self.assertEqual(result["tier"], "constrained")
        self.assertEqual(result["snapshot_rate_hz"], 10)

    def test_bad_sample_streak_resets_on_good_sample(self):
        opt = AdaptiveNetworkOptimizer(degrade_after=2)
        opt.update(rtt_ms=280, packet_loss_percent=0, jitter_ms=5)
        opt.update(rtt_ms=40, packet_loss_percent=0, jitter_ms=5)
        self.assertEqual(opt.current()["tier"], "excellent")

    def test_recovery_requires_longer_streak_and_one_tier_at_a_time(self):
        opt = AdaptiveNetworkOptimizer(degrade_after=1, recover_after=2)
        opt.update(rtt_ms=280, packet_loss_percent=0, jitter_ms=5)
        opt.update(rtt_ms=40, packet_loss_percent=0, jitter_ms=5)
        result = opt.update(rtt_ms=40, packet_loss_percent=0, jitter_ms=5)
        self.assertEqual(result["tier"], "stable")

    def test_loss_and_jitter_trigger_degradation(self):
        opt = AdaptiveNetworkOptimizer(degrade_after=1)
        self.assertEqual(opt.update(rtt_ms=30, packet_loss_percent=6, jitter_ms=5)["tier"], "constrained")
        opt = AdaptiveNetworkOptimizer(degrade_after=1)
        self.assertEqual(opt.update(rtt_ms=30, packet_loss_percent=0, jitter_ms=70)["tier"], "stable")

    def test_invalid_and_non_finite_metrics_rejected(self):
        opt = AdaptiveNetworkOptimizer()
        for value in (float("nan"), float("inf"), -1, 5001, True, "bad"):
            with self.assertRaises(ValueError):
                opt.update(rtt_ms=value, packet_loss_percent=0, jitter_ms=0)

    def test_revision_increments_only_when_policy_changes(self):
        opt = AdaptiveNetworkOptimizer(degrade_after=1)
        self.assertEqual(opt.update(rtt_ms=300, packet_loss_percent=0, jitter_ms=0)["policy_revision"], 1)
        self.assertEqual(opt.update(rtt_ms=300, packet_loss_percent=0, jitter_ms=0)["policy_revision"], 1)

    def test_authoritative_combat_limits_never_change(self):
        opt = AdaptiveNetworkOptimizer(degrade_after=1)
        result = opt.update(rtt_ms=300, packet_loss_percent=0, jitter_ms=0)
        self.assertEqual(result["authority"], "server_authoritative_simulation_unchanged")
        self.assertNotIn("server_tick_rate_hz", result)
        self.assertNotIn("hit_validation_mode", result)

    def test_constructor_bounds(self):
        for kwargs in ({"degrade_after": 0}, {"recover_after": 21}, {"degrade_after": True}):
            with self.assertRaises(ValueError):
                AdaptiveNetworkOptimizer(**kwargs)


if __name__ == "__main__":
    unittest.main()
