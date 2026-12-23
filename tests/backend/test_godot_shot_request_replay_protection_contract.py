import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class GodotShotRequestReplayProtectionContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.session = (ROOT / 'systems/network/network_session.gd').read_text()

    def test_client_increments_and_sends_monotonic_request_sequence(self):
        self.assertIn('var _client_shot_request_sequence: int = 0', self.session)
        self.assertIn('_client_shot_request_sequence += 1', self.session)
        self.assertIn('_rpc_request_shot.rpc_id(1, weapon_id, _client_shot_request_sequence)', self.session)

    def test_server_rejects_nonpositive_and_replayed_sequences(self):
        self.assertIn('request_sequence <= 0', self.session)
        self.assertIn('if request_sequence <= last_request_sequence:', self.session)
        self.assertIn('_last_shot_request_sequence[sender] = request_sequence', self.session)

    def test_sequence_is_consumed_before_cadence_and_ammo_checks(self):
        block = self.session[self.session.index('func _rpc_request_shot'):self.session.index('func _finalize_player_elimination')]
        self.assertLess(block.index('_last_shot_request_sequence[sender] = request_sequence'), block.index('if now - last_time < float(def["rate"]):'))
        self.assertLess(block.index('_last_shot_request_sequence[sender] = request_sequence'), block.index('if ammo_left <= 0:'))

    def test_peer_and_match_cleanup_clear_request_sequences(self):
        self.assertIn('_last_shot_request_sequence.erase(peer_id)', self.session)
        self.assertIn('_last_shot_request_sequence.clear()', self.session)
        self.assertIn('_client_shot_request_sequence = 0', self.session)


if __name__ == '__main__':
    unittest.main()
