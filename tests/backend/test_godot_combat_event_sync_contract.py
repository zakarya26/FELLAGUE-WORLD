import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

class GodotCombatEventSyncContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.session = (ROOT / 'systems/network/network_session.gd').read_text()

    def test_server_assigns_monotonic_event_sequence(self):
        self.assertIn('var _combat_event_sequence: int = 0', self.session)
        self.assertIn('_combat_event_sequence += 1', self.session)
        self.assertIn('authoritative_event["sequence"] = _combat_event_sequence', self.session)

    def test_events_include_server_clock_and_match_identity(self):
        self.assertIn('authoritative_event["server_time_ms"] = Time.get_ticks_msec()', self.session)
        self.assertIn('authoritative_event["match_id"] = _match_id', self.session)

    def test_clients_reject_replayed_or_unsequenced_events(self):
        self.assertIn('sequence <= _last_combat_event_sequence or sequence <= 0', self.session)
        self.assertIn('_last_combat_event_sequence = sequence', self.session)

    def test_shot_event_broadcasts_for_hits_and_misses(self):
        self.assertIn('"hit": any_hit, "target": first_hit_peer', self.session)
        self.assertIn('"pellet_hits": hit_summaries', self.session)
        self.assertLess(self.session.index('"type": "shot", "shooter": sender'), self.session.index('"type": "damage", "shooter": sender'))

    def test_damage_remains_server_computed_and_stats_count_effective_damage(self):
        self.assertIn('var health_before := maxf(0.0, float(victim.get("health", 100.0)))', self.session)
        self.assertIn('var pellet_damage := float(def["damage"]) * float(hit_record.get("count", 0))', self.session)
        self.assertIn('var applied_damage := minf(health_before, pellet_damage)', self.session)
        self.assertIn('var applied_damage := minf(health_before, pellet_damage)', self.session)
        self.assertIn('float(_match_damage_by_peer.get(sender, 0.0)) + applied_damage', self.session)
        self.assertIn('_record_match_damage_contribution(target_peer, sender, applied_damage)', self.session)
        self.assertIn('var new_health := maxf(0.0, health_before - applied_damage)', self.session)
        self.assertIn('@rpc("authority", "reliable", "call_remote")\nfunc _rpc_receive_combat_event', self.session)


    def test_authoritative_shots_reject_terrain_obstructed_targets(self):
        shot_block = self.session[self.session.index('func _rpc_request_shot'):self.session.index('func _finalize_player_elimination')]
        self.assertIn('func _projectile_terrain_block_index', self.session)
        self.assertIn('var terrain_block_index := _projectile_terrain_block_index(projectile_path)', shot_block)
        self.assertIn('if terrain_block_index >= 0:', shot_block)
        self.assertIn('final_segment = mini(final_segment, terrain_block_index - 1)', shot_block)

    def test_reload_events_remain_authoritative(self):
        self.assertIn('"type": "reload_started"', self.session)
        self.assertIn('"type": "reload_complete"', self.session)

if __name__ == '__main__':
    unittest.main()
