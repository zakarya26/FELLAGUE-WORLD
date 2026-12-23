#!/usr/bin/env python3
"""Static checks for server-authoritative elimination, death drops and spectator selection."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
s = (ROOT / "systems/network/network_session.gd").read_text(encoding="utf-8")
game = (ROOT / "scripts/core/game.gd").read_text(encoding="utf-8")
checks = {
    "server finalizes elimination only once": 'combat.get("elimination_processed", false)' in s and 'combat["elimination_processed"] = true' in s,
    "zero health triggers server elimination": 'if new_health <= 0.0:' in s and '_finalize_player_elimination(best_peer, sender, weapon_id)' in s,
    "server marks combat and replicated state dead": 'combat["alive"] = false' in s and 'state["alive"] = false' in s,
    "server cancels reload on death": '_server_reload_finish.erase(victim_peer_id)' in s,
    "death drops are created from server inventory": '_server_inventory.get(victim_peer_id, {})' in s and '_server_loot[loot_id] = {"id": item_id' in s,
    "death drops use server tracked position": 'var death_position: Vector3 = state.get("position", Vector3.ZERO)' in s,
    "death clears server inventory and weapon loadout": '_server_inventory[victim_peer_id] = {}' in s and 'loadout["weapon"] = ""' in s,
    "loot snapshot is broadcast after death": '_broadcast_loot_snapshot()' in s,
    "elimination event is broadcast": '"type": "eliminated"' in s and 'elimination_received.emit(safe_event)' in s,
    "dead players cannot submit movement": 'if not bool(combat_guard.get("alive", false)):' in s,
    "spectator requests are server validated": 'bool(_server_combat[sender].get("alive", false))' in s and 'bool(_server_combat[target_peer_id].get("alive", false))' in s,
    "spectator target is returned to requester": '_rpc_receive_spectator_target.rpc_id(sender, target_peer_id)' in s,
    "eliminated player is auto-assigned a living spectator": '_find_living_spectator_target(victim_peer_id)' in s and '_rpc_receive_spectator_target.rpc_id(victim_peer_id, first_target)' in s,
    "spectators are reassigned when their target dies": '_rpc_receive_spectator_target.rpc_id(watcher_id, replacement)' in s,
    "living spectator candidates can be enumerated": 'func get_spectator_candidates() -> Array[int]:' in s,
    "online clients do not spawn duplicate death loot": 'if NetSession.connected:\n\t\treturn' in game[game.index('func _on_died'):game.index('func _finish')],
}
for name, passed in checks.items():
    print(("PASS" if passed else "FAIL") + " | " + name)
failed = sum(not value for value in checks.values())
print(f"RESULT: {len(checks)-failed}/{len(checks)} passed")
sys.exit(1 if failed else 0)
