#!/usr/bin/env python3
"""Static contract checks for the v1.69 authoritative loot protocol."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / "systems/network/network_session.gd").read_text(encoding="utf-8")
checks = {
    "server loot registry exists": "var _server_loot: Dictionary = {}" in source,
    "server inventory registry exists": "var _server_inventory: Dictionary = {}" in source,
    "server-issued pickup IDs": "var _next_loot_id: int = 1" in source and "return loot_id" in source,
    "pickup request sends only loot ID": "func request_loot_pickup(loot_id: int)" in source and "_rpc_request_loot_pickup.rpc_id(1, loot_id)" in source,
    "server validates pickup distance": "player_position.distance_to(loot_position) > LOOT_PICKUP_DISTANCE" in source,
    "server validates player alive": 'get("alive", false)' in source,
    "item allowlist enforced": "SERVER_ITEM_IDS.has(item_id)" in source,
    "inventory stack and slot limits": "MAX_STACK_PER_ITEM" in source and "MAX_INVENTORY_SLOTS" in source,
    "drop position is server calculated": "var drop_position := position + Vector3(sin(yaw), 0.0, cos(yaw)) * 1.5" in source,
    "client cannot supply drop position": "func request_loot_drop(item_id: String, quantity: int = 1)" in source and "world_position" not in source[source.index("func request_loot_drop"):source.index("@rpc(\"any_peer\", \"reliable\", \"call_remote\")", source.index("func request_loot_drop"))],
    "loot snapshots replicated": "_rpc_receive_loot_snapshot.rpc(_server_loot.duplicate(true))" in source,
    "inventory snapshot delivered": "_send_player_inventory(sender)" in source and "_rpc_receive_inventory.rpc_id(peer_id, _server_inventory[peer_id].duplicate(true))" in source,
    "peer inventory cleaned on disconnect": "_server_inventory.erase(peer_id)" in source,
    "session reset clears loot": "_server_loot.clear()" in source,
}
failed = [name for name, ok in checks.items() if not ok]
for name, ok in checks.items():
    print(("PASS" if ok else "FAIL") + " | " + name)
print(f"RESULT: {len(checks)-len(failed)}/{len(checks)} passed")
sys.exit(1 if failed else 0)
