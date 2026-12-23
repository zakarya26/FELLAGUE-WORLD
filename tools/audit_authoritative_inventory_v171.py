#!/usr/bin/env python3
"""Static checks for v1.71 server-authoritative inventory/equipment actions."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
s = (ROOT / "systems/network/network_session.gd").read_text(encoding="utf-8")
checks = {
    "client equip sends item ID only": "func request_equip_item(item_id: String)" in s and "_rpc_request_equip_item.rpc_id(1, item_id)" in s,
    "server validates equip ownership": "int(inventory.get(item_id, 0)) <= 0" in s,
    "server rejects equip while dead": 'combat_state.get("alive", false)' in s,
    "weapon equip state stored server-side": 'loadout["weapon"] = "ak" if item_id == "rifle" else item_id' in s and "_server_loadouts[sender] = loadout" in s,
    "backpack upgrades inventory slot capacity": 'loadout["slot_capacity"] = 24 if item_id == "backpack_small" else 40' in s,
    "pickup capacity uses equipped backpack": 'var slot_limit := clampi(int(loadout.get("slot_capacity", MAX_INVENTORY_SLOTS)), 1, 40)' in s,
    "client use item sends item ID only": "func request_use_item(item_id: String)" in s and "_rpc_request_use_item.rpc_id(1, item_id)" in s,
    "server consumes owned medical item": 'var remaining := int(inventory[item_id]) - 1' in s,
    "server applies bounded healing": 'minf(100.0, float(combat.get("health", 100.0)) + heal_amount)' in s,
    "loadout state is replicated": "_rpc_receive_player_loadout.rpc(peer_id" in s and "player_loadout_changed.emit(peer_id, safe)" in s,
    "shots require equipped weapon": 'str(loadout.get("weapon", "")) != weapon_id' in s,
    "reload requires equipped weapon": 'str(loadout.get("weapon", "")) != weapon_id' in s,
    "reload consumes server inventory ammo": 'var reserve_ammo := int(inventory.get(ammo_item, 0))' in s and '_server_inventory[peer_id] = inventory' in s,
    "dropping equipped item clears loadout": 'if str(loadout.get("weapon", "")) == item_id:' in s and 'loadout["weapon"] = ""' in s,
    "loadout removed on disconnect": "_server_loadouts.erase(peer_id)" in s,
    "client caches inventory snapshots": "_client_inventory = safe_inventory.duplicate(true)" in s and "func get_client_inventory()" in s,
    "client caches loadout snapshots": "_client_loadouts[peer_id] = safe.duplicate(true)" in s and "func get_client_loadout(peer_id: int)" in s,
    "game connects authoritative inventory signals": "player_inventory_changed.connect(_on_network_inventory_changed)" in (ROOT / "scripts/core/game.gd").read_text(encoding="utf-8"),
    "actor rebuilds weapon visuals from server inventory": "func apply_network_inventory(inventory: Dictionary)" in (ROOT / "systems/character/player/actor.gd").read_text(encoding="utf-8"),
    "online healing is requested from server": 'NetSession.request_use_item("medkit")' in (ROOT / "scripts/core/game.gd").read_text(encoding="utf-8"),
}
for name, passed in checks.items():
    print(("PASS" if passed else "FAIL") + " | " + name)
failed = sum(not value for value in checks.values())
print(f"RESULT: {len(checks)-failed}/{len(checks)} passed")
sys.exit(1 if failed else 0)
