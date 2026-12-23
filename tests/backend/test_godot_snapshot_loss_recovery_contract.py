import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
REPLICATION = (ROOT / "systems/network/gameplay_replication.gd").read_text(encoding="utf-8")


class SnapshotLossRecoveryContractTests(unittest.TestCase):
    def test_loss_temporarily_increases_interpolation_buffer(self):
        self.assertIn("LOSS_INTERPOLATION_STEP := 0.018", REPLICATION)
        self.assertIn("adaptive_delay += minf(float(_consecutive_loss_events) * LOSS_INTERPOLATION_STEP", REPLICATION)
        self.assertIn("clampf(adaptive_delay, MIN_INTERPOLATION_DELAY, MAX_INTERPOLATION_DELAY)", REPLICATION)

    def test_clean_snapshots_gradually_clear_loss_state(self):
        self.assertIn("CLEAN_SNAPSHOTS_TO_RECOVER := 4", REPLICATION)
        self.assertIn("_clean_snapshots_since_loss += 1", REPLICATION)
        self.assertIn("_consecutive_loss_events = 0", REPLICATION)

    def test_recovery_is_observable(self):
        self.assertIn('"consecutive_loss_events": _consecutive_loss_events', REPLICATION)
        self.assertIn('"loss_recovery_events": _loss_recovery_events', REPLICATION)

    def test_recovery_telemetry_resets_with_match(self):
        clear = REPLICATION[REPLICATION.index("func clear() -> void:"):]
        for field in ("_consecutive_loss_events", "_clean_snapshots_since_loss", "_loss_recovery_events"):
            self.assertIn(f"{field} = 0", clear)


if __name__ == "__main__":
    unittest.main()
