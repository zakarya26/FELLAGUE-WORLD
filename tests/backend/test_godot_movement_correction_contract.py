import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class GodotMovementCorrectionContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.actor = (ROOT / "systems/character/player/actor.gd").read_text()
        cls.session = (ROOT / "systems/network/network_session.gd").read_text()

    def test_local_actor_subscribes_to_authoritative_reconciliation(self):
        self.assertIn("NetSession.local_state_reconciled.connect(_on_network_state_reconciled)", self.actor)
        self.assertIn("func _on_network_state_reconciled(", self.actor)

    def test_small_corrections_are_smoothed_over_time(self):
        self.assertIn("_network_correction_remaining", self.actor)
        self.assertIn("func _apply_network_reconciliation(delta: float)", self.actor)
        self.assertIn("minf(0.32, remaining * clampf(delta / 0.12", self.actor)

    def test_large_corrections_force_authoritative_resync(self):
        self.assertIn("if correction.length() > 5.0", self.actor)
        self.assertIn("body.global_position += correction", self.actor)

    def test_tiny_corrections_use_deadzone(self):
        self.assertIn("if correction.length() <= 0.12", self.actor)

    def test_correction_runs_in_local_player_physics_path(self):
        self.assertIn("_apply_network_reconciliation(delta)", self.actor)
        self.assertIn("NetSession.submit_local_state(body.global_position, yaw, pitch, alive, aiming, int(stance))", self.actor)

    def test_acknowledged_sequence_is_used_to_find_predicted_position(self):
        self.assertIn('prediction.get("sequence", 0)) == acknowledged', self.session)
        self.assertIn("local_state_reconciled.emit(local_state.position, error, acknowledged)", self.session)


if __name__ == "__main__":
    unittest.main()
