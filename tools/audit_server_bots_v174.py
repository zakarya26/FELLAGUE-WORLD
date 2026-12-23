#!/usr/bin/env python3
"""Static audit for v1.74 server-owned bot simulation and replication."""
from pathlib import Path
import sys
root = Path(__file__).resolve().parents[1]
net = (root / "systems/network/network_session.gd").read_text(encoding="utf-8")
game = (root / "scripts/core/game.gd").read_text(encoding="utf-8")
checks = {
    "bot entities use reserved negative network IDs": "var _bot_next_id: int = -1" in net and "_bot_next_id -= 1" in net,
    "match allocation creates exactly the missing bot slots": "bot_slots = maxi(0, MAX_PLAYERS - humans)" in net and "_spawn_server_bots(bot_slots, humans)" in net,
    "bot states and combat data are owned by the server": "_server_states[bot_id]" in net and "_server_combat[bot_id]" in net,
    "server runs bot simulation on a bounded think interval": "_bot_ai_timer >= 0.20" in net and "_process_server_bots(bot_step)" in net,
    "bots select living enemies and respect team IDs": "_nearest_bot_enemy" in net and "int(combat.get(\"team_id\", -2)) == team_id" in net,
    "bot movement is calculated by the server": "func _bot_move_toward" in net and "TerrainHeight.height(moved.x, moved.z)" in net,
    "bot fire and damage are applied by the server": '"shooter": bot_id' in net and '"victim": target_id' in net,
    "bot ammunition and reload reserve are server controlled": 'ammo_by_weapon["rifle"] = bot_ammo - 1' in net and 'reserve_by_weapon["rifle"] = reserve_ammo - refill' in net,
    "human fire can select bot targets": "target_ids.append(int(bot_key))" in net,
    "bot elimination is processed by the authoritative death path": "_finalize_player_elimination(target_id, bot_id, \"rifle\")" in net,
    "bot states are included in replication packets": 'bool(state.get("is_bot", false))' in net and '"is_bot": bool(values[5])' in net,
    "online clients do not create a second local bot army": "bot_count = 0" in game,
    "clients create remote actors for replicated bots": 'bool(state.get("is_bot", false))' in game and 'remote.give_weapon("ak")' in game,
    "spectator target validation accepts living server bots": "var valid_bot := _server_bots.has(target_peer_id)" in net,
    "spectator camera can follow negative bot IDs": "_spectator_peer_id != 0" in game and '"مشاهدة BOT-%02d"' in game,
}
for name, passed in checks.items():
    print(("PASS" if passed else "FAIL") + " | " + name)
failed = sum(not value for value in checks.values())
print(f"RESULT: {len(checks)-failed}/{len(checks)} passed")
sys.exit(1 if failed else 0)
