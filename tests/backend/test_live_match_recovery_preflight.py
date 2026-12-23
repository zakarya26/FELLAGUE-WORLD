import unittest
from backend.fleet.live_match_recovery_preflight import LiveMatchRecoveryPreflight

class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.guard = LiveMatchRecoveryPreflight(max_checkpoint_age_seconds=45, clock=lambda: 1000)
        self.kw = dict(match_id="m1", region="eu-west", source_server_id="s1",
            target={"server_id":"s2", "region":"eu-west", "status":"healthy", "available_player_capacity":80},
            checkpoint={"match_id":"m1", "server_id":"s1", "checkpoint_id":"cp1", "created_at":980, "complete":True},
            expected_players=60)
    def test_valid_recovery(self):
        self.assertEqual(self.guard.validate(**self.kw), (True, "ready"))
    def test_cross_region_is_rejected(self):
        self.kw["target"]["region"] = "ap-south"
        self.assertEqual(self.guard.validate(**self.kw)[1], "cross_region_recovery_forbidden")
    def test_unhealthy_target_is_rejected(self):
        self.kw["target"]["status"] = "degraded"
        self.assertEqual(self.guard.validate(**self.kw)[1], "replacement_not_healthy")
    def test_insufficient_capacity_is_rejected(self):
        self.kw["target"]["available_player_capacity"] = 59
        self.assertEqual(self.guard.validate(**self.kw)[1], "replacement_capacity_insufficient")
    def test_stale_checkpoint_is_rejected(self):
        self.kw["checkpoint"]["created_at"] = 900
        self.assertEqual(self.guard.validate(**self.kw)[1], "checkpoint_too_old")
    def test_checkpoint_source_must_match(self):
        self.kw["checkpoint"]["server_id"] = "other"
        self.assertEqual(self.guard.validate(**self.kw)[1], "checkpoint_identity_mismatch")
    def test_incomplete_checkpoint_is_rejected(self):
        self.kw["checkpoint"]["complete"] = False
        self.assertEqual(self.guard.validate(**self.kw)[1], "checkpoint_incomplete")
    def test_source_cannot_be_replacement(self):
        self.kw["target"]["server_id"] = "s1"
        self.assertEqual(self.guard.validate(**self.kw)[1], "replacement_must_differ_from_source")

if __name__ == "__main__": unittest.main()
