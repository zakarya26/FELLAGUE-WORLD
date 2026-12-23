#!/usr/bin/env python3
"""Static checks for v1.70 map-authored network loot integration."""
from pathlib import Path
import sys
root = Path(__file__).resolve().parents[1]
net = (root / "systems/network/network_session.gd").read_text(encoding="utf-8")
game = (root / "scripts/core/game.gd").read_text(encoding="utf-8")
checks = {
    "uses canonical 25-region MapData": "MapData.zone_ids()" in net and "MapData.center(zone_id)" in net,
    "server seeds six pickups per region": "for slot in 6:" in net and "_seed_match_loot()" in net,
    "loot spawn positions use shared terrain height": "TerrainHeight.height(x, z)" in net,
    "match seed is deterministic": "rng.seed = 169_250_601" in net,
    "spawn population batches snapshots": "_server_loot[loot_id] =" in net and "_broadcast_loot_snapshot()" in net,
    "match allocation broadcasts after seeding": net.index("_seed_match_loot()", net.index("func _allocate_match")) < net.index("_broadcast_loot_snapshot()", net.index("func _allocate_match")),
    "client caches received loot snapshot": "_client_loot = safe_snapshot" in net,
    "client can retrieve cached loot snapshot": "return _client_loot.duplicate(true)" in net,
    "network pickup visuals use real project assets": "NETWORK_LOOT_MODELS" in game and "assets/weapons/rifle.glb" in game,
    "visuals are removed when server snapshot removes pickup": "if not live_ids.has(int(old_id))" in game,
    "pickup interaction sends server loot ID": "_request_network_loot_pickup(int(_action[\"network_loot_id\"]))" in game,
    "network pickups are rate-limited client side": "now - previous < 500" in game,
}
failed = [name for name, ok in checks.items() if not ok]
for name, ok in checks.items():
    print(("PASS" if ok else "FAIL") + " | " + name)
print(f"RESULT: {len(checks)-len(failed)}/{len(checks)} passed")
sys.exit(1 if failed else 0)
