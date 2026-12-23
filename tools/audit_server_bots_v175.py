#!/usr/bin/env python3
"""Static audit for v1.75 tactical server bot improvements."""
from pathlib import Path
import sys
root = Path(__file__).resolve().parents[1]
net = (root / "systems/network/network_session.gd").read_text(encoding="utf-8")
checks = {
    "server bots receive server-owned inventory and loadout": '_server_inventory[bot_id] = {"rifle": 1, "rifle_ammo": 90}' in net and '_server_loadouts[bot_id]' in net,
    "bots evaluate server-authored loot by need and distance": "_bot_select_loot_target" in net and "BOT_LOOT_SCAN_RADIUS" in net,
    "bot pickups mutate the authoritative loot and inventory state": "func _bot_pickup_loot" in net and "_server_loot.erase(loot_id)" in net,
    "bots consume medkits through server-owned inventory": "func _bot_use_medkit" in net and 'inventory.erase("medkit")' in net,
    "bots receive rifle reserve ammo from picked-up ammo": 'reserve["rifle"] = int(reserve.get("rifle", 0)) + accepted' in net,
    "bots use terrain-aware local steering": "func _bot_move_toward" in net and "slope_delta" in net and "TerrainHeight.height" in net,
    "bot fire is blocked by terrain occlusion checks": "func _bot_terrain_blocks_shot" in net and "not _bot_terrain_blocks_shot(position" in net,
    "bots can select nearby terrain-ridge cover": "func _bot_find_terrain_cover" in net and "_bot_terrain_blocks_shot(candidate" in net,
    "bot cover decisions are time-bounded": "BOT_COVER_RECHECK_SECONDS" in net and "now >= float(_server_bots[bot_id].get(\"cover_until\", 0.0))" in net,
    "bots share enemy focus with nearby squad members": "squad_bonus" in net and 'bot_record["target"] = best_id' in net,
    "bot movement remains on the server AI tick": "_process_server_bots(bot_step)" in net and "_bot_ai_timer >= 0.20" in net,
    "bot elimination still uses the shared authoritative death flow": '_finalize_player_elimination(target_id, bot_id, "rifle")' in net,
}
for name, passed in checks.items():
    print(("PASS" if passed else "FAIL") + " | " + name)
failed = sum(not value for value in checks.values())
print(f"RESULT: {len(checks)-failed}/{len(checks)} passed")
sys.exit(1 if failed else 0)
