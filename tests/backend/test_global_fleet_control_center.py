import unittest
from backend.fleet.global_fleet_control_center import GlobalFleetControlCenter

class Health:
    def __init__(self, rows): self.rows=rows
    def snapshot(self): return self.rows
    def open_incidents(self): return [{"incident_id":"i1"}]

class Recovery:
    def attempts(self): return [{"state":"recovered"},{"state":"retryable"},{"state":"recovered"}]

class ControlCenterTests(unittest.TestCase):
    def test_aggregates_dynamic_regions_and_servers(self):
        rows=[{"server_id":f"s{i}","region":f"region-{i}","status":"healthy","active_matches":i,"active_players":i*10,"admin_token":"must-not-leak"} for i in range(17)]
        rows += [{"server_id":"s-extra","region":"region-0","status":"stale","active_matches":2,"active_players":20}]
        result=GlobalFleetControlCenter(Health(rows),Recovery(),clock=lambda:123).snapshot()
        self.assertEqual(result["region_count"],17)
        self.assertEqual(result["server_count"],18)
        self.assertEqual(result["open_incident_count"],1)
        self.assertEqual(result["recovery_state_counts"],{"recovered":2,"retryable":1})
        region0=next(x for x in result["regions"] if x["region"]=="region-0")
        self.assertEqual(region0["server_count"],2)
        self.assertEqual(region0["active_players"],20)
        self.assertEqual(result["generated_at"],123)
        self.assertEqual(len(result["servers"]),18)
        self.assertNotIn("admin_token", result["servers"][0])
        self.assertNotIn("must-not-leak", str(result["servers"]))

    def test_empty_fleet(self):
        result=GlobalFleetControlCenter(Health([])).snapshot()
        self.assertEqual((result["region_count"],result["server_count"]),(0,0))
        self.assertEqual(result["servers"],[])

    def test_requires_health_adapter(self):
        with self.assertRaises(ValueError): GlobalFleetControlCenter(object())

    def test_invalid_rows_are_ignored(self):
        result=GlobalFleetControlCenter(Health([None,{}, {"server_id":"s","region":"r","status":"healthy"}])).snapshot()
        self.assertEqual(result["server_count"],1)

if __name__ == '__main__': unittest.main()
