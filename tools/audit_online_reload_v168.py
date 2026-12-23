from pathlib import Path

root = Path(__file__).resolve().parents[1]
network = (root / "systems/network/network_session.gd").read_text()
actor = (root / "systems/character/player/actor.gd").read_text()
checks = {
    "client reload request RPC": "_rpc_request_reload.rpc_id(1, weapon_id)" in network,
    "server validates peer membership": "not human_peer_ids.has(sender)" in network,
    "server validates alive state": 'not bool(combat.get("alive", false))' in network,
    "server prevents concurrent reload": "_server_reload_finish.has(sender)" in network,
    "server times reload": '"finish": Time.get_ticks_msec() / 1000.0 + float(def["reload"])' in network,
    "server transfers reserve ammunition": 'reserve_by_weapon[weapon_id] = reserve_ammo' in network,
    "server broadcasts reload completion": '"type": "reload_complete"' in network,
    "client requests authoritative reload": "NetSession.request_authoritative_reload" in actor,
    "client applies authoritative ammo": 'bag[index]["ammo"] = int(event["ammo"])' in actor,
    "client applies authoritative reserve": 'bag[index]["reserve"] = int(event["reserve"])' in actor,
}
for name, passed in checks.items():
    print(("PASS" if passed else "FAIL") + " — " + name)
if not all(checks.values()):
    raise SystemExit(1)
print(f"{sum(checks.values())}/{len(checks)} online reload checks passed")
