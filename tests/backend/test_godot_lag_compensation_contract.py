import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

class GodotLagCompensationContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.session = (ROOT / 'systems/network/network_session.gd').read_text()

    def test_history_is_server_owned_and_bounded(self):
        self.assertIn('const HISTORY_MAX_SAMPLES := 12', self.session)
        self.assertIn('const HISTORY_WINDOW_SECONDS := 0.25', self.session)
        self.assertIn('history.pop_front()', self.session)
        self.assertIn('_record_server_position_sample(sender, state, now)', self.session)

    def test_history_records_authoritative_position_and_view(self):
        self.assertIn('"position": state.get("position", Vector3.ZERO)', self.session)
        self.assertIn('"yaw": float(state.get("yaw", 0.0))', self.session)
        self.assertIn('"pitch": float(state.get("pitch", 0.0))', self.session)

    def test_rewind_is_capped_and_derived_from_server_rtt(self):
        self.assertIn('const MAX_REWIND_SECONDS := 0.15', self.session)
        self.assertIn('var measured_rtt_ms := float(_peer_rtt_ms.get(sender, -1.0))', self.session)
        self.assertIn('clampf(measured_rtt_ms / 2000.0, 0.0, MAX_REWIND_SECONDS)', self.session)
        self.assertNotIn('client_timestamp', self.session)

    def test_server_measures_peer_rtt_with_nonce_and_sent_time(self):
        self.assertIn('_rpc_server_latency_probe.rpc_id(peer_id, _server_rtt_probe_sequence, now_ms)', self.session)
        self.assertIn('int(pending.get("sequence", -1)) != sequence', self.session)
        self.assertIn('_peer_rtt_ms[peer_id] = clampf(float(Time.get_ticks_msec() - sent_ms)', self.session)

    def test_historical_positions_are_interpolated(self):
        self.assertIn('var weight := clampf((wanted_time - older_time) / span, 0.0, 1.0)', self.session)
        self.assertIn('.lerp(Vector3(newer.get("position", Vector3.ZERO)), weight)', self.session)
        self.assertIn('lerp_angle(', self.session)

    def test_shot_uses_historical_target_but_current_authority_for_alive_team(self):
        self.assertIn('_historical_player_state(target_id, evaluation_time)', self.session)
        self.assertIn('if not bool(target_combat.get("alive", false))', self.session)
        self.assertIn('if not is_server or not match_started or not SERVER_WEAPONS.has(weapon_id):', self.session)

    def test_damage_is_still_server_calculated(self):
        self.assertIn('var health_before := maxf(0.0, float(victim.get("health", 100.0)))', self.session)
        self.assertIn('var pellet_damage := float(def["damage"]) * float(hit_record.get("count", 0))', self.session)
        self.assertIn('var applied_damage := minf(health_before, pellet_damage)', self.session)
        self.assertIn('var new_health := maxf(0.0, health_before - applied_damage)', self.session)

if __name__ == '__main__':
    unittest.main()
