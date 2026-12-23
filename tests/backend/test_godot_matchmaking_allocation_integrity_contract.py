import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


class GodotMatchmakingAllocationIntegrityContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = (ROOT / "systems/network/matchmaking_client.gd").read_text()
        cls.session = (ROOT / "systems/network/network_session.gd").read_text()
        cls.lobby = (ROOT / "systems/ui/lobby.gd").read_text()

    def test_client_validates_host_port_region_before_emitting_allocation(self):
        self.assertIn("static func _valid_server_host(host: String) -> bool:", self.client)
        self.assertIn("static func _valid_allocation_port(value: Variant) -> bool:", self.client)
        self.assertIn("if str(allocation.get(\"region\", \"\")).strip_edges() != _region_id", self.client)
        self.assertIn("not _valid_server_host(host)", self.client)
        self.assertIn("not port_is_valid", self.client)

    def test_network_session_rejects_invalid_endpoint_instead_of_clamping_port(self):
        self.assertIn("not MatchmakingClient._valid_server_host(server_address)", self.session)
        self.assertIn("if port < 1 or port > 65535:", self.session)

    def test_lobby_uses_allocated_port_without_browsing_servers(self):
        self.assertIn('var port := int(allocation.get("port", NetSession.DEFAULT_PORT))', self.lobby)
        self.assertIn("NetSession.connect_to_matchmaking(host, port, region)", self.lobby)


if __name__ == "__main__":
    unittest.main(verbosity=2)
