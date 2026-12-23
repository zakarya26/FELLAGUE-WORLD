import importlib.util
import tempfile
import unittest
import uuid
from pathlib import Path

MODULE_PATH = Path(__file__).parents[2] / "backend" / "auth" / "global_identity.py"
spec = importlib.util.spec_from_file_location("fellague_global_identity", MODULE_PATH)
identity = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(identity)


class GlobalIdentityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.directory = identity.GlobalIdentityDirectory(Path(self.temp.name) / "global.sqlite3", b"test-global-signing-secret-32-bytes-minimum")
        self.account_id = str(uuid.uuid4())
        status, result = self.directory.register_identity(self.account_id, "WorldPlayer", "north_america")
        self.assertEqual(status, 201)
        self.subject = result["global_subject"]

    def tearDown(self):
        self.temp.cleanup()

    def test_global_identity_registration_and_ticket_resolution(self):
        status, ticket = self.directory.issue_ticket(self.subject)
        self.assertEqual(status, 200)
        self.assertEqual(ticket["home_region"], "north_america")
        status, resolved = self.directory.resolve_ticket(ticket["federation_ticket"])
        self.assertEqual(status, 200)
        self.assertEqual(resolved["account_id"], self.account_id)
        self.assertEqual(resolved["home_region"], "north_america")

    def test_duplicate_regional_account_cannot_be_federated_twice(self):
        status, _ = self.directory.register_identity(self.account_id, "AnotherName", "europe")
        self.assertEqual(status, 409)

    def test_global_username_is_unique_case_insensitively(self):
        status, _ = self.directory.register_identity(str(uuid.uuid4()), "worldplayer", "europe")
        self.assertEqual(status, 409)

    def test_ticket_tampering_is_rejected(self):
        _, ticket = self.directory.issue_ticket(self.subject)
        token = ticket["federation_ticket"]
        parts = token.split(".")
        parts[1] = parts[1][:-1] + ("A" if parts[1][-1] != "A" else "B")
        self.assertEqual(self.directory.resolve_ticket(".".join(parts))[0], 401)

    def test_revoked_identity_cannot_resolve_existing_ticket(self):
        _, ticket = self.directory.issue_ticket(self.subject)
        self.assertTrue(self.directory.set_active(self.subject, False))
        self.assertEqual(self.directory.resolve_ticket(ticket["federation_ticket"])[0], 401)
        self.assertEqual(self.directory.issue_ticket(self.subject)[0], 404)

    def test_reactivated_identity_can_receive_new_ticket(self):
        self.directory.set_active(self.subject, False)
        self.directory.set_active(self.subject, True)
        self.assertEqual(self.directory.issue_ticket(self.subject)[0], 200)

    def test_invalid_region_and_account_id_are_rejected(self):
        self.assertEqual(self.directory.register_identity("not-a-uuid", "BadPlayer", "europe")[0], 400)
        self.assertEqual(self.directory.register_identity(str(uuid.uuid4()), "BadPlayer", "../europe")[0], 400)

    def test_signing_secret_must_be_strong(self):
        with self.assertRaises(ValueError):
            identity.GlobalIdentityDirectory(Path(self.temp.name) / "weak.sqlite3", b"weak")


if __name__ == "__main__":
    unittest.main(verbosity=2)
