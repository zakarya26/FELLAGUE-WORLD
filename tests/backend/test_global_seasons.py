import importlib.util
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).parents[2] / "backend" / "fleet" / "global_seasons.py"
spec = importlib.util.spec_from_file_location("fellague_global_seasons", MODULE_PATH)
seasons = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(seasons)


class GlobalSeasonTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.keys = {"mena": b"mena-season-secret-material-at-least-32-bytes",
                     "europe": b"europe-season-secret-material-at-least-32-bytes"}
        self.store = seasons.GlobalSeasonManager(Path(self.temp.name) / "seasons.sqlite3", self.keys)
        self.assertEqual(self.store.create_season("season_01", 1000, 2000, now=900)[0], 201)

    def tearDown(self):
        self.temp.cleanup()

    def snapshot(self, region, generated_at, entries):
        payload = {"season_id": "season_01", "region": region,
                   "generated_at": generated_at, "entries": entries}
        return payload, seasons.sign_season_snapshot(payload, self.keys[region])

    @staticmethod
    def entry(subject, points, wins=0, kills=0):
        return {"global_subject": subject, "points": points, "wins": wins, "kills": kills}

    def test_lifecycle_and_duplicate_creation(self):
        self.assertEqual(self.store.season_status("season_01", now=999)[1]["status"], "scheduled")
        self.assertEqual(self.store.season_status("season_01", now=1000)[1]["status"], "active")
        self.assertEqual(self.store.create_season("season_01", 3000, 4000, now=900)[0], 409)

    def test_signed_snapshots_aggregate_globally_and_dedupe_identity(self):
        p, sig = self.snapshot("mena", 1100, [self.entry("global_player_0001", 100, 2, 8)])
        self.assertEqual(self.store.submit_snapshot(p, sig, now=1100)[0], 200)
        p, sig = self.snapshot("europe", 1200, [self.entry("global_player_0001", 150, 3, 9),
                                                 self.entry("global_player_0002", 90, 1, 5)])
        self.assertEqual(self.store.submit_snapshot(p, sig, now=1200)[0], 200)
        status, board = self.store.standings("season_01", now=1200)
        self.assertEqual(status, 200)
        self.assertEqual(board["total"], 2)
        self.assertEqual(board["entries"][0]["points"], 150)
        self.assertNotIn("global_subject", board["entries"][0])

    def test_rejects_bad_signature_and_replay(self):
        p, sig = self.snapshot("mena", 1100, [self.entry("global_player_0001", 100)])
        self.assertEqual(self.store.submit_snapshot(p, "0" * 64, now=1100)[0], 403)
        self.assertEqual(self.store.submit_snapshot(p, sig, now=1100)[0], 200)
        self.assertEqual(self.store.submit_snapshot(p, sig, now=1101)[0], 409)

    def test_rejects_duplicate_subject_and_invalid_metrics(self):
        row = self.entry("global_player_0001", 100)
        p, sig = self.snapshot("mena", 1100, [row, row])
        self.assertEqual(self.store.submit_snapshot(p, sig, now=1100)[0], 400)
        p, sig = self.snapshot("mena", 1100, [self.entry("global_player_0001", -1)])
        self.assertEqual(self.store.submit_snapshot(p, sig, now=1100)[0], 400)

    def test_cannot_finalize_before_end_and_rewards_are_idempotent(self):
        p, sig = self.snapshot("mena", 1100, [self.entry("global_player_0001", 100),
                                               self.entry("global_player_0002", 50)])
        self.assertEqual(self.store.submit_snapshot(p, sig, now=1100)[0], 200)
        tiers = [{"rank_from": 1, "rank_to": 1, "reward_code": "gold_badge"},
                 {"rank_from": 2, "rank_to": 2, "reward_code": "silver_badge"}]
        self.assertEqual(self.store.finalize_and_issue_rewards("season_01", tiers, now=1999)[0], 409)
        status, result = self.store.finalize_and_issue_rewards("season_01", tiers, now=2000)
        self.assertEqual(status, 200)
        self.assertEqual(result["new_rewards_issued"], 2)
        status, result = self.store.finalize_and_issue_rewards("season_01", tiers, now=2001)
        self.assertEqual(status, 200)
        self.assertEqual(result["new_rewards_issued"], 0)
        history = self.store.reward_history("season_01", "global_player_0001")[1]["rewards"]
        self.assertEqual(history[0]["reward_code"], "gold_badge")

    def test_rejects_overlapping_reward_tiers(self):
        tiers = [{"rank_from": 1, "rank_to": 3, "reward_code": "gold"},
                 {"rank_from": 3, "rank_to": 5, "reward_code": "silver"}]
        self.assertEqual(self.store.finalize_and_issue_rewards("season_01", tiers, now=2000)[0], 400)

    def test_rejects_snapshot_after_season_end(self):
        p, sig = self.snapshot("mena", 1999, [])
        self.assertEqual(self.store.submit_snapshot(p, sig, now=2000)[0], 409)


if __name__ == "__main__":
    unittest.main()
