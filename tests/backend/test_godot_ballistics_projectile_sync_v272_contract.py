import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class GodotBallisticsProjectileSyncV272ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.session = (ROOT / "systems/network/network_session.gd").read_text()
        cls.shot = cls.session[cls.session.index("func _rpc_request_shot"):cls.session.index("func _finalize_player_elimination")]

    def test_each_weapon_has_server_projectile_parameters(self):
        for weapon in ("ak", "rifle", "smg", "shotgun", "sniper", "pistol"):
            line = next(line for line in self.session.splitlines() if line.strip().startswith(f'"{weapon}":'))
            self.assertIn('"projectile_speed"', line)
            self.assertIn('"gravity_scale"', line)
            self.assertIn('"hit_radius"', line)

    def test_projectile_path_uses_gravity_and_server_weapon_definition(self):
        self.assertIn("func _projectile_position", self.session)
        self.assertIn("Vector3.DOWN * (0.5 * 9.8 * gravity_scale * flight_time * flight_time)", self.session)
        self.assertIn("func _build_authoritative_projectile_path", self.session)
        self.assertIn("_build_authoritative_projectile_path(origin, pellet_direction, def)", self.shot)
        self.assertIn("WeaponRules.spread_direction(base_direction, aim_spread, pellet_seed)", self.shot)

    def test_path_sampling_is_bounded(self):
        self.assertIn("clampi(ceili(max_range / 5.0), 1, 128)", self.session)

    def test_terrain_collision_stops_projectile_hit_evaluation(self):
        self.assertIn("func _projectile_terrain_block_index", self.session)
        self.assertIn("var terrain_block_index := _projectile_terrain_block_index(projectile_path)", self.shot)
        self.assertIn("final_segment = mini(final_segment, terrain_block_index - 1)", self.shot)

    def test_target_motion_is_estimated_from_server_history(self):
        self.assertIn("func _historical_player_velocity", self.session)
        self.assertIn("_historical_player_velocity(target_id)", self.shot)
        self.assertIn("velocity.normalized() * MAX_AUTH_MOVE_SPEED", self.session)

    def test_target_prediction_uses_projectile_flight_time(self):
        self.assertIn("var predicted_root := target_root + target_velocity * midpoint_time", self.shot)
        self.assertIn("var impact_time := lerpf(segment_start_time, segment_end_time", self.shot)

    def test_client_cannot_supply_projectile_position_or_impact_time(self):
        self.assertNotIn("client_projectile_position", self.shot)
        self.assertNotIn("client_impact_time", self.shot)
        self.assertIn("var projectile_path := _build_authoritative_projectile_path", self.shot)

    def test_projectile_events_include_server_derived_flight_data(self):
        self.assertIn('"projectile_flight_time"', self.shot)
        self.assertIn('"projectile_distance"', self.shot)

    def test_projectile_metrics_reset_per_match(self):
        self.assertIn('"projectile_simulations": 0, "projectile_terrain_blocked": 0, "projectile_hits": 0', self.session)


if __name__ == "__main__":
    unittest.main()
