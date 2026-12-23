from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "systems/network/gameplay_replication.gd"


class AdvancedMultiplayerSyncContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SCRIPT.read_text(encoding="utf-8")

    def test_reconciliation_signal_is_connected(self):
        self.assertIn("NetSession.local_state_reconciled.connect(_on_local_state_reconciled)", self.source)

    def test_visual_correction_is_bounded(self):
        self.assertIn("MAX_LOCAL_VISUAL_CORRECTION := 2.0", self.source)
        self.assertIn("_local_visual_correction_offset.normalized() * MAX_LOCAL_VISUAL_CORRECTION", self.source)

    def test_visual_correction_decays_smoothly(self):
        self.assertIn("move_toward(Vector3.ZERO, LOCAL_CORRECTION_DECAY_RATE * delta)", self.source)

    def test_large_corrections_are_not_smoothed_across_the_world(self):
        self.assertIn("_local_large_correction_count += 1", self.source)
        self.assertIn("_local_visual_correction_offset = Vector3.ZERO", self.source)

    def test_correction_is_presentation_only(self):
        self.assertIn("presentation only. Server movement and hit validation stay authoritative", self.source)
        self.assertIn("local_reconciliation_visual_offset_changed", self.source)

    def test_non_finite_corrections_are_rejected(self):
        self.assertIn("if not _is_finite_vector(position_error):", self.source)
        self.assertIn("return is_finite(value.x) and is_finite(value.y) and is_finite(value.z)", self.source)

    def test_diagnostics_include_reconciliation_metrics(self):
        self.assertIn('"local_reconciliation_count"', self.source)
        self.assertIn('"local_large_correction_count"', self.source)
        self.assertIn('"local_visual_correction_magnitude"', self.source)

    def test_match_reset_clears_visual_correction(self):
        self.assertIn("_local_visual_correction_offset = Vector3.ZERO", self.source)


if __name__ == "__main__":
    unittest.main()
