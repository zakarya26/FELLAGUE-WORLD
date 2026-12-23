import importlib.util
import sqlite3
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).parents[2] / "backend" / "ops" / "backup_sqlite.py"
spec = importlib.util.spec_from_file_location("fellague_backup_sqlite", MODULE_PATH)
backup_module = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(backup_module)


class SQLiteBackupTests(unittest.TestCase):
    def test_keep_must_be_positive_integer(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "accounts.sqlite3"
            with sqlite3.connect(source):
                pass
            for keep in (0, -1, True, 1.5):
                with self.subTest(keep=keep):
                    with self.assertRaises(ValueError):
                        backup_module.backup(source, root / "backups", keep)

    def test_backup_integrity_permissions_and_retention(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "accounts_mena.sqlite3"
            with sqlite3.connect(source) as db:
                db.execute("CREATE TABLE sample (value TEXT)")
                db.execute("INSERT INTO sample VALUES ('persistent')")
            destination = root / "backups"
            first = backup_module.backup(source, destination, keep=2)
            second = backup_module.backup(source, destination, keep=2)
            third = backup_module.backup(source, destination, keep=2)
            self.assertTrue(third.exists())
            self.assertEqual(len(list(destination.glob("accounts_mena_*.sqlite3"))), 2)
            self.assertEqual(third.stat().st_mode & 0o777, 0o600)
            with sqlite3.connect(third) as db:
                self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                self.assertEqual(db.execute("SELECT value FROM sample").fetchone()[0], "persistent")
            self.assertFalse(first.exists())
            self.assertTrue(second.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
