import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class SkeletalHitboxCalibrationV3083Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.session = (ROOT / "systems/network/network_session.gd").read_text()
        cls.character = (ROOT / "systems/character/skeleton/fellague_character.gd").read_text()
        cls.actor = (ROOT / "systems/character/player/actor.gd").read_text()
        cls.calibration = json.loads((ROOT / "systems/combat/hitbox/character_rig_calibration.json").read_text())

    def test_server_hit_volumes_use_rig_bind_pose_capsules(self):
        self.assertIn("func _projectile_capsule_distance", self.session)
        self.assertIn('"zone": "head", "from": Vector3(0.004, 1.527, -0.016)', self.session)
        self.assertIn('"zone": "left_lower_leg"', self.session)
        self.assertIn("Geometry3D.get_closest_points_between_segments", self.session)

    def test_all_server_hit_volumes_are_server_reconstructed(self):
        method = self.session[self.session.index("func _evaluate_player_hitbox"):self.session.index("func _apply_hit_zone_damage")]
        self.assertIn("_rig_hitbox_point(target_root, target_yaw", method)
        self.assertNotIn("client_hit_zone", method)
        self.assertIn('"multiplier": 2.0', method)

    def test_visual_rig_requires_anatomical_bones(self):
        for bone in ("HeadSocket", "Sacrum", "t1", "l_humerus", "r_humerus", "l_femur", "r_femur", "l_talus", "r_talus"):
            self.assertIn(f'&"{bone}"', self.character)
        self.assertIn("func validate_hitbox_rig() -> bool", self.character)
        self.assertIn("get_bone_global_rest", self.character)

    def test_bone_indices_are_cached_and_missing_bones_are_safe(self):
        self.assertIn("var _bone_indices: Dictionary", self.character)
        self.assertIn("func get_bone_world_position", self.character)
        self.assertIn("body.get_bone_world_position", self.actor)
        self.assertNotIn("get_bone_global_pose(skeleton.find_bone", self.actor)

    def test_calibration_manifest_is_pinned_to_asset_hash(self):
        self.assertEqual(self.calibration["skin_joint_count"], 183)
        self.assertEqual(len(self.calibration["rig_sha256"]), 64)
        self.assertIn("HeadSocket", self.calibration["measured_joint_origins"])
        self.assertTrue(self.calibration["limitations"])


if __name__ == "__main__":
    unittest.main()
