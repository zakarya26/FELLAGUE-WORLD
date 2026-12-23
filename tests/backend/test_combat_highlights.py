import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("combat_highlights", ROOT / "backend/fleet/combat_highlights.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
SECRET = b"trusted-match-event-secret-0123456789-abcdef"


class CombatHighlightTests(unittest.TestCase):
    def setUp(self):
        self.detector = module.CombatHighlightDetector(SECRET)

    def event(self, seq=0, stamp=100, killer="player_1", victim="player_2", alive=3):
        return {"match_id": "match_0001", "sequence": seq, "captured_at": stamp,
                "event_type": "elimination", "killer_public_id": killer,
                "victim_public_id": victim, "killer_team": "North",
                "victim_team": "South", "victim_team_alive_after": alive}

    def ingest(self, event, signature=None):
        return self.detector.ingest(event, signature or module.sign_match_event(event, SECRET))

    def test_single_elimination_candidate(self):
        code, result = self.ingest(self.event())
        self.assertEqual(code, 200)
        self.assertEqual(result["highlights"][0]["label"], "Elimination")

    def test_double_and_triple_elimination_detection(self):
        self.ingest(self.event(0, 100))
        _, double = self.ingest(self.event(1, 105, victim="player_3"))
        self.assertEqual(double["highlights"][0]["label"], "Double elimination")
        _, triple = self.ingest(self.event(2, 110, victim="player_4"))
        self.assertEqual(triple["highlights"][0]["label"], "Triple elimination")

    def test_squad_wipe_takes_priority(self):
        _, result = self.ingest(self.event(alive=0))
        self.assertEqual(result["highlights"][0]["label"], "Squad eliminated")

    def test_invalid_signature_rejected(self):
        self.assertEqual(self.ingest(self.event(), "0" * 64)[0], 403)

    def test_sequence_replay_rejected(self):
        self.ingest(self.event())
        self.assertEqual(self.ingest(self.event())[0], 409)

    def test_untrusted_extra_fields_rejected(self):
        event = self.event()
        event["enemy_coordinates"] = [[1, 2, 3]]
        self.assertEqual(self.ingest(event)[0], 400)

    def test_invalid_remaining_count_rejected(self):
        self.assertEqual(self.ingest(self.event(alive=5))[0], 400)

    def test_window_expires_old_kills(self):
        self.ingest(self.event(0, 100))
        _, result = self.ingest(self.event(1, 125, victim="player_3"))
        self.assertEqual(result["highlights"][0]["label"], "Elimination")


if __name__ == "__main__":
    unittest.main()
