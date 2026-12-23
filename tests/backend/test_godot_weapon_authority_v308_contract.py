import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class GodotWeaponAuthorityV308ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.session = (ROOT / "systems/network/network_session.gd").read_text()
        cls.actor = (ROOT / "systems/character/player/actor.gd").read_text()
        cls.weapons = (ROOT / "systems/combat/weapons/weapons.gd").read_text()
        cls.shot = cls.session[cls.session.index("func _rpc_request_shot"):cls.session.index("func _finalize_player_elimination")]

    def test_server_uses_the_shared_deterministic_spread_rule(self):
        self.assertIn('const WeaponRules = preload("res://systems/combat/weapons/weapons.gd")', self.session)
        self.assertIn("WeaponRules.spread_direction(base_direction, aim_spread, pellet_seed)", self.shot)
        self.assertIn("hash([sender, request_sequence, pellet_index])", self.shot)

    def test_server_uses_weapon_specific_hip_ads_and_pellet_profiles(self):
        for weapon, hip, ads, pellets in [
            ("ak", "1.8", "0.25", "1"),
            ("rifle", "1.8", "0.25", "1"),
            ("smg", "2.4", "0.8", "1"),
            ("shotgun", "4.5", "3.4", "8"),
            ("sniper", "6.0", "0.02", "1"),
            ("pistol", "1.4", "0.5", "1"),
        ]:
            line = next(line for line in self.session.splitlines() if line.strip().startswith(f'"{weapon}":'))
            self.assertIn(f'"hip_spread": {hip}', line)
            self.assertIn(f'"ads_spread": {ads}', line)
            self.assertIn(f'"pellets": {pellets}', line)

    def test_aim_and_stance_are_sent_as_bounded_gameplay_state(self):
        self.assertIn("aiming: bool = false, stance: int = 0", self.session)
        self.assertIn("_rpc_submit_state.rpc_id(1, position, yaw, pitch, alive, _local_input_sequence, aiming, stance)", self.session)
        self.assertIn('state["aiming"] = aiming', self.session)
        self.assertIn('state["stance"] = stance', self.session)
        self.assertIn('stance < 0 or stance > 2', self.session)
        self.assertIn("player.aiming, int(player.stance)", (ROOT / "scripts/core/game.gd").read_text())
        self.assertIn("aiming, int(stance)", self.actor)

    def test_server_models_movement_bloom_and_crouch_spread(self):
        self.assertIn("_historical_player_velocity(sender)", self.shot)
        self.assertIn("aim_spread *= 1.5", self.shot)
        self.assertNotIn("aim_spread *= 0.7", self.shot)
        self.assertIn("if stance == 2:", self.session)
        self.assertIn("movement_speed_limit = 0.6", self.session)
        self.assertIn("movement_speed_limit = 1.7", self.session)
        self.assertIn("movement_speed_limit = 2.8", self.session)
        self.assertIn("var stance_factor := 0.7 if stance != Stance.STAND and not NetSession.connected else 1.0", self.actor)
        self.assertIn("_server_weapon_bloom[sender] = minf(bloom + 0.12, 1.0)", self.shot)
        self.assertIn("maxf(0.0, previous_bloom - maxf(0.0, now - previous_bloom_time) * 1.6)", self.shot)

    def test_shotgun_pellets_are_simulated_individually_and_bounded(self):
        self.assertIn('var pellet_count := clampi(int(def.get("pellets", 1)), 1, 16)', self.shot)
        self.assertIn("for pellet_index in range(pellet_count)", self.shot)
        self.assertIn("_build_authoritative_projectile_path(origin, pellet_direction, def)", self.shot)
        self.assertIn('"pellet_hits": hit_summaries', self.shot)

    def test_pellet_damage_is_aggregated_per_victim_and_capped_by_health(self):
        self.assertIn('var pellet_damage := float(def["damage"]) * float(hit_record.get("count", 0))', self.shot)
        self.assertIn("var applied_damage := minf(health_before, pellet_damage)", self.shot)
        self.assertIn('"pellets": int(hit_record.get("count", 0)), "damage": applied_damage', self.shot)

    def test_server_bloom_is_cleared_on_match_reset_and_peer_departure(self):
        self.assertIn("_server_weapon_bloom.clear()", self.session)
        self.assertIn("_server_weapon_bloom_time.clear()", self.session)
        self.assertIn("_server_weapon_bloom.erase(peer_id)", self.session)
        self.assertIn("_server_weapon_bloom_time.erase(peer_id)", self.session)

    def test_client_does_not_submit_impact_or_spread_as_authoritative_data(self):
        self.assertNotIn("client_projectile_position", self.shot)
        self.assertNotIn("client_impact_time", self.shot)
        self.assertNotIn("client_spread", self.shot)


if __name__ == "__main__":
    unittest.main()
