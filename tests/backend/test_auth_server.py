import importlib.util
import tempfile
import unittest
import json
import sqlite3
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

MODULE_PATH = Path(__file__).parents[2] / "backend" / "auth" / "auth_server.py"
spec = importlib.util.spec_from_file_location("fellague_auth_server", MODULE_PATH)
auth = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(auth)


class RegionalAccountTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.secret = b"test-only-secret-material-32-bytes-minimum"
        self.store = auth.AccountStore(Path(self.temp.name) / "mena.sqlite3", "mena", self.secret)
        self.internal_key = "test-internal-key-material-at-least-32-bytes"
        handler = type("TestAuthHandler", (auth.AuthHandler,), {"store": self.store, "rate_log": {}, "internal_api_key": self.internal_key})
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.http_thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.http_thread.start()
        self.base_url = f"http://127.0.0.1:{self.httpd.server_port}"

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.http_thread.join(timeout=2)
        self.temp.cleanup()

    def test_register_and_profile_token(self):
        status, result = self.store.register("Test_Player", "StrongPass123")
        self.assertEqual(status, 201)
        self.assertEqual(result["profile"]["region"], "mena")
        self.assertEqual(len(result["profile"]["account_id"]), 36)
        profile_status, profile = self.store.profile_from_token(result["access_token"])
        self.assertEqual(profile_status, 200)
        self.assertEqual(profile["profile"]["username"], "Test_Player")

    def test_duplicate_username_is_rejected_case_insensitively(self):
        self.assertEqual(self.store.register("PlayerOne", "StrongPass123")[0], 201)
        self.assertEqual(self.store.register("playerone", "AnotherPass123")[0], 409)

    def test_login_checks_password(self):
        self.store.register("PlayerTwo", "StrongPass123")
        self.assertEqual(self.store.login("PlayerTwo", "StrongPass123")[0], 200)
        self.assertEqual(self.store.login("PlayerTwo", "WrongPass123")[0], 401)

    def test_region_isolation(self):
        _, result = self.store.register("PlayerThree", "StrongPass123")
        europe = auth.AccountStore(Path(self.temp.name) / "europe.sqlite3", "europe", self.secret)
        self.assertEqual(europe.profile_from_token(result["access_token"])[0], 401)

    def test_username_and_password_policy(self):
        self.assertEqual(self.store.register("ab", "StrongPass123")[0], 400)
        self.assertEqual(self.store.register("ValidName", "short")[0], 400)

    def test_tampered_token_is_rejected(self):
        _, result = self.store.register("PlayerFour", "StrongPass123")
        token = result["access_token"]
        altered = token[:-1] + ("A" if token[-1] != "A" else "B")
        self.assertEqual(self.store.profile_from_token(altered)[0], 401)

    def test_http_health_and_register_route(self):
        with urllib.request.urlopen(self.base_url + "/health") as response:
            health = json.loads(response.read())
            self.assertEqual(health["region"], "mena")
        payload = json.dumps({"username": "HttpPlayer", "password": "StrongPass123"}).encode()
        request = urllib.request.Request(self.base_url + "/v1/register", data=payload, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request) as response:
            result = json.loads(response.read())
            self.assertEqual(response.status, 201)
            self.assertIn("access_token", result)

    def test_http_profile_requires_bearer_token(self):
        with self.assertRaises(Exception):
            urllib.request.urlopen(self.base_url + "/v1/profile")
        _, created = self.store.register("HttpProfile", "StrongPass123")
        request = urllib.request.Request(self.base_url + "/v1/profile", headers={"Authorization": "Bearer " + created["access_token"]})
        with urllib.request.urlopen(request) as response:
            result = json.loads(response.read())
            self.assertEqual(result["profile"]["username"], "HttpProfile")

    def test_leaderboard_orders_authoritative_stats_and_hides_account_ids(self):
        _, first = self.store.register("BoardAlpha", "StrongPass123")
        _, second = self.store.register("BoardBravo", "StrongPass123")
        self.store.record_match_results("board_match_01", [
            {"account_id": first["profile"]["account_id"], "kills": 2, "assists": 1, "shots": 20, "hits": 8, "damage": 450, "placement": 2},
            {"account_id": second["profile"]["account_id"], "kills": 5, "assists": 0, "shots": 30, "hits": 15, "damage": 700, "placement": 1},
        ])
        status, result = self.store.leaderboard("kills", 10, 0)
        self.assertEqual(status, 200)
        self.assertEqual([entry["username"] for entry in result["entries"]], ["BoardBravo", "BoardAlpha"])
        self.assertEqual(result["entries"][0]["accuracy_percent"], 50.0)
        self.assertNotIn("account_id", result["entries"][0])

    def test_leaderboard_validates_metric_and_pagination(self):
        self.assertEqual(self.store.leaderboard("password_hash")[0], 400)
        self.assertEqual(self.store.leaderboard("wins", 1000, 0)[0], 400)
        self.assertEqual(self.store.leaderboard("wins", 10, -1)[0], 400)

    def test_leaderboard_is_region_scoped(self):
        self.store.register("LocalBoard", "StrongPass123")
        europe = auth.AccountStore(Path(self.temp.name) / "europe-board.sqlite3", "europe", self.secret)
        europe.register("OtherRegion", "StrongPass123")
        status, result = self.store.leaderboard()
        self.assertEqual(status, 200)
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["entries"][0]["username"], "LocalBoard")

    def test_http_leaderboard_route(self):
        self.store.register("HttpBoard", "StrongPass123")
        with urllib.request.urlopen(self.base_url + "/v1/leaderboard?metric=xp&limit=5&offset=0") as response:
            result = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(result["metric"], "xp")
            self.assertEqual(result["entries"][0]["username"], "HttpBoard")

    def test_match_result_updates_progress_and_stats(self):
        _, created = self.store.register("StatsPlayer", "StrongPass123")
        account_id = created["profile"]["account_id"]
        status, result = self.store.record_match_results("match_2026_0001", [{"account_id": account_id, "kills": 3, "placement": 1}])
        self.assertEqual(status, 200)
        self.assertEqual(result["results"][0]["xp_awarded"], 100 + 60 + 300 + 150)
        profile_status, profile = self.store.profile_from_token(created["access_token"])
        self.assertEqual(profile_status, 200)
        self.assertEqual(profile["profile"]["matches"], 1)
        self.assertEqual(profile["profile"]["wins"], 1)
        self.assertEqual(profile["profile"]["kills"], 3)
        self.assertEqual(profile["profile"]["xp"], 610)

    def test_match_result_persists_authoritative_combat_metrics(self):
        _, created = self.store.register("CombatMetrics", "StrongPass123")
        account_id = created["profile"]["account_id"]
        payload = [{"account_id": account_id, "kills": 2, "assists": 1, "shots": 25, "hits": 10, "damage": 640, "placement": 3}]
        self.assertEqual(self.store.record_match_results("match_metrics_01", payload)[0], 200)
        profile = self.store.profile_from_token(created["access_token"])[1]["profile"]
        self.assertEqual(profile["shots"], 25)
        self.assertEqual(profile["hits"], 10)
        self.assertEqual(profile["damage"], 640)

    def test_match_result_rejects_impossible_combat_metrics(self):
        _, created = self.store.register("BadMetrics", "StrongPass123")
        account_id = created["profile"]["account_id"]
        payload = [{"account_id": account_id, "kills": 0, "shots": 4, "hits": 5, "damage": 100, "placement": 2}]
        self.assertEqual(self.store.record_match_results("match_metrics_02", payload)[0], 400)

    def test_match_result_rejects_coerced_or_non_integer_combat_counters(self):
        _, created = self.store.register("StrictMetrics", "StrongPass123")
        account_id = created["profile"]["account_id"]
        invalid_values = [True, 1.5, "12"]
        for index, value in enumerate(invalid_values):
            with self.subTest(value=value):
                payload = [{"account_id": account_id, "kills": value, "placement": 2}]
                status, _ = self.store.record_match_results(f"match_strict_{index:02d}", payload)
                self.assertEqual(status, 400)
        for index, value in enumerate(invalid_values):
            with self.subTest(damage=value):
                payload = [{"account_id": account_id, "kills": 0, "placement": 2, "damage": value}]
                status, _ = self.store.record_match_results(f"match_damage_{index:02d}", payload)
                self.assertEqual(status, 400)
        profile = self.store.profile_from_token(created["access_token"])[1]["profile"]
        self.assertEqual(profile["matches"], 0)
        self.assertEqual(profile["kills"], 0)
        self.assertEqual(profile["damage"], 0)

    def test_legacy_match_results_migration_preserves_first_place_wins(self):
        legacy_path = Path(self.temp.name) / "legacy-results.sqlite3"
        account_id = "00000000-0000-0000-0000-000000000099"
        with sqlite3.connect(legacy_path) as db:
            db.execute("""CREATE TABLE accounts (account_id TEXT PRIMARY KEY, username TEXT NOT NULL, username_key TEXT NOT NULL UNIQUE, password_salt BLOB NOT NULL, password_hash BLOB NOT NULL, region TEXT NOT NULL, created_at INTEGER NOT NULL, level INTEGER NOT NULL DEFAULT 1, xp INTEGER NOT NULL DEFAULT 0, wins INTEGER NOT NULL DEFAULT 0, kills INTEGER NOT NULL DEFAULT 0, assists INTEGER NOT NULL DEFAULT 0, shots INTEGER NOT NULL DEFAULT 0, hits INTEGER NOT NULL DEFAULT 0, damage INTEGER NOT NULL DEFAULT 0, matches INTEGER NOT NULL DEFAULT 0)""")
            db.execute("INSERT INTO accounts(account_id,username,username_key,password_salt,password_hash,region,created_at,wins,matches) VALUES(?,?,?,?,?,?,?,?,?)", (account_id, "LegacyWinner", "legacywinner", b"salt", b"hash", "mena", 1, 1, 1))
            db.execute("""CREATE TABLE match_results (match_id TEXT NOT NULL, account_id TEXT NOT NULL, kills INTEGER NOT NULL, assists INTEGER NOT NULL DEFAULT 0, shots INTEGER NOT NULL DEFAULT 0, hits INTEGER NOT NULL DEFAULT 0, damage INTEGER NOT NULL DEFAULT 0, placement INTEGER NOT NULL, xp_awarded INTEGER NOT NULL, recorded_at INTEGER NOT NULL, PRIMARY KEY(match_id,account_id))""")
            db.execute("INSERT INTO match_results VALUES(?,?,?,?,?,?,?,?,?,?)", ("match_legacy_01", account_id, 2, 0, 10, 5, 400, 1, 590, 1))
        migrated = auth.AccountStore(legacy_path, "mena", self.secret)
        with migrated._db() as db:
            row = db.execute("SELECT won FROM match_results WHERE match_id=? AND account_id=?", ("match_legacy_01", account_id)).fetchone()
        self.assertEqual(int(row["won"]), 1)
        status, retry = migrated.record_match_results("match_legacy_01", [{"account_id": account_id, "kills": 2, "assists": 0, "shots": 10, "hits": 5, "damage": 400, "placement": 1}])
        self.assertEqual(status, 200)
        self.assertTrue(retry["results"][0]["already_recorded"])

    def test_explicit_non_winner_first_place_does_not_receive_win_bonus(self):
        _, created = self.store.register("DrawPlayer", "StrongPass123")
        account_id = created["profile"]["account_id"]
        status, result = self.store.record_match_results("match_draw_0001", [
            {"account_id": account_id, "kills": 0, "placement": 1, "won": False}
        ])
        self.assertEqual(status, 200)
        self.assertEqual(result["results"][0]["xp_awarded"], 100 + 60 * 5)
        profile = self.store.profile_from_token(created["access_token"])[1]["profile"]
        self.assertEqual(profile["wins"], 0)

    def test_explicit_winner_receives_win_bonus_and_is_idempotent(self):
        _, created = self.store.register("TrueWinner", "StrongPass123")
        account_id = created["profile"]["account_id"]
        payload = [{"account_id": account_id, "kills": 1, "placement": 1, "won": True}]
        status, result = self.store.record_match_results("match_winner_01", payload)
        self.assertEqual(status, 200)
        self.assertEqual(result["results"][0]["xp_awarded"], 100 + 20 + 300 + 150)
        retry_status, retry = self.store.record_match_results("match_winner_01", payload)
        self.assertEqual(retry_status, 200)
        self.assertTrue(retry["results"][0]["already_recorded"])
        profile = self.store.profile_from_token(created["access_token"])[1]["profile"]
        self.assertEqual(profile["wins"], 1)

    def test_explicit_winner_flag_must_be_boolean_and_first_place(self):
        _, created = self.store.register("WinnerValidation", "StrongPass123")
        account_id = created["profile"]["account_id"]
        self.assertEqual(self.store.record_match_results("match_bad_won_1", [
            {"account_id": account_id, "kills": 0, "placement": 1, "won": "true"}
        ])[0], 400)
        self.assertEqual(self.store.record_match_results("match_bad_won_2", [
            {"account_id": account_id, "kills": 0, "placement": 2, "won": True}
        ])[0], 400)

    def test_match_result_is_idempotent(self):
        _, created = self.store.register("Idempotent", "StrongPass123")
        account_id = created["profile"]["account_id"]
        payload = [{"account_id": account_id, "kills": 2, "placement": 4}]
        self.assertEqual(self.store.record_match_results("match_idem_01", payload)[0], 200)
        status, result = self.store.record_match_results("match_idem_01", payload)
        self.assertEqual(status, 200)
        self.assertTrue(result["results"][0]["already_recorded"])
        profile = self.store.profile_from_token(created["access_token"])[1]["profile"]
        self.assertEqual(profile["matches"], 1)
        self.assertEqual(profile["kills"], 2)

    def test_match_result_rejects_invalid_or_foreign_accounts(self):
        self.assertEqual(self.store.record_match_results("short", [])[0], 400)
        self.assertEqual(self.store.record_match_results("match_foreign_01", [{"account_id": "00000000-0000-0000-0000-000000000001", "kills": 0, "placement": 1}])[0], 404)

    def test_internal_match_result_route_requires_service_key(self):
        _, created = self.store.register("RoutePlayer", "StrongPass123")
        body = json.dumps({"match_id": "match_route_01", "results": [{"account_id": created["profile"]["account_id"], "kills": 1, "placement": 2}]}).encode()
        denied = urllib.request.Request(self.base_url + "/internal/v1/match-result", data=body, headers={"Content-Type": "application/json"})
        with self.assertRaises(Exception):
            urllib.request.urlopen(denied)
        allowed = urllib.request.Request(self.base_url + "/internal/v1/match-result", data=body, headers={"Content-Type": "application/json", "X-Fellague-Internal-Key": self.internal_key})
        with urllib.request.urlopen(allowed) as response:
            result = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(result["results"][0]["xp_awarded"], 415)


if __name__ == "__main__":
    unittest.main(verbosity=2)
