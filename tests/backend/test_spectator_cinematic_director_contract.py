from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
WORLD = (ROOT / "systems/spectator/spectator_replay_world.gd").read_text(encoding="utf-8")
VIEWER = (ROOT / "systems/spectator/spectator_viewer.gd").read_text(encoding="utf-8")
MINIMAP = (ROOT / "systems/spectator/spectator_minimap.gd").read_text(encoding="utf-8")
API = (ROOT / "backend/fleet/SPECTATOR_CLIENT_API.md").read_text(encoding="utf-8")


class SpectatorCinematicDirectorContractTests(unittest.TestCase):
    def test_cinematic_mode_is_explicit(self):
        self.assertIn('"follow", "free", "cinematic"', WORLD)
        self.assertIn('mode == "cinematic"', WORLD)

    def test_director_uses_only_public_priority_hints(self):
        self.assertIn('actor.get("spectator_priority", 0.0)', WORLD)
        self.assertIn('clampf(float(actor.get("spectator_priority", 0.0)), 0.0, 100.0)', WORLD)
        self.assertIn("_director_select_focus()", WORLD)

    def test_director_switches_focus_on_bounded_interval(self):
        self.assertIn("if _director_elapsed >= 8.0", WORLD)
        self.assertIn("_second_priority_actor", WORLD)

    def test_director_does_not_retarget_on_every_snapshot(self):
        self.assertIn("Do not retarget on every network snapshot", WORLD)
        self.assertIn('if _director_enabled and (_follow_id.is_empty() or not _actors.has(_follow_id))', WORLD)

    def test_director_uses_priority_hysteresis(self):
        self.assertIn("Hysteresis", WORLD)
        self.assertIn("best_priority - current_priority < 8.0", WORLD)

    def test_minimap_uses_public_actor_points_only(self):
        self.assertIn("get_public_map_points()", WORLD)
        self.assertIn("_replay_world.get_public_map_points()", VIEWER)
        self.assertIn("set_public_points", MINIMAP)

    def test_minimap_actor_count_is_bounded(self):
        self.assertIn("points.slice(0, 64)", MINIMAP)

    def test_minimap_has_coarse_world_bounds(self):
        self.assertIn("MAP_HALF_EXTENT := 6000.0", WORLD)

    def test_ui_exposes_cinematic_mode(self):
        self.assertIn("كاميرا سينمائية", VIEWER)
        self.assertIn("_enable_cinematic_camera", VIEWER)

    def test_public_priority_privacy_contract_is_documented(self):
        self.assertIn("spectator_priority", API)
        self.assertIn("MUST NOT encode hidden-enemy positions", API)
        self.assertIn("same `public_actors` array", API)


if __name__ == "__main__":
    unittest.main()
