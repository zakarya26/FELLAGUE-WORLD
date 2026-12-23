import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class GodotHitboxDamageModelV3081ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.session = (ROOT / "systems/network/network_session.gd").read_text()
        cls.shot = cls.session[cls.session.index("func _rpc_request_shot"):cls.session.index("func _finalize_player_elimination")]
        cls.hitbox = cls.session[cls.session.index("func _evaluate_player_hitbox"):cls.session.index("func _apply_hit_zone_damage")]
        cls.damage = cls.session[cls.session.index("func _apply_hit_zone_damage"):cls.session.index("func request_authoritative_shot")]

    def test_hit_volumes_are_server_owned_anatomical_zones(self):
        for zone in ("head", "torso", "pelvis", "left_arm", "right_arm", "left_leg", "right_leg"):
            self.assertIn(f'"zone": "{zone}"', self.hitbox)

    def test_hitbox_uses_historical_root_and_yaw(self):
        self.assertIn('var target_root: Vector3 = historical_target.get("position"', self.shot)
        self.assertIn('var target_yaw := float(historical_target.get("yaw"', self.shot)
        self.assertIn('_evaluate_player_hitbox(segment_start, segment_end, predicted_root, target_yaw, hit_radius, target_stance, float(historical_target.get("hitbox_height_scale", -1.0)))', self.shot)

    def test_hit_zone_result_is_selected_by_normalized_distance(self):
        self.assertIn("var score := distance / maxf(allowed_radius, 0.001)", self.hitbox)
        self.assertIn('"hit": true, "zone": str(volume["zone"])', self.hitbox)

    def test_stance_is_recorded_in_server_history_and_adjusts_hitbox_height(self):
        self.assertIn('"stance": clampi(int(state.get("stance", 0)), 0, 2)', self.session)
        self.assertIn('"stance": int(first.get("stance", 0))', self.session)
        self.assertIn('"stance": int(last.get("stance", 0))', self.session)
        self.assertIn('var height_scale := clampf(historical_height_scale, 0.40, 1.05) if historical_height_scale >= 0.0 else _stance_hitbox_scale(stance)', self.hitbox)
        self.assertIn('Vector3.UP * (local_point.y * height_scale)', self.session)
        self.assertIn('_rig_hitbox_point(target_root, target_yaw', self.hitbox)

    def test_damage_multipliers_are_server_derived(self):
        for zone, multiplier in (("head", "2.0"), ("pelvis", "0.85"), ("left_arm", "0.75"), ("right_arm", "0.75"), ("left_leg", "0.70"), ("right_leg", "0.70")):
            self.assertIn(f'"{zone}"', self.damage)
            self.assertIn(multiplier, self.damage)
        self.assertIn('_apply_hit_zone_damage(float(def["damage"]), hit_record)', self.shot)

    def test_per_pellet_zone_counts_are_aggregated_and_replicated(self):
        self.assertIn('"zone_counts": {}', self.shot)
        self.assertIn('zone_counts[best_hit_zone] = int(zone_counts.get(best_hit_zone, 0)) + 1', self.shot)
        self.assertIn('"zones": hit_record.get("zone_counts", {}).duplicate(true)', self.shot)
        self.assertIn('"hit_zones": hit_record.get("zone_counts", {}).duplicate(true)', self.shot)

    def test_health_cap_and_authoritative_damage_path_remain(self):
        self.assertIn('var applied_damage := minf(health_before, pellet_damage)', self.shot)
        self.assertIn('_record_match_damage_contribution(target_peer, sender, applied_damage)', self.shot)
        self.assertIn('_finalize_player_elimination(target_peer, sender, weapon_id)', self.shot)

    def test_client_cannot_submit_body_zone_or_damage(self):
        rpc = self.shot[:self.shot.index('var sender := multiplayer.get_remote_sender_id()')]
        self.assertNotIn("hit_zone", rpc)
        self.assertNotIn("body_part", rpc)
        self.assertNotIn("damage_amount", rpc)


if __name__ == "__main__":
    unittest.main()
