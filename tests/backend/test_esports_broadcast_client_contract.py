from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
VIEWER = (ROOT / "systems/spectator/spectator_viewer.gd").read_text(encoding="utf-8")
OVERLAY = (ROOT / "systems/spectator/spectator_broadcast_overlay.gd").read_text(encoding="utf-8")
API = (ROOT / "backend/fleet/ESPORTS_BROADCAST_API.md").read_text(encoding="utf-8")


class EsportsBroadcastClientContractTests(unittest.TestCase):
    def test_overlay_is_integrated_into_spectator_viewer(self):
        self.assertIn("spectator_broadcast_overlay.gd", VIEWER)
        self.assertIn("_toggle_broadcast_overlay", VIEWER)

    def test_overlay_uses_separate_request_and_optional_failure(self):
        self.assertIn("HTTPRequest.new()", OVERLAY)
        self.assertIn("تستمر المشاهدة الأساسية بشكل مستقل", OVERLAY)

    def test_overlay_polls_only_when_visible(self):
        self.assertIn("NOTIFICATION_VISIBILITY_CHANGED", OVERLAY)
        self.assertIn("_timer.stop()", OVERLAY)

    def test_only_allowlisted_public_event_kinds_are_rendered(self):
        for kind in ("commentary", "scoreboard", "highlight", "status"):
            self.assertIn(f'"{kind}"', OVERLAY)

    def test_public_feed_route_and_delay_are_documented(self):
        self.assertIn("/v1/broadcast/matches/{match_id}/feed", API)
        self.assertIn("cannot reduce or override the delay", API)

    def test_language_picker_is_available_in_spectator_viewer(self):
        self.assertIn("_broadcast_language_picker", VIEWER)
        self.assertIn('["all", "ar", "en", "fr", "es"]', VIEWER)
        self.assertIn("_on_broadcast_language_selected", VIEWER)

    def test_overlay_sends_optional_language_filter(self):
        self.assertIn("language_query", OVERLAY)
        self.assertIn("language=%s", OVERLAY)
        self.assertIn("_language", OVERLAY)
        self.assertIn('response.get("next_sequence"', OVERLAY)

    def test_no_client_secret_or_actor_coordinates_in_overlay(self):
        self.assertNotIn("HMAC_SECRET", OVERLAY)
        self.assertNotIn("enemy_coordinates", OVERLAY)


if __name__ == "__main__":
    unittest.main()
