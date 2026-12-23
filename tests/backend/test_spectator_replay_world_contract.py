from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
WORLD = (ROOT / "systems/spectator/spectator_replay_world.gd").read_text(encoding="utf-8")
VIEWER = (ROOT / "systems/spectator/spectator_viewer.gd").read_text(encoding="utf-8")
API = (ROOT / "backend/fleet/SPECTATOR_CLIENT_API.md").read_text(encoding="utf-8")


class SpectatorReplayWorldContractTests(unittest.TestCase):
    def test_replay_world_scene_exists(self):
        self.assertTrue((ROOT / "scenes/spectator/spectator_replay_world.tscn").is_file())

    def test_only_public_snapshots_are_consumed(self):
        self.assertIn("apply_public_snapshot(public_actors: Array)", WORLD)
        self.assertIn('batch.get("public_actors", [])', VIEWER)

    def test_actor_count_is_bounded(self):
        self.assertIn("const MAX_ACTORS := 64", WORLD)
        self.assertIn("accepted >= MAX_ACTORS", WORLD)

    def test_coordinates_are_validated(self):
        self.assertIn("is_finite(x)", WORLD)
        self.assertIn("is_finite(y)", WORLD)
        self.assertIn("is_finite(z)", WORLD)
        self.assertIn("WORLD_LIMIT", WORLD)

    def test_stale_actors_are_removed(self):
        self.assertIn("if not seen.has(existing_id)", WORLD)
        self.assertIn("_actors.erase(existing_id)", WORLD)

    def test_follow_and_free_camera_modes_exist(self):
        self.assertIn("func follow_next_actor()", WORLD)
        self.assertIn('"follow", "free"', WORLD)
        self.assertIn("func _orbit(delta: Vector2)", WORLD)

    def test_touch_and_mouse_orbit_are_supported(self):
        self.assertIn("InputEventScreenDrag", WORLD)
        self.assertIn("InputEventMouseMotion", WORLD)

    def test_api_privacy_contract_is_documented(self):
        self.assertIn("match-scoped pseudonymous identifier", API)
        self.assertIn("Never include hidden enemies", API)
        self.assertIn("64 actors", API)


if __name__ == "__main__":
    unittest.main()
