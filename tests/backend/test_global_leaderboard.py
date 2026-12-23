import importlib.util
import tempfile
import unittest
import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

MODULE_PATH = Path(__file__).parents[2] / "backend" / "fleet" / "global_leaderboard.py"
spec = importlib.util.spec_from_file_location("fellague_global_leaderboard", MODULE_PATH)
board = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(board)


class GlobalLeaderboardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.keys = {"mena": b"mena-test-secret-material-at-least-32-bytes", "europe": b"europe-test-secret-material-at-least-32-bytes"}
        self.store = board.GlobalLeaderboard(Path(self.temp.name) / "global.sqlite3", self.keys, max_age=900)
        handler = type("TestGlobalBoardHandler", (board.GlobalLeaderboardHandler,), {"store": self.store})
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.httpd.server_port}"

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=2)
        self.temp.cleanup()

    def snapshot(self, region, timestamp, entries):
        payload = {"region": region, "generated_at": timestamp, "entries": entries}
        return payload, board.sign_snapshot(payload, self.keys[region])

    def entry(self, subject, username, region, wins=0, kills=0, xp=0):
        return {"global_subject": subject, "username": username, "region": region,
                "wins": wins, "kills": kills, "assists": 1, "damage": 300,
                "xp": xp, "matches": 10, "shots": 20, "hits": 10}

    def test_aggregates_multiple_regions_and_hides_global_subject(self):
        p, sig = self.snapshot("mena", 1000, [self.entry("subject_player_0001", "Alpha", "mena", 2, 10, 500)])
        self.assertEqual(self.store.submit_snapshot(p, sig, now=1000)[0], 200)
        p, sig = self.snapshot("europe", 1001, [self.entry("subject_player_0002", "Bravo", "europe", 4, 8, 700)])
        self.assertEqual(self.store.submit_snapshot(p, sig, now=1001)[0], 200)
        status, result = self.store.leaderboard("wins", now=1001)
        self.assertEqual(status, 200)
        self.assertEqual(result["scope"], "global")
        self.assertEqual([x["username"] for x in result["entries"]], ["Bravo", "Alpha"])
        self.assertEqual(result["regions_included"], ["europe", "mena"])
        self.assertNotIn("global_subject", result["entries"][0])
        self.assertEqual(result["entries"][0]["accuracy_percent"], 50.0)

    def test_rejects_invalid_signature(self):
        p, _ = self.snapshot("mena", 1000, [self.entry("subject_player_0001", "Alpha", "mena")])
        self.assertEqual(self.store.submit_snapshot(p, "0" * 64, now=1000)[0], 403)

    def test_rejects_unknown_region(self):
        p = {"region": "mars", "generated_at": 1000, "entries": []}
        self.assertEqual(self.store.submit_snapshot(p, "x", now=1000)[0], 403)

    def test_rejects_stale_and_future_snapshots(self):
        p, sig = self.snapshot("mena", 1, [])
        self.assertEqual(self.store.submit_snapshot(p, sig, now=2000)[0], 400)
        p, sig = self.snapshot("mena", 2000, [])
        self.assertEqual(self.store.submit_snapshot(p, sig, now=1900)[0], 400)

    def test_rejects_replayed_or_older_region_snapshot(self):
        p, sig = self.snapshot("mena", 1000, [])
        self.assertEqual(self.store.submit_snapshot(p, sig, now=1000)[0], 200)
        self.assertEqual(self.store.submit_snapshot(p, sig, now=1001)[0], 409)

    def test_rejects_duplicate_global_subject_within_snapshot(self):
        row = self.entry("subject_player_0001", "Alpha", "mena")
        p, sig = self.snapshot("mena", 1000, [row, row])
        self.assertEqual(self.store.submit_snapshot(p, sig, now=1000)[0], 400)

    def test_deduplicates_subject_across_regions_using_newest_snapshot(self):
        p, sig = self.snapshot("mena", 1000, [self.entry("subject_player_0001", "Alpha", "mena", 1)])
        self.assertEqual(self.store.submit_snapshot(p, sig, now=1000)[0], 200)
        p, sig = self.snapshot("europe", 1001, [self.entry("subject_player_0001", "AlphaEU", "europe", 3)])
        self.assertEqual(self.store.submit_snapshot(p, sig, now=1001)[0], 200)
        _, result = self.store.leaderboard(now=1001)
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["entries"][0]["region"], "europe")

    def test_excludes_stale_regions_from_global_board(self):
        p, sig = self.snapshot("mena", 1000, [self.entry("subject_player_0001", "Alpha", "mena")])
        self.store.submit_snapshot(p, sig, now=1000)
        _, result = self.store.leaderboard(now=2000)
        self.assertEqual(result["total"], 0)
        self.assertEqual(result["stale_regions_excluded"], ["europe", "mena"])


    def test_http_global_leaderboard_route(self):
        p, sig = self.snapshot("mena", int(__import__("time").time()), [self.entry("subject_player_0001", "Alpha", "mena", wins=2)])
        body = json.dumps({"payload": p}).encode()
        request = urllib.request.Request(self.base_url + "/internal/v1/region-snapshot", data=body,
                                         headers={"Content-Type": "application/json", "X-Fellague-Region-Signature": sig})
        with urllib.request.urlopen(request) as response:
            self.assertEqual(json.loads(response.read())["accepted"], True)
        with urllib.request.urlopen(self.base_url + "/v1/global-leaderboard?metric=wins") as response:
            result = json.loads(response.read())
            self.assertEqual(result["scope"], "global")
            self.assertEqual(result["entries"][0]["username"], "Alpha")

    def squad(self, subject, name, region, wins=0, matches=0, kills=0, points=0, roster=None):
        return {"global_squad_subject": subject, "squad_name": name, "region": region,
                "wins": wins, "matches": matches, "kills": kills, "total_points": points,
                "roster": roster or []}

    def squad_snapshot(self, region, timestamp, squads):
        payload = {"region": region, "generated_at": timestamp, "squads": squads}
        return payload, board.sign_snapshot(payload, self.keys[region])

    def test_squad_federation_aggregates_regions_and_roster(self):
        roster = [{"global_subject": "member_subject_0001", "username": "Alpha", "kills": 12, "assists": 3, "damage": 1800}]
        payload, signature = self.squad_snapshot("mena", 1000, [self.squad("squad_subject_00001", "Desert Wolves", "mena", 3, 20, 80, 900, roster)])
        self.assertEqual(self.store.submit_squad_snapshot(payload, signature, now=1000)[0], 200)
        payload, signature = self.squad_snapshot("europe", 1001, [self.squad("squad_subject_00002", "North Stars", "europe", 5, 22, 91, 1200)])
        self.assertEqual(self.store.submit_squad_snapshot(payload, signature, now=1001)[0], 200)
        status, result = self.store.squad_leaderboard("wins", now=1001)
        self.assertEqual(status, 200)
        self.assertEqual(result["scope"], "global_squads")
        self.assertEqual([x["squad_name"] for x in result["entries"]], ["North Stars", "Desert Wolves"])
        self.assertEqual(result["entries"][1]["roster"][0]["username"], "Alpha")
        self.assertNotIn("global_squad_subject", result["entries"][0])
        self.assertNotIn("global_subject", result["entries"][1]["roster"][0])

    def test_squad_snapshot_rejects_bad_signature_and_replay(self):
        payload, signature = self.squad_snapshot("mena", 1000, [])
        self.assertEqual(self.store.submit_squad_snapshot(payload, "0" * 64, now=1000)[0], 403)
        self.assertEqual(self.store.submit_squad_snapshot(payload, signature, now=1000)[0], 200)
        self.assertEqual(self.store.submit_squad_snapshot(payload, signature, now=1001)[0], 409)

    def test_squad_snapshot_rejects_duplicate_ids_and_invalid_metrics(self):
        squad = self.squad("squad_subject_00001", "Desert Wolves", "mena")
        payload, signature = self.squad_snapshot("mena", 1000, [squad, squad])
        self.assertEqual(self.store.submit_squad_snapshot(payload, signature, now=1000)[0], 400)
        bad = self.squad("squad_subject_00002", "Bad Squad", "mena", wins=-1)
        payload, signature = self.squad_snapshot("mena", 1001, [bad])
        self.assertEqual(self.store.submit_squad_snapshot(payload, signature, now=1001)[0], 400)

    def test_squad_deduplicates_global_identity_across_regions(self):
        payload, signature = self.squad_snapshot("mena", 1000, [self.squad("squad_subject_00001", "Old Name", "mena", wins=2)])
        self.store.submit_squad_snapshot(payload, signature, now=1000)
        payload, signature = self.squad_snapshot("europe", 1001, [self.squad("squad_subject_00001", "New Name", "europe", wins=4)])
        self.store.submit_squad_snapshot(payload, signature, now=1001)
        _, result = self.store.squad_leaderboard(now=1001)
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["entries"][0]["squad_name"], "New Name")

    def test_squad_http_routes(self):
        payload, signature = self.squad_snapshot("mena", int(__import__("time").time()), [self.squad("squad_subject_00001", "Desert Wolves", "mena", wins=4)])
        body = json.dumps({"payload": payload}).encode()
        request = urllib.request.Request(self.base_url + "/internal/v1/region-squad-snapshot", data=body,
                                         headers={"Content-Type": "application/json", "X-Fellague-Region-Signature": signature})
        with urllib.request.urlopen(request) as response:
            self.assertEqual(json.loads(response.read())["accepted"], True)
        with urllib.request.urlopen(self.base_url + "/v1/global-squad-leaderboard?metric=wins") as response:
            result = json.loads(response.read())
            self.assertEqual(result["scope"], "global_squads")
            self.assertEqual(result["entries"][0]["squad_name"], "Desert Wolves")

    def test_squad_metric_and_pagination_validation(self):
        self.assertEqual(self.store.squad_leaderboard("password_hash")[0], 400)
        self.assertEqual(self.store.squad_leaderboard("wins", 51, 0)[0], 400)
        self.assertEqual(self.store.squad_leaderboard("wins", 20, -1)[0], 400)

    def test_validates_metric_and_pagination(self):
        self.assertEqual(self.store.leaderboard("password_hash")[0], 400)
        self.assertEqual(self.store.leaderboard("wins", 51, 0)[0], 400)
        self.assertEqual(self.store.leaderboard("wins", 20, -1)[0], 400)


if __name__ == "__main__":
    unittest.main(verbosity=2)
