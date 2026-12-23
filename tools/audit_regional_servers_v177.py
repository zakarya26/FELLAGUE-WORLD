from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
config = json.loads((ROOT / "server/region_endpoints.json").read_text(encoding="utf-8"))
regions = config["regions"]
assert [r["id"] for r in regions] == ["mena", "europe"]
assert all(r["enabled"] and 1 <= int(r["port"]) <= 65535 for r in regions)
assert all(r["endpoint"] == "" for r in regions), "Do not ship invented production endpoints"

network = (ROOT / "systems/network/network_session.gd").read_text(encoding="utf-8")
lobby = (ROOT / "systems/ui/lobby.gd").read_text(encoding="utf-8")
assert '"--region="' in network
assert 'func start_dedicated_server(port: int = DEFAULT_PORT, region_id: String = "mena")' in network
assert '@rpc("any_peer", "reliable", "call_remote")\nfunc _rpc_validate_region' in network
assert 'requested != server_region_id' in network
assert '_register_verified_peer(peer_id, account_id, str(claims.get("username", "Player")))' in network
assert 'RegionDirectory.all_regions()' in lobby
assert 'NetSession.connect_to_matchmaking(_server_address.text, port, _selected_region_id)' in lobby
assert '127.0.0.1' not in lobby

print("PASS: 2 configured region IDs (MENA, Europe)")
print("PASS: endpoint configuration uses blank values until real deployment")
print("PASS: dedicated server accepts --region startup argument")
print("PASS: client region handshake gates matchmaking admission")
print("PASS: lobby exposes region selection and uses selected region")
print("PASS: localhost is not presented as a production endpoint")
print("6/6 regional static checks passed")
