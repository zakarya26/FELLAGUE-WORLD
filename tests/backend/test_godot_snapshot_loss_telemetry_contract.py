import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
REPLICATION = (ROOT / "systems/network/gameplay_replication.gd").read_text(encoding="utf-8")


class SnapshotLossTelemetryContractTests(unittest.TestCase):
    def test_sequence_gaps_are_counted(self):
        self.assertIn("snapshot_sequence > _last_snapshot_sequence + 1", REPLICATION)
        self.assertIn("_missing_snapshot_count += _last_snapshot_gap", REPLICATION)

    def test_received_and_stale_snapshots_are_tracked_separately(self):
        self.assertIn("_received_snapshot_count += 1", REPLICATION)
        self.assertIn("_stale_snapshot_count += 1", REPLICATION)

    def test_diagnostics_are_exposed_without_mutable_state(self):
        self.assertIn("func get_replication_diagnostics() -> Dictionary:", REPLICATION)
        self.assertIn("\"missing_snapshots\": _missing_snapshot_count", REPLICATION)
        self.assertIn("\"buffered_peers\": _buffers.size()", REPLICATION)

    def test_counters_reset_when_match_state_clears(self):
        clear = REPLICATION[REPLICATION.index("func clear() -> void:"): ]
        for field in ("_missing_snapshot_count", "_received_snapshot_count", "_last_snapshot_gap", "_stale_snapshot_count"):
            self.assertIn(f"{field} = 0", clear)


if __name__ == "__main__":
    unittest.main()
