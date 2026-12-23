from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
WORLD = (ROOT / "systems/spectator/spectator_replay_world.gd").read_text(encoding="utf-8")


class SpectatorCinematicFramingV253Tests(unittest.TestCase):
    def test_shot_distance_is_bounded(self):
        self.assertIn("CINEMATIC_MIN_DISTANCE := 11.0", WORLD)
        self.assertIn("CINEMATIC_MAX_DISTANCE := 34.0", WORLD)
        self.assertIn("clampf(CINEMATIC_MIN_DISTANCE + separation * CINEMATIC_DISTANCE_PER_METER, CINEMATIC_MIN_DISTANCE, CINEMATIC_MAX_DISTANCE)", WORLD)

    def test_two_actor_shot_uses_public_actor_separation(self):
        self.assertIn("focus_position.distance_to(second_position)", WORLD)
        self.assertIn("focus_position.lerp(second_position, 0.5)", WORLD)

    def test_single_actor_shot_uses_safe_default_distance(self):
        self.assertIn("var shot_distance := CINEMATIC_MIN_DISTANCE", WORLD)
        self.assertIn("_cinematic_focus = focus_position", WORLD)

    def test_camera_transition_remains_smoothed(self):
        self.assertIn("_camera.position.lerp(desired_camera", WORLD)
        self.assertIn("_camera_pivot.position.lerp(_cinematic_focus", WORLD)

    def test_existing_public_data_boundary_remains(self):
        self.assertIn("server-approved public actor transforms", WORLD)
        self.assertIn("const MAX_ACTORS := 64", WORLD)


if __name__ == "__main__":
    unittest.main()
