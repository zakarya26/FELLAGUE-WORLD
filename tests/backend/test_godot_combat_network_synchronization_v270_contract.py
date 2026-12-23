import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class GodotCombatNetworkSynchronizationV270ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.session = (ROOT / "systems/network/network_session.gd").read_text()
        cls.shot = cls.session[cls.session.index("func _rpc_request_shot"):cls.session.index("func _finalize_player_elimination")]

    def test_shot_requests_are_counted_only_on_authority(self):
        self.assertIn('if not is_server:\n\t\treturn\n\t_combat_network_metrics["requests_received"]', self.shot)

    def test_unregistered_peer_is_rejected_and_counted(self):
        self.assertIn('not human_peer_ids.has(sender)', self.shot)
        self.assertIn('_combat_network_metrics["unauthorized_rejected"]', self.shot)

    def test_replayed_shot_sequence_is_rejected_and_counted(self):
        self.assertIn('if request_sequence <= last_request_sequence:', self.shot)
        self.assertIn('_combat_network_metrics["replay_rejected"]', self.shot)

    def test_request_id_is_consumed_before_cadence_and_ammo_validation(self):
        self.assertLess(self.shot.index('_last_shot_request_sequence[sender] = request_sequence'), self.shot.index('if now - last_time < float(def["rate"]):'))
        self.assertLess(self.shot.index('_last_shot_request_sequence[sender] = request_sequence'), self.shot.index('if ammo_left <= 0:'))

    def test_cadence_and_empty_ammo_rejections_are_observable(self):
        self.assertIn('_combat_network_metrics["cadence_rejected"]', self.shot)
        self.assertIn('_combat_network_metrics["empty_ammo_rejected"]', self.shot)

    def test_shot_id_is_stable_and_match_scoped(self):
        self.assertIn('var shot_id := "%s:%d:%d" % [_match_id, sender, request_sequence]', self.shot)
        self.assertIn('"shot_id": shot_id', self.shot)

    def test_damage_event_references_the_originating_shot(self):
        self.assertIn('{"type": "damage", "shooter": sender, "shot_id": shot_id', self.shot)

    def test_hit_and_miss_counters_are_separate(self):
        self.assertIn('_combat_network_metrics["hits_registered"]', self.shot)
        self.assertIn('_combat_network_metrics["shots_missed"]', self.shot)

    def test_diagnostics_are_server_only_and_return_a_copy(self):
        block = self.session[self.session.index('func get_combat_network_diagnostics'):self.session.index('func get_authoritative_combat_state')]
        self.assertIn('if not is_server:', block)
        self.assertIn('return _combat_network_metrics.duplicate(true)', block)

    def test_metrics_reset_for_each_new_match(self):
        self.assertIn('_combat_network_metrics = {"requests_received": 0', self.session)


if __name__ == "__main__":
    unittest.main()
