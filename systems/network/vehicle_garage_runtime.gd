extends Node

## Server-authoritative, cosmetic-only vehicle garage customization.
## Ownership and account/peer bindings must come from authenticated gameplay services.

signal customization_changed(vehicle_id: String, account_id: String, customization: Dictionary, revision: int)
signal customization_rejected(vehicle_id: String, reason: String)

const MAX_VEHICLES := 128
const MAX_PEER_BINDINGS := 256
const REQUEST_COOLDOWN_MS := 250
const PAINTS := {
	"factory_white": Color("d9dde2"),
	"arctic_blue": Color("4b91b8"),
	"forest_green": Color("456b50"),
	"desert_tan": Color("b69a6b"),
	"signal_red": Color("a9433e"),
	"graphite": Color("343b43"),
	"matte_black": Color("171a1e")
}
const RIM_FINISHES := {
	"factory": Color("aeb6bf"),
	"black": Color("25292e"),
	"bronze": Color("876849"),
	"white": Color("e1e3e5")
}
const DECALS := ["none", "unit_stripe", "arctic_rescue", "field_ops"]

var _vehicles: Dictionary = {}
var _peer_accounts: Dictionary = {}
var _vehicle_owners: Dictionary = {}
var _last_request_ms: Dictionary = {}
var _last_request_sequence: Dictionary = {}
var _revision := 0
var _last_remote_revision := 0
var _snapshot_requests_ms: Dictionary = {}
var _snapshot_peer_last_ms: Dictionary = {}
const SNAPSHOT_RETRY_MS := 2000
const SNAPSHOT_PEER_COOLDOWN_MS := 250
const PROFILE_STORE_PATH := "user://vehicle_garage_profiles.cfg"
var _profile_store := ConfigFile.new()
var _profile_store_loaded := false

## Trusted server bootstrap: bind a live peer to an authenticated account ID.
func register_authenticated_peer(peer_id: int, account_id: String) -> bool:
	if not NetSession.is_server or peer_id <= 0 or account_id.is_empty() or account_id.length() > 96:
		return false
	if _peer_accounts.size() >= MAX_PEER_BINDINGS and not _peer_accounts.has(peer_id):
		return false
	_peer_accounts[peer_id] = account_id
	return true

func unregister_authenticated_peer(peer_id: int) -> void:
	_peer_accounts.erase(peer_id)
	_last_request_ms.erase(peer_id)
	_last_request_sequence.erase(peer_id)
	_snapshot_peer_last_ms.erase(peer_id)

## Register matching visual bindings on server and clients. Decal nodes are optional.
func register_vehicle_visuals(vehicle_id: String, root: Node3D, body_mesh: MeshInstance3D, wheel_meshes: Array, decal_nodes: Dictionary = {}) -> bool:
	if vehicle_id.is_empty() or vehicle_id.length() > 96 or not is_instance_valid(root) or not is_instance_valid(body_mesh):
		return false
	if _vehicles.size() >= MAX_VEHICLES or _vehicles.has(vehicle_id) or wheel_meshes.size() > 8 or decal_nodes.size() > 8:
		return false
	var wheels: Array[MeshInstance3D] = []
	for wheel_variant: Variant in wheel_meshes:
		var wheel := wheel_variant as MeshInstance3D
		if not is_instance_valid(wheel):
			return false
		wheels.append(wheel)
	var decals: Dictionary = {}
	for decal_variant: Variant in decal_nodes:
		var decal_id := str(decal_variant)
		var decal_node := decal_nodes[decal_variant] as Node3D
		if decal_id not in DECALS or decal_id == "none" or not is_instance_valid(decal_node):
			return false
		decals[decal_id] = decal_node
		decal_node.visible = false
	_vehicles[vehicle_id] = {
		"root": root,
		"body": body_mesh,
		"wheels": wheels,
		"decals": decals,
		"customization": {"paint_id": "factory_white", "rim_finish_id": "factory", "decal_id": "none"},
		"revision": 0
	}
	if not NetSession.is_server and multiplayer.multiplayer_peer != null:
		_request_vehicle_snapshot(vehicle_id)
	return true

func unregister_vehicle_visuals(vehicle_id: String) -> void:
	_vehicles.erase(vehicle_id)
	_vehicle_owners.erase(vehicle_id)
	_snapshot_requests_ms.erase(vehicle_id)

## Retry snapshots while a replicated vehicle is present but its server-side garage
## registration has not arrived yet. This closes the registration-order race for late joiners.
func _process(_delta: float) -> void:
	if NetSession.is_server or multiplayer.multiplayer_peer == null:
		return
	var now := Time.get_ticks_msec()
	for vehicle_variant: Variant in _vehicles.keys():
		var vehicle_id := str(vehicle_variant)
		if now - int(_snapshot_requests_ms.get(vehicle_id, -SNAPSHOT_RETRY_MS)) >= SNAPSHOT_RETRY_MS:
			_request_vehicle_snapshot(vehicle_id)

