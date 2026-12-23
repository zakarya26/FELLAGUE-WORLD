import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "fleet"))
from global_route_policy import rank_regions, choose_region


class GlobalRoutePolicyTests(unittest.TestCase):
    def setUp(self):
        self.regions = [
            {"id": "mena", "enabled": True, "configured": True, "available_for_new_matches": True,
             "health": "healthy", "active_matches": 2, "max_instances": 10, "connection_quality": "good"},
            {"id": "europe", "enabled": True, "configured": True, "available_for_new_matches": True,
             "health": "healthy", "active_matches": 8, "max_instances": 10, "connection_quality": "good"},
            {"id": "asia", "enabled": True, "configured": True, "available_for_new_matches": True,
             "health": "healthy", "active_matches": 0, "max_instances": 10, "connection_quality": "good"},
        ]

    def test_selects_lowest_latency_with_capacity(self):
        result = choose_region(self.regions, {"mena": 45, "europe": 28, "asia": 90})
        self.assertEqual(result["selected_region"], "europe")
        self.assertFalse(result["player_server_choice_required"])

    def test_excludes_unconfigured_disabled_unhealthy_and_full_regions(self):
        self.regions[0]["configured"] = False
        self.regions[1]["health"] = "degraded"
        self.regions[2]["active_matches"] = 10
        self.assertEqual(rank_regions(self.regions, {"mena": 10, "europe": 20, "asia": 30}), [])

    def test_missing_or_invalid_ping_is_not_guessed(self):
        self.assertEqual(choose_region(self.regions, {})["selected_region"], None)
        self.assertEqual(choose_region(self.regions, {"mena": float("nan")})["selected_region"], None)

    def test_duplicate_region_ids_are_counted_once(self):
        duplicate = dict(self.regions[0])
        duplicate["active_matches"] = 0
        rows = rank_regions(self.regions + [duplicate], {"mena": 20})
        self.assertEqual(sum(row["region"] == "mena" for row in rows), 1)

    def test_latency_ceiling_is_enforced(self):
        self.assertEqual(choose_region(self.regions, {"mena": 800, "europe": 900, "asia": 1000})["selected_region"], None)

    def test_score_prefers_less_loaded_region_when_latency_is_equal(self):
        result = choose_region(self.regions, {"mena": 40, "europe": 40, "asia": 40})
        self.assertEqual(result["selected_region"], "asia")


if __name__ == "__main__":
    unittest.main()
