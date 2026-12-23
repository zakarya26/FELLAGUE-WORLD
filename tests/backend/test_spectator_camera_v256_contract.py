from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
WORLD = (ROOT / "systems/spectator/spectator_replay_world.gd").read_text(encoding="utf-8")
VIEWER = (ROOT / "systems/spectator/spectator_viewer.gd").read_text(encoding="utf-8")
API = (ROOT / "backend/fleet/SPECTATOR_CLIENT_API.md").read_text(encoding="utf-8")


class SpectatorCameraV256ContractTests(unittest.TestCase):
    def test_camera_presets_are_allowlisted(self):
        self.assertIn('["follow", "free", "overhead", "broadcast", "cinematic"]', WORLD)

    def test_zoom_is_bounded(self):
        self.assertIn("CAMERA_ZOOM_MIN", WORLD)
        self.assertIn("CAMERA_ZOOM_MAX", WORLD)
        self.assertIn("clampf(_camera_zoom", WORLD)

    def test_follow_rejects_non_public_actor(self):
        self.assertIn("func set_follow_actor(actor_id: String) -> bool", WORLD)
        self.assertIn("if not _actors.has(actor_id)", WORLD)

    def test_viewer_exposes_camera_controls(self):
        for label in ["من الأعلى", "زاوية البث", "تقريب +", "إبعاد −"]:
            self.assertIn(label, VIEWER)

    def test_free_camera_drag_is_presentation_only(self):
        self.assertIn("func _orbit(delta: Vector2)", WORLD)
        self.assertIn('if _camera_mode == "free":', WORLD)

    def test_privacy_contract_is_documented(self):
        self.assertIn("server-approved `public_actors` snapshot", API)
        self.assertIn("never grant access to hidden opponents", API)


if __name__ == "__main__":
    unittest.main()