## Late joiners request the latest compact cosmetic state after their visual replica exists.
func _request_vehicle_snapshot(vehicle_id: String) -> void:
	if NetSession.is_server or multiplayer.multiplayer_peer == null or not _vehicles.has(vehicle_id):
		return
	var now := Time.get_ticks_msec()
	if now - int(_snapshot_requests_ms.get(vehicle_id, -5000)) < 1000:
		return
	_snapshot_requests_ms[vehicle_id] = now
	_rpc_request_customization_snapshot.rpc_id(1, vehicle_id)

@rpc("any_peer", "call_remote", "reliable")
func _rpc_request_customization_snapshot(vehicle_id: String) -> void:
	if not NetSession.is_server or vehicle_id.is_empty() or vehicle_id.length() > 96:
		return
	var peer_id := multiplayer.get_remote_sender_id()
	if peer_id <= 0:
		return
	var now := Time.get_ticks_msec()
	if now - int(_snapshot_peer_last_ms.get(peer_id, -SNAPSHOT_PEER_COOLDOWN_MS)) < SNAPSHOT_PEER_COOLDOWN_MS:
		return
	_snapshot_peer_last_ms[peer_id] = now
	if not _vehicles.has(vehicle_id):
		return
	var state: Dictionary = _vehicles[vehicle_id]
	var customization: Dictionary = state.get("customization", {})
	_rpc_sync_customization.rpc_id(peer_id, vehicle_id, customization.duplicate(true), int(state.get("revision", 0)), _revision)

## Ownership is assigned by trusted garage/account inventory code, never by a client.
func set_vehicle_owner(vehicle_id: String, account_id: String) -> bool:
	if not NetSession.is_server or not _vehicles.has(vehicle_id) or account_id.is_empty() or account_id.length() > 96:
		return false
	_vehicle_owners[vehicle_id] = account_id
	var saved := _load_profile_customization(account_id, vehicle_id)
	if not saved.is_empty():
		var state: Dictionary = _vehicles[vehicle_id]
		_apply_visuals(state, saved)
		state.customization = saved
		state.revision = maxi(1, int(state.get("revision", 0)))
		_vehicles[vehicle_id] = state
	return true

## Loads a bounded local server cache. Production fleets should replace this adapter
## with the authenticated account-profile database while keeping this API contract.
func _ensure_profile_store_loaded() -> void:
	if _profile_store_loaded:
		return
	_profile_store_loaded = true
	var err := _profile_store.load(PROFILE_STORE_PATH)
	if err != OK and err != ERR_FILE_NOT_FOUND:
		push_warning("Vehicle garage profile cache could not be loaded: %s" % error_string(err))

func _profile_section(account_id: String, vehicle_id: String) -> String:
	return "vehicle:%s:%s" % [account_id.sha256_text(), vehicle_id.sha256_text()]

func _load_profile_customization(account_id: String, vehicle_id: String) -> Dictionary:
	_ensure_profile_store_loaded()
	var section := _profile_section(account_id, vehicle_id)
	if not _profile_store.has_section(section):
		return {}
	var paint_id := str(_profile_store.get_value(section, "paint_id", "factory_white"))
	var rim_id := str(_profile_store.get_value(section, "rim_finish_id", "factory"))
	var decal_id := str(_profile_store.get_value(section, "decal_id", "none"))
	if not PAINTS.has(paint_id) or not RIM_FINISHES.has(rim_id) or decal_id not in DECALS:
		return {}
	return {"paint_id": paint_id, "rim_finish_id": rim_id, "decal_id": decal_id}

func _persist_profile_customization(account_id: String, vehicle_id: String, customization: Dictionary) -> bool:
	if not NetSession.is_server or account_id.is_empty() or not _vehicle_owners.has(vehicle_id) or str(_vehicle_owners[vehicle_id]) != account_id:
		return false
	_ensure_profile_store_loaded()
	var section := _profile_section(account_id, vehicle_id)
	_profile_store.set_value(section, "paint_id", str(customization.paint_id))
	_profile_store.set_value(section, "rim_finish_id", str(customization.rim_finish_id))
	_profile_store.set_value(section, "decal_id", str(customization.decal_id))
	var err := _profile_store.save(PROFILE_STORE_PATH)
	if err != OK:
		push_warning("Vehicle garage profile cache save failed: %s" % error_string(err))
		return false
	return true

func get_customization(vehicle_id: String) -> Dictionary:
	if not _vehicles.has(vehicle_id):
		return {}
	return (_vehicles[vehicle_id].get("customization", {}) as Dictionary).duplicate(true)

## UI calls this with IDs only. Server validates authenticated ownership and whitelist.
func request_customization(vehicle_id: String, paint_id: String, rim_finish_id: String, decal_id: String, request_sequence: int) -> bool:
	if NetSession.is_server:
		return _apply_customization(vehicle_id, "", paint_id, rim_finish_id, decal_id, request_sequence, 0)
	_rpc_request_customization.rpc_id(1, vehicle_id, paint_id, rim_finish_id, decal_id, request_sequence)
	return true

