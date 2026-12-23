import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SESSION = (ROOT / "systems/network/network_session.gd").read_text(encoding="utf-8")


class ClientPredictionReconciliationContractTests(unittest.TestCase):
    def test_client_input_sequence_is_monotonic(self):
        self.assertIn("_local_input_sequence += 1", SESSION)
        self.assertIn("_rpc_submit_state.rpc_id(1, position, yaw, pitch, alive, _local_input_sequence, aiming, stance)", SESSION)

    def test_prediction_history_is_bounded(self):
        self.assertIn('"sequence": _local_input_sequence, "position": position', SESSION)
        self.assertIn("while _local_prediction_history.size() > 64", SESSION)

    def test_server_echoes_only_accepted_input_sequence(self):
        self.assertIn('if input_sequence <= previous_input_sequence or input_sequence - previous_input_sequence > 4096:', SESSION)
        self.assertIn('state["last_input_sequence"] = maxi(int(state.get("last_input_sequence", 0)), input_sequence)', SESSION)
        self.assertIn('int(state.get("last_input_sequence", 0))', SESSION)

    def test_client_discards_acknowledged_predictions(self):
        self.assertIn("_last_acknowledged_input_sequence = acknowledged", SESSION)
        self.assertIn("<= acknowledged", SESSION)
        self.assertIn("_local_prediction_history.pop_front()", SESSION)

    def test_reconciliation_reports_authoritative_error(self):
        self.assertIn("signal local_state_reconciled(authoritative_position: Vector3, position_error: Vector3, acknowledged_input_sequence: int)", SESSION)
        self.assertIn("var acknowledged_prediction: Vector3 = local_state.position", SESSION)
        self.assertIn("var error := local_state.position - acknowledged_prediction", SESSION)
        self.assertIn("local_state_reconciled.emit(local_state.position, error, acknowledged)", SESSION)

    def test_prediction_state_resets_with_session(self):
        self.assertIn("_local_prediction_history.clear()", SESSION)
        self.assertIn("_last_acknowledged_input_sequence = 0", SESSION)

    def test_client_cannot_submit_authoritative_hit_or_damage(self):
        self.assertIn("func _rpc_submit_state(position: Vector3, yaw: float, pitch: float, alive: bool, input_sequence: int, aiming: bool, stance: int)", SESSION)
        self.assertIn("if not is_server or not match_started:", SESSION)
        self.assertIn('state["alive"] = bool(authoritative_combat.get("alive", true))', SESSION)


if __name__ == "__main__":
    unittest.main()
