import importlib.util
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

MODULE_PATH = Path(__file__).parents[2] / "backend" / "auth" / "auth_server.py"
spec = importlib.util.spec_from_file_location("fellague_auth_v297", MODULE_PATH)
auth = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(auth)


class VehicleAccountApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = auth.AccountStore(Path(self.temp.name) / "accounts.sqlite3", "mena", b"test-secret-material-longer-than-32-bytes")
        self.internal_key = "test-internal-key-longer-than-32-bytes"
        handler = type("VehicleApiHandler", (auth.AuthHandler,), {"store": self.store, "rate_log": {}, "internal_api_key": self.internal_key})
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"
        _, self.alice = self.store.register("VehicleAlice", "StrongPass123")
        _, self.bob = self.store.register("VehicleBob", "StrongPass123")

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.temp.cleanup()

    def request(self, path, method="GET", payload=None, headers=None):
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=headers or {})
        try:
            with urllib.request.urlopen(req) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read())

    def grant(self, account_id, vehicle_id="arctic_truck_01"):
        return self.request("/internal/v1/vehicle-grant", "POST", {
            "account_id": account_id, "vehicle_id": vehicle_id, "vehicle_type": "armored_truck", "source": "season_reward"
        }, {"Content-Type": "application/json", "X-Fellague-Internal-Key": self.internal_key})

    def test_vehicle_inventory_requires_authenticated_token(self):
        status, body = self.request("/v1/vehicles")
        self.assertEqual(status, 401)
        self.assertEqual(body["error"], "missing_token")

    def test_only_internal_service_can_grant_owned_vehicles(self):
        payload = {"account_id": self.alice["profile"]["account_id"], "vehicle_id": "arctic_truck_01", "vehicle_type": "armored_truck"}
        status, _ = self.request("/internal/v1/vehicle-grant", "POST", payload, {"Content-Type": "application/json"})
        self.assertEqual(status, 403)
        self.assertEqual(self.grant(payload["account_id"])[0], 201)

    def test_inventory_lists_only_owned_vehicles_and_is_idempotent(self):
        account_id = self.alice["profile"]["account_id"]
        self.assertEqual(self.grant(account_id)[0], 201)
        self.assertEqual(self.grant(account_id)[0], 200)
        headers = {"Authorization": "Bearer " + self.alice["access_token"]}
        status, result = self.request("/v1/vehicles", headers=headers)
        self.assertEqual(status, 200)
        self.assertEqual([v["vehicle_id"] for v in result["vehicles"]], ["arctic_truck_01"])
        self.assertEqual(result["vehicles"][0]["paint_id"], "factory_white")
        bob_headers = {"Authorization": "Bearer " + self.bob["access_token"]}
        self.assertEqual(self.request("/v1/vehicles", headers=bob_headers)[1]["vehicles"], [])

    def test_cosmetic_save_is_owned_validated_and_persistent(self):
        account_id = self.alice["profile"]["account_id"]
        self.grant(account_id)
        headers = {"Authorization": "Bearer " + self.alice["access_token"], "Content-Type": "application/json"}
        payload = {"vehicle_id": "arctic_truck_01", "paint_id": "arctic_blue", "rim_finish_id": "bronze", "decal_id": "field_ops"}
        status, saved = self.request("/v1/vehicles/cosmetics", "POST", payload, headers)
        self.assertEqual(status, 200)
        self.assertEqual(saved["revision"], 1)
        status, loaded = self.request("/v1/vehicles/arctic_truck_01/cosmetics", headers={"Authorization": headers["Authorization"]})
        self.assertEqual(status, 200)
        self.assertEqual(loaded["customization"]["paint_id"], "arctic_blue")
        self.assertEqual(loaded["customization"]["decal_id"], "field_ops")
        status, _ = self.request("/v1/vehicles/cosmetics", "POST", {**payload, "paint_id": "../../bad"}, headers)
        self.assertEqual(status, 400)

    def test_cannot_read_or_change_another_accounts_vehicle(self):
        self.grant(self.alice["profile"]["account_id"])
        bob_headers = {"Authorization": "Bearer " + self.bob["access_token"], "Content-Type": "application/json"}
        self.assertEqual(self.request("/v1/vehicles/arctic_truck_01/cosmetics", headers=bob_headers)[0], 404)
        payload = {"vehicle_id": "arctic_truck_01", "paint_id": "signal_red", "rim_finish_id": "black", "decal_id": "none"}
        self.assertEqual(self.request("/v1/vehicles/cosmetics", "POST", payload, bob_headers)[0], 404)

    def test_inventory_is_region_token_scoped(self):
        other = auth.AccountStore(Path(self.temp.name) / "other.sqlite3", "europe", b"test-secret-material-longer-than-32-bytes")
        self.assertEqual(other.owned_vehicles_from_token(self.alice["access_token"])[0], 401)


if __name__ == "__main__":
    unittest.main()
