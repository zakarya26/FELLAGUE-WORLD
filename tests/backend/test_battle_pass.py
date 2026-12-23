import importlib.util
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).parents[2] / "backend" / "fleet" / "battle_pass.py"
spec = importlib.util.spec_from_file_location("fellague_battle_pass", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(module)


class BattlePassTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = module.BattlePassManager(Path(self.tmp.name) / "pass.sqlite3")
        self.account = "account_00000001"
        self.assertEqual(self.store.configure_pass("season_02", [
            {"tier": 1, "xp_required": 0, "free_reward_code": "spray_01", "premium_reward_code": "skin_01"},
            {"tier": 2, "xp_required": 100, "free_reward_code": "badge_02", "premium_reward_code": "skin_02"},
        ])[0], 201)

    def tearDown(self):
        self.tmp.cleanup()

    def test_xp_event_idempotency_and_conflict(self):
        self.assertEqual(self.store.grant_xp("season_02", self.account, "match:00000001", "match", 120, now=100)[1]["xp"], 120)
        status, result = self.store.grant_xp("season_02", self.account, "match:00000001", "match", 120, now=101)
        self.assertEqual(status, 200); self.assertTrue(result["already_applied"])
        self.assertEqual(self.store.grant_xp("season_02", self.account, "match:00000001", "match", 121, now=102)[0], 409)

    def test_tier_unlock_free_claim_and_inventory_entitlement(self):
        self.store.grant_xp("season_02", self.account, "match:00000002", "match", 100, now=100)
        self.assertEqual(self.store.claim_tier_reward("season_02", self.account, 2, "free", now=101)[0], 201)
        self.assertEqual(self.store.claim_tier_reward("season_02", self.account, 2, "free", now=102)[0], 409)
        inventory = self.store.inventory_entitlements(self.account)[1]["entitlements"]
        self.assertEqual(len(inventory), 1); self.assertEqual(inventory[0]["reward_code"], "badge_02")

    def test_premium_requires_activation_and_verified_reference(self):
        self.store.grant_xp("season_02", self.account, "match:00000003", "match", 100, now=100)
        self.assertEqual(self.store.claim_tier_reward("season_02", self.account, 1, "premium", now=101)[0], 403)
        self.assertEqual(self.store.activate_premium("season_02", self.account, "store:receipt0001", now=102)[0], 200)
        self.assertEqual(self.store.claim_tier_reward("season_02", self.account, 1, "premium", now=103)[0], 201)

    def test_daily_weekly_mission_progress_and_single_claim(self):
        self.assertEqual(self.store.create_mission("daily_kills_01", "season_02", "daily", "2026-12-22", "kills", 3, 50, 100, 200)[0], 201)
        self.assertEqual(self.store.record_mission_progress("daily_kills_01", self.account, "event:00000001", "kills", 2, now=110)[1]["progress"], 2)
        self.assertEqual(self.store.record_mission_progress("daily_kills_01", self.account, "event:00000001", "kills", 2, now=111)[1]["progress"], 2)
        self.assertEqual(self.store.record_mission_progress("daily_kills_01", self.account, "event:00000002", "kills", 1, now=112)[1]["completed"], True)
        self.assertEqual(self.store.claim_mission("daily_kills_01", self.account, now=113)[1]["xp_awarded"], 50)
        self.assertEqual(self.store.claim_mission("daily_kills_01", self.account, now=114)[0], 409)
        self.assertEqual(self.store.progress("season_02", self.account)[1]["xp"], 50)

    def test_purchase_reference_cannot_be_reused_by_another_account(self):
        self.assertEqual(self.store.activate_premium("season_02", self.account, "store:receipt0002", now=100)[0], 200)
        self.assertEqual(self.store.activate_premium("season_02", "account_00000002", "store:receipt0002", now=101)[0], 409)

    def test_conflicting_mission_event_replay_is_rejected(self):
        self.store.create_mission("daily_kills_02", "season_02", "daily", "2026-12-22", "kills", 5, 40, 100, 200)
        self.store.record_mission_progress("daily_kills_02", self.account, "event:00000006", "kills", 2, now=110)
        self.assertEqual(self.store.record_mission_progress("daily_kills_02", self.account, "event:00000006", "kills", 3, now=111)[0], 409)

    def test_mission_rejects_wrong_metric_and_inactive_period(self):
        self.store.create_mission("weekly_wins_01", "season_02", "weekly", "week_52", "wins", 2, 100, 100, 200)
        self.assertEqual(self.store.record_mission_progress("weekly_wins_01", self.account, "event:00000003", "kills", 1, now=110)[0], 400)
        self.assertEqual(self.store.record_mission_progress("weekly_wins_01", self.account, "event:00000004", "wins", 1, now=200)[0], 409)

    def test_rejects_noncontiguous_tiers_and_untrusted_values(self):
        self.assertEqual(self.store.configure_pass("season_03", [{"tier": 2, "xp_required": 0, "free_reward_code": "x"}])[0], 400)
        self.assertEqual(self.store.grant_xp("season_02", self.account, "event:00000005", "match", True, now=110)[0], 400)


if __name__ == "__main__":
    unittest.main()