@rpc("any_peer", "call_remote", "reliable")
func _rpc_request_customization(vehicle_id: String, paint_id: String, rim_finish_id: String, decal_id: String, request_sequence: int) -> void:
	if not NetSession.is_server:
		return
	var peer_id := multiplayer.get_remote_sender_id()
	var account_id := str(_peer_accounts.get(peer_id, ""))
	_apply_customization(vehicle_id, account_id, paint_id, rim_finish_id, decal_id, request_sequence, peer_id)

func _apply_customization(vehicle_id: String, account_id: String, paint_id: String, rim_finish_id: String, decal_id: String, request_sequence: int, peer_id: int) -> bool:
	if not NetSession.is_server:
		return _reject(vehicle_id, "server_only")
	if not _vehicles.has(vehicle_id):
		return _reject(vehicle_id, "unknown_vehicle")
	if peer_id > 0:
		if account_id.is_empty() or str(_vehicle_owners.get(vehicle_id, "")) != account_id:
			return _reject(vehicle_id, "not_vehicle_owner")
		if request_sequence <= int(_last_request_sequence.get(peer_id, 0)):
			return _reject(vehicle_id, "stale_request")
		var now := Time.get_ticks_msec()
		if now - int(_last_request_ms.get(peer_id, -REQUEST_COOLDOWN_MS)) < REQUEST_COOLDOWN_MS:
			return _reject(vehicle_id, "request_rate_limited")
		_last_request_ms[peer_id] = now
		_last_request_sequence[peer_id] = request_sequence
	if not PAINTS.has(paint_id) or not RIM_FINISHES.has(rim_finish_id) or decal_id not in DECALS:
		return _reject(vehicle_id, "unsupported_cosmetic")
	if peer_id == 0:
		account_id = str(_vehicle_owners.get(vehicle_id, account_id))
	var state: Dictionary = _vehicles[vehicle_id]
	var customization := {"paint_id": paint_id, "rim_finish_id": rim_finish_id, "decal_id": decal_id}
	_apply_visuals(state, customization)
	state.customization = customization
	state.revision = int(state.get("revision", 0)) + 1
	_vehicles[vehicle_id] = state
	if not account_id.is_empty():
		_persist_profile_customization(account_id, vehicle_id, customization)
	_revision += 1
	customization_changed.emit(vehicle_id, account_id, customization.duplicate(true), int(state.revision))
	_rpc_sync_customization.rpc(vehicle_id, customization, int(state.revision), _revision)
	return true

func _apply_visuals(state: Dictionary, customization: Dictionary) -> void:
	var body := state.get("body") as MeshInstance3D
	if is_instance_valid(body):
		_apply_mesh_color(body, PAINTS[str(customization.paint_id)])
	var wheels: Array = state.get("wheels", [])
	for wheel_variant: Variant in wheels:
		var wheel := wheel_variant as MeshInstance3D
		if is_instance_valid(wheel):
			_apply_mesh_color(wheel, RIM_FINISHES[str(customization.rim_finish_id)])
	var decals: Dictionary = state.get("decals", {})
	for decal_id: String in decals:
		var decal_node := decals[decal_id] as Node3D
		if is_instance_valid(decal_node):
			decal_node.visible = decal_id == str(customization.decal_id)

func _apply_mesh_color(mesh: MeshInstance3D, color: Color) -> void:
	var surface_count := 1
	if mesh.mesh != null:
		surface_count = maxi(1, mesh.mesh.get_surface_count())
	for surface_index in range(surface_count):
		var material := mesh.get_surface_override_material(surface_index) as StandardMaterial3D
		if material == null:
			var source_material := mesh.get_active_material(surface_index)
			if source_material is StandardMaterial3D:
				material = (source_material as StandardMaterial3D).duplicate() as StandardMaterial3D
			else:
				material = StandardMaterial3D.new()
			mesh.set_surface_override_material(surface_index, material)
		else:
			material = material.duplicate() as StandardMaterial3D
			mesh.set_surface_override_material(surface_index, material)
		material.albedo_color = color

@rpc("authority", "call_remote", "reliable")
func _rpc_sync_customization(vehicle_id: String, customization: Dictionary, vehicle_revision: int, global_revision: int) -> void:
	if NetSession.is_server or not _vehicles.has(vehicle_id):
		return
	if not PAINTS.has(str(customization.get("paint_id", ""))) or not RIM_FINISHES.has(str(customization.get("rim_finish_id", ""))) or str(customization.get("decal_id", "")) not in DECALS:
		return
	var state: Dictionary = _vehicles[vehicle_id]
	if vehicle_revision < int(state.get("revision", 0)):
		return
	if vehicle_revision == int(state.get("revision", 0)) and int(state.get("revision", 0)) > 0:
		return
	var clean := {"paint_id": str(customization.paint_id), "rim_finish_id": str(customization.rim_finish_id), "decal_id": str(customization.decal_id)}
	_apply_visuals(state, clean)
	state.customization = clean
	state.revision = vehicle_revision
	_vehicles[vehicle_id] = state
	_last_remote_revision = maxi(_last_remote_revision, global_revision)
	customization_changed.emit(vehicle_id, "", clean.duplicate(true), vehicle_revision)

func _reject(vehicle_id: String, reason: String) -> bool:
	customization_rejected.emit(vehicle_id, reason)
	return false
