import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class WorldwideRegionScalingContractTests(unittest.TestCase):
    def test_fleet_preflight_accepts_many_regions_without_fixed_catalog(self):
        import sys
        sys.path.insert(0, str(ROOT / "backend" / "fleet"))
        from fleet_manager import deployment_preflight
        regions = {}
        environments = {}
        for index in range(1, 26):
            region_id = f"edge_{index:02d}"
            regions[region_id] = {
                "public_host": f"{region_id}.example.test",
                "port_start": 25000,
                "port_end": 25099,
                "max_instances": 100,
            }
            environments[region_id] = {
                "FELLAGUE_AUTH_SECRET": (f"auth-{index:02d}-" * 5),
                "FELLAGUE_INTERNAL_API_KEY": (f"internal-{index:02d}-" * 5),
            }
        result = deployment_preflight({"regions": regions, "server_environment": environments})
        self.assertTrue(result["ready"], result["errors"])
        self.assertEqual(result["region_count"], 25)
        self.assertEqual(set(result["regions"]), set(regions))

    def test_client_directory_has_no_two_region_fallback(self):
        source = (ROOT / "systems/network/region_directory.gd").read_text(encoding="utf-8")
        self.assertNotIn("_fallback_regions", source)
        self.assertNotIn('"id": "europe"', source)
        self.assertIn("static func default_region_id()", source)
        self.assertIn("return []", source)

    def test_lobby_uses_configured_default_and_handles_empty_directory(self):
        source = (ROOT / "systems/ui/lobby.gd").read_text(encoding="utf-8")
        self.assertIn("RegionDirectory.default_region_id()", source)
        self.assertIn("_region_option.item_count > 0", source)
        self.assertIn("لا توجد مناطق منشورة حالياً", source)

    def test_region_endpoint_directory_is_data_driven(self):
        data = json.loads((ROOT / "server/region_endpoints.json").read_text(encoding="utf-8"))
        self.assertIsInstance(data.get("regions"), list)
        ids = [row.get("id") for row in data["regions"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn("default_region", data)
        self.assertIn("unbounded", data.get("scaling_policy", "unbounded"))


    def test_player_lobby_uses_single_automatic_play_action_without_manual_server_address(self):
        root = Path(__file__).resolve().parents[2]
        lobby = (root / "systems/ui/lobby.gd").read_text(encoding="utf-8")
        client = (root / "systems/network/matchmaking_client.gd").read_text(encoding="utf-8")
        self.assertIn('"/v1/play"', client)
        self.assertIn('"ابدأ اللعب أونلاين"', lobby)
        self.assertIn('اختيار المباراة والسيرفر يتم تلقائياً', lobby)
        self.assertNotIn("_server_address", lobby)
        self.assertNotIn("connect_to_matchmaking(_server_address", lobby)

if __name__ == "__main__":
    unittest.main()

