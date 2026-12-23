from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
VIEWER = (ROOT / "systems/spectator/spectator_viewer.gd").read_text(encoding="utf-8")
WORLD = (ROOT / "systems/spectator/spectator_replay_world.gd").read_text(encoding="utf-8")
API = (ROOT / "backend/fleet/SPECTATOR_CLIENT_API.md").read_text(encoding="utf-8")


class SpectatorMobileEfficiencyContractTests(unittest.TestCase):
    def test_feed_limit_is_profile_controlled(self):
        self.assertIn("_batch_limit := 30", VIEWER)
        self.assertIn("_batch_limit = 10", VIEWER)
        self.assertIn("limit=%d", VIEWER)

    def test_adaptive_polling_is_bounded(self):
        self.assertIn("POLL_MIN_SECONDS := 1.5", VIEWER)
        self.assertIn("POLL_MAX_SECONDS := 8.0", VIEWER)
        self.assertIn("_update_adaptive_polling(added)", VIEWER)

    def test_live_batches_are_not_added_to_replay_buffer(self):
        self.assertIn("if _is_replay:", VIEWER)
        self.assertIn("_batches.append(batch.duplicate(true))", VIEWER)
        self.assertIn("live_batches.append(batch)", VIEWER)

    def test_data_saver_caps_world_processing_rate(self):
        self.assertIn("1.0 / 24.0", WORLD)
        self.assertIn("set_performance_profile", WORLD)

    def test_subviewport_updates_only_when_visible(self):
        self.assertIn("SubViewport.UPDATE_WHEN_VISIBLE", VIEWER)

    def test_api_documents_gateway_limit_clamping_and_delay_invariance(self):
        self.assertIn("clamp the requested limit", API)
        self.assertIn("not a change to the server-enforced spectator delay", API)


if __name__ == "__main__":
    unittest.main()
