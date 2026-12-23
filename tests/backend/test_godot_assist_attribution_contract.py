import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class GodotAssistAttributionContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.session = (ROOT / "systems/network/network_session.gd").read_text()
        cls.auth = (ROOT / "backend/auth/auth_server.py").read_text()

    def test_only_server_validated_damage_enters_contribution_ledger(self):
        self.assertIn('_record_match_damage_contribution(target_peer, sender, applied_damage)', self.session)
        self.assertIn('var applied_damage := minf(health_before, pellet_damage)', self.session)
        self.assertIn("if not is_server or not match_started", self.session)

    def test_assists_require_recent_meaningful_damage_and_real_account(self):
        self.assertIn('now - float(entry.get("last_hit", 0.0)) > 30.0', self.session)
        self.assertIn('float(entry.get("damage", 0.0)) < 20.0', self.session)
        self.assertIn("_match_accounts_by_peer.has(attacker_id)", self.session)

    def test_killer_and_victim_never_receive_assist_for_same_elimination(self):
        self.assertIn("attacker_id == killer_peer_id", self.session)
        self.assertIn("attacker_id == victim_peer_id", self.session)

    def test_assists_are_included_in_authoritative_match_results(self):
        self.assertIn('"assists": clampi(int(_match_assists_by_peer.get(peer_id, 0))', self.session)
        self.assertIn('"assists": elimination_result.get("assists", [])', self.session)

    def test_authoritative_combat_metrics_are_counted_and_submitted(self):
        self.assertIn('_match_shots_by_peer[sender] = int(_match_shots_by_peer.get(sender, 0)) + 1', self.session)
        self.assertIn('_match_hits_by_peer[sender] = int(_match_hits_by_peer.get(sender, 0)) + 1', self.session)
        self.assertIn('"damage": clampi(roundi(float(_match_damage_by_peer.get(peer_id, 0.0)))', self.session)
        self.assertIn('"shots": clampi(int(_match_shots_by_peer.get(peer_id, 0))', self.session)
        self.assertIn('"hits": clampi(int(_match_hits_by_peer.get(peer_id, 0))', self.session)

    def test_account_service_validates_and_persists_assists_idempotently(self):
        self.assertIn('if any(type(value) is not int for value in counters.values()):', self.auth)
        self.assertIn('assists = counters["assists"]', self.auth)
        self.assertIn('assists=assists+?', self.auth)
        self.assertIn('int(existing["assists"]) != assists', self.auth)


if __name__ == "__main__":
    unittest.main()
