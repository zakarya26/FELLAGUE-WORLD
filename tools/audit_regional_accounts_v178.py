from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
config = json.loads((ROOT / "server/region_endpoints.json").read_text(encoding="utf-8"))
regions = config["regions"]
assert [item["id"] for item in regions] == ["mena", "europe"]
assert all("auth_endpoint" in item and item["auth_endpoint"] == "" for item in regions)

backend = (ROOT / "backend/auth/auth_server.py").read_text(encoding="utf-8")
auth_client = (ROOT / "systems/network/auth_client.gd").read_text(encoding="utf-8")
network = (ROOT / "systems/network/network_session.gd").read_text(encoding="utf-8")
lobby = (ROOT / "systems/ui/lobby.gd").read_text(encoding="utf-8")
project = (ROOT / "project.godot").read_text(encoding="utf-8")

checks = {
    "regional SQLite account stores": "accounts_{args.region}.sqlite3" in backend,
    "salted scrypt password hashing": "hashlib.scrypt" in backend and "password_salt" in backend,
    "signed expiring region tokens": "hmac.new" in backend and '"exp"' in backend and '"region"' in backend,
    "register/login/profile endpoints": all(route in backend for route in ("/v1/register", "/v1/login", "/v1/profile")),
    "Godot authentication HTTP client": "HTTPRequest.new()" in auth_client and "access_token" in auth_client,
    "lobby register and login controls": "AuthClient.register_account" in lobby and "AuthClient.login_account" in lobby,
    "account token included in ENet handshake": "_rpc_validate_region.rpc_id(1, selected_region_id, AuthClient.access_token)" in network,
    "server verifies token before admission": "_verify_account_token(access_token)" in network and "_register_verified_peer(peer_id, account_id" in network,
    "duplicate account session protection": "_authenticated_accounts.has(account_id)" in network,
    "AuthClient autoload enabled": 'AuthClient="*res://systems/network/auth_client.gd"' in project,
}
for label, passed in checks.items():
    print(("PASS" if passed else "FAIL") + ": " + label)
assert all(checks.values()), "regional account static audit failed"
print(f"{len(checks)}/{len(checks)} regional account static checks passed")
