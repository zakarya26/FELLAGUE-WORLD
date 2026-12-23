import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class GodotSnapshotReconciliationContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.session = (ROOT / "systems/network/network_session.gd").read_text()
        cls.replication = (ROOT / "systems/network/gameplay_replication.gd").read_text()

    def test_server_snapshots_have_monotonic_sequence_and_server_clock(self):
        self.assertIn("var _server_snapshot_sequence: int = 0", self.session)
        self.assertIn("_server_snapshot_sequence += 1", self.session)
        self.assertIn("var server_time_ms := Time.get_ticks_msec()", self.session)
        self.assertIn("_rpc_receive_states.rpc(packet, _server_snapshot_sequence, server_time_ms)", self.session)

    def test_client_rejects_stale_or_out_of_order_snapshots(self):
        self.assertIn("snapshot_sequence <= _last_snapshot_sequence", self.replication)
        self.assertIn("server_time_ms < _last_server_time_ms", self.replication)
        self.assertIn("_stale_snapshot_count += 1", self.replication)

    def test_snapshot_metadata_is_separate_from_legacy_state_signal(self):
        self.assertIn("signal remote_snapshot_received(states: Dictionary, sequence: int, server_time_ms: int)", self.session)
        self.assertIn("remote_snapshot_received.emit(_client_states.duplicate(true), snapshot_sequence, server_time_ms)", self.session)
        self.assertIn("remote_states_changed.emit(_client_states.duplicate(true))", self.session)

    def test_interpolation_delay_adapts_to_rtt_and_jitter_with_bounds(self):
        self.assertIn("RTT_INTERPOLATION_WEIGHT := 0.18", self.replication)
        self.assertIn("NetSession.network_rtt_ms", self.replication)
        self.assertIn("NetSession.network_jitter_ms", self.replication)
        self.assertIn("clampf(adaptive_delay, MIN_INTERPOLATION_DELAY, MAX_INTERPOLATION_DELAY)", self.replication)

    def test_dead_players_are_not_extrapolated(self):
        self.assertIn('0.0 if not bool(a.get("alive", true)) else clampf', self.replication)

    def test_snapshot_sequence_state_resets_on_disconnect(self):
        self.assertIn("_server_snapshot_sequence = 0", self.session)
        self.assertIn("_last_snapshot_sequence = -1", self.replication)
        self.assertIn("NetSession.match_allocated.connect(_on_match_allocated)", self.replication)
        self.assertIn("func _on_match_allocated", self.replication)
        self.assertIn("_last_server_time_ms = -1", self.replication)


if __name__ == "__main__":
    unittest.main()
