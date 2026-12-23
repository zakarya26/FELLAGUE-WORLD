import importlib.util
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("caster_control_room", ROOT / "backend/fleet/caster_control_room.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class CasterControlRoomTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.service = module.CasterControlRoomService(Path(self.tmp.name) / "control.sqlite")
    def tearDown(self): self.tmp.cleanup()
    def test_initial_state_is_safe_and_enabled(self):
        code, state = self.service.get_state("match_0001")
        self.assertEqual(code, 200)
        self.assertTrue(state["commentary_enabled"])
        self.assertIsNone(state["primary_caster"])
    def test_producer_can_assign_primary_and_audit(self):
        code, state = self.service.apply_control("match_0001", "producer_1", "producer", "assign_primary", "caster_1", now=123)
        self.assertEqual(code, 200)
        self.assertEqual(state["primary_caster"], "caster_1")
        self.assertEqual(state["audit"][-1]["action"], "assign_primary")
    def test_caster_cannot_change_production_controls(self):
        code, body = self.service.apply_control("match_0001", "caster_1", "caster", "set_commentary_enabled", False)
        self.assertEqual(code, 403)
        self.assertEqual(body["error"], "producer_permission_required")
    def test_invalid_boolean_control_rejected(self):
        self.assertEqual(self.service.apply_control("match_0001", "producer_1", "producer", "set_highlights_enabled", "false")[0], 400)
    def test_unknown_role_rejected(self):
        self.assertEqual(self.service.apply_control("match_0001", "producer_1", "admin-ish", "assign_primary", "caster_1")[0], 403)
    def test_controls_are_persisted(self):
        self.service.apply_control("match_0001", "producer_1", "admin", "set_commentary_enabled", False, now=5)
        state = self.service.get_state("match_0001")[1]
        self.assertFalse(state["commentary_enabled"])
        self.assertEqual(state["updated_at"], 5)
    def test_bad_match_id_rejected(self):
        self.assertEqual(self.service.get_state("bad")[0], 400)

if __name__ == "__main__": unittest.main()
