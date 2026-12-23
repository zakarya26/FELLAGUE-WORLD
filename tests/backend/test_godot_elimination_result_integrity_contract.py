import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class GodotEliminationResultIntegrityContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.session = (ROOT / 'systems/network/network_session.gd').read_text()
        cls.finalize = cls.session[cls.session.index('func _finalize_player_elimination'):cls.session.index('func _record_match_elimination')]
        cls.record = cls.session[cls.session.index('func _record_match_elimination'):cls.session.index('func _find_last_living_match_fighter')]

    def test_elimination_requires_accepted_idempotent_result(self):
        self.assertIn('var elimination_result := _record_match_elimination(victim_peer_id, killer_peer_id)', self.finalize)
        self.assertIn('if not bool(elimination_result.get("accepted", false)):', self.finalize)

    def test_elimination_event_has_stable_id_and_authoritative_progress(self):
        self.assertIn('"elimination_id": "%s:%s"', self.finalize)
        self.assertIn('"placement": int(elimination_result.get("placement", 0))', self.finalize)
        self.assertIn('"killer_kills": int(elimination_result.get("killer_kills", 0))', self.finalize)
        self.assertIn('"alive_count": int(elimination_result.get("alive_count", _match_alive_count))', self.finalize)

    def test_duplicate_victim_cannot_increment_kills_or_alive_count(self):
        self.assertIn('_match_placements_by_peer.has(victim_peer_id)', self.record)
        self.assertIn('return {"accepted": false, "reason": "duplicate_or_inactive"}', self.record)

    def test_self_elimination_does_not_award_a_kill(self):
        self.assertIn('killer_peer_id != victim_peer_id', self.record)

    def test_progression_payload_marks_winner_explicitly(self):
        finish = self.session[self.session.index('func _finish_authoritative_match'):self.session.index('func _rpc_match_finished')]
        self.assertIn('"won": winner_peer_id > 0 and peer_id == winner_peer_id', finish)
        self.assertIn('"placement": placement', finish)

    def test_alive_count_decrements_once_and_result_is_returned(self):
        self.assertEqual(self.record.count('_match_alive_count = maxi(0, _match_alive_count - 1)'), 1)
        self.assertIn('"accepted": true, "placement": placement', self.record)


if __name__ == '__main__':
    unittest.main()
