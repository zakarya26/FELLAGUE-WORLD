import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class GodotMatchFlowAudioContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.session = (ROOT / "systems/network/network_session.gd").read_text()
        cls.game = (ROOT / "scripts/core/game.gd").read_text()
        cls.audio = (ROOT / "systems/audio/game_audio.gd").read_text()
        cls.project = (ROOT / "project.godot").read_text()

    def test_safe_zone_is_server_authoritative_and_replicated(self):
        self.assertIn("const SAFE_ZONE_PHASES := [", self.session)
        self.assertIn("func _initialize_safe_zone() -> void:", self.session)
        self.assertIn("func _server_safe_zone_state(t: float) -> Dictionary:", self.session)
        self.assertIn("func _process_server_safe_zone_damage(step_seconds: float) -> void:", self.session)
        self.assertIn("safe_zone_snapshot_received.emit", self.session)
        self.assertIn("NetSession.safe_zone_snapshot_received.is_connected", self.game)
        self.assertIn("if NetSession.connected and not _replicated_safe_zone.is_empty()", self.game)

    def test_procedural_audio_is_available_as_project_autoload(self):
        self.assertIn('GameAudio="*res://systems/audio/game_audio.gd"', self.project)
        self.assertIn("func play_weapon(", self.audio)
        self.assertIn("func play_footstep(", self.audio)
        self.assertIn("func play_zone(", self.audio)
        self.assertIn("func play_ui(", self.audio)

    def test_combat_and_movement_trigger_mobile_audio(self):
        self.assertIn("GameAudio.play_weapon(", self.game)
        self.assertIn("GameAudio.play_footstep(", self.game)
        self.assertIn("GameAudio.play_zone(", self.game)


if __name__ == "__main__":
    unittest.main(verbosity=2)
