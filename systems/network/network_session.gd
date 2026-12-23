extends Node

## Dedicated-server matchmaking foundation. The server owns room capacity and bot fill.
## Gameplay replication/authoritative combat is a separate layer and is not implied here.

signal status_changed(message: String)
signal match_allocated(human_count: int, bot_count: int, peer_ids: Array)
signal remote_states_changed(states: Dictionary)
signal remote_snapshot_received(states: Dictionary, sequence: int, server_time_ms: int)
signal local_state_reconciled(authoritative_position: Vector3, position_error: Vector3, acknowledged_input_sequence: int)
signal combat_event_received(event: Dictionary)
signal loot_state_changed(loot: Dictionary)
signal player_inventory_changed(peer_id: int, inventory: Dictionary)
signal player_loadout_changed(peer_id: int, loadout: Dictionary)
signal spectator_target_changed(target_peer_id: int)
signal elimination_received(event: Dictionary)
signal match_finished(match_id: String, winner_peer_id: int)
signal network_quality_changed(rtt_ms: float, jitter_ms: float, packet_loss_percent: float)
signal authoritative_player_state_restored(snapshot: Dictionary)
signal safe_zone_snapshot_received(snapshot: Dictionary)

const DEFAULT_PORT := 24580
const RegionDirectory = preload("res://systems/network/region_directory.gd")
const MAX_PLAYERS := 60
const QUEUE_SECONDS := 25.0
const STATE_SEND_INTERVAL := 0.05
const QUALITY_PROBE_INTERVAL := 2.0
const MAX_REWIND_SECONDS := 0.15
const HISTORY_WINDOW_SECONDS := 0.25
const HISTORY_MAX_SAMPLES := 12
const HISTORY_MAX_EDGE_GAP_SECONDS := 0.075
const HISTORY_MAX_LATEST_AGE_SECONDS := 0.20
const SERVER_RTT_PROBE_INTERVAL := 2.0
const QUALITY_PROBE_TIMEOUT := 6.0
const DISCONNECT_GRACE_SECONDS := 45.0
const SAFE_ZONE_PHASES := [[7000.0, 150.0, 150.0, 2.0], [4500.0, 45.0, 90.0, 4.0], [2600.0, 35.0, 75.0, 6.0], [1300.0, 25.0, 60.0, 9.0], [500.0, 15.0, 45.0, 14.0]]
const MAX_AUTH_MOVE_SPEED := 12.0
const MAX_AUTH_VERTICAL_SPEED := 18.0
const STANCE_HITBOX_TRANSITION_SECONDS := 0.18
const AIRBORNE_ANIMATION_VERTICAL_SPEED := 1.5
const MIN_STATE_PACKET_INTERVAL := 1.0 / 120.0
const MAX_STATE_COORDINATE := 10000.0
const BOT_LOOT_SCAN_RADIUS := 115.0
const BOT_PICKUP_DISTANCE := 2.8
const BOT_TERRAIN_SAMPLE_STEP := 4.0
const BOT_COVER_RECHECK_SECONDS := 2.5
const MapData = preload("res://systems/world/world_generation/map_data.gd")
const TerrainHeight = preload("res://systems/terrain/terrain_generation/terrain_height.gd")
const WeaponRules = preload("res://systems/combat/weapons/weapons.gd")
const SERVER_WEAPONS := {
	"ak": {"damage": 18.0, "range": 120.0, "rate": 0.11, "mag": 30, "reload": 2.1, "projectile_speed": 850.0, "gravity_scale": 1.0, "hit_radius": 0.85, "hip_spread": 1.8, "ads_spread": 0.25, "pellets": 1},
	"rifle": {"damage": 18.0, "range": 120.0, "rate": 0.11, "mag": 30, "reload": 2.1, "projectile_speed": 850.0, "gravity_scale": 1.0, "hit_radius": 0.85, "hip_spread": 1.8, "ads_spread": 0.25, "pellets": 1},
	"smg": {"damage": 12.0, "range": 80.0, "rate": 0.075, "mag": 35, "reload": 1.8, "projectile_speed": 720.0, "gravity_scale": 1.0, "hit_radius": 0.85, "hip_spread": 2.4, "ads_spread": 0.8, "pellets": 1},
	"shotgun": {"damage": 9.0, "range": 40.0, "rate": 0.85, "mag": 6, "reload": 2.4, "projectile_speed": 430.0, "gravity_scale": 1.0, "hit_radius": 1.05, "hip_spread": 4.5, "ads_spread": 3.4, "pellets": 8},
	"sniper": {"damage": 82.0, "range": 250.0, "rate": 1.25, "mag": 5, "reload": 2.6, "projectile_speed": 1150.0, "gravity_scale": 1.0, "hit_radius": 0.72, "hip_spread": 6.0, "ads_spread": 0.02, "pellets": 1},
	"pistol": {"damage": 14.0, "range": 70.0, "rate": 0.22, "mag": 15, "reload": 1.4, "projectile_speed": 520.0, "gravity_scale": 1.0, "hit_radius": 0.82, "hip_spread": 1.4, "ads_spread": 0.5, "pellets": 1}
}

var is_server: bool = false
var is_dedicated_server: bool = false
var connected: bool = false
var queued: bool = false
var match_started: bool = false
var human_peer_ids: Array[int] = []
var bot_slots: int = 0
var listen_port: int = DEFAULT_PORT
var server_address: String = ""
var selected_region_id: String = "mena"
var server_region_id: String = "mena"
var connected_region_id: String = ""
var region_verified: bool = false
var _queue_elapsed: float = 0.0
var _server_peer: ENetMultiplayerPeer
var _state_send_timer: float = 0.0
var _server_states: Dictionary = {}
var _last_state_time: Dictionary = {}
var _last_state_packet_time: Dictionary = {}
var _rejected_state_packet_count: int = 0
var _server_position_history: Dictionary = {}
var _peer_rtt_ms: Dictionary = {}
var _server_rtt_probe_timer: float = 0.0
var _server_rtt_probe_sequence: int = 0
var _server_rtt_pending: Dictionary = {}
var _client_states: Dictionary = {}
var _local_input_sequence: int = 0
var _last_acknowledged_input_sequence: int = 0
var _invalid_input_ack_count: int = 0
var _prediction_history_miss_count: int = 0
var _local_prediction_history: Array[Dictionary] = []
var _server_snapshot_sequence: int = 0
var _server_combat: Dictionary = {}
var _last_shot_time: Dictionary = {}
var _server_weapon_bloom: Dictionary = {}
var _server_weapon_bloom_time: Dictionary = {}
# Monotonic per-client shot request IDs prevent a retransmitted RPC from firing twice.
var _last_shot_request_sequence: Dictionary = {}
var _client_shot_request_sequence: int = 0
# Server-side counters make authoritative hit-registration behavior observable.
var _combat_network_metrics: Dictionary = {"requests_received": 0, "requests_accepted": 0, "unauthorized_rejected": 0, "replay_rejected": 0, "cadence_rejected": 0, "dead_or_wrong_weapon_rejected": 0, "empty_ammo_rejected": 0, "hits_registered": 0, "shots_missed": 0, "history_unavailable_rejected": 0, "rewind_evaluations": 0, "projectile_simulations": 0, "projectile_terrain_blocked": 0, "projectile_hits": 0}
var _server_reload_finish: Dictionary = {}
# Monotonic server-owned combat event stream; clients discard replayed/out-of-order events.
var _combat_event_sequence: int = 0
var _last_combat_event_sequence: int = 0
var _spectator_targets: Dictionary = {}
var _bot_ai_timer: float = 0.0
var _bot_next_id: int = -1
var _bot_shot_time: Dictionary = {}
var _server_bots: Dictionary = {}
var _authenticated_accounts: Dictionary = {}
var _peer_account_ids: Dictionary = {}

# Match-end progression is assembled only by the authoritative server. The
# account API key and URL are read from the server process environment; neither
# value is ever sent to a client.
var _match_id: String = ""
var _match_accounts_by_peer: Dictionary = {}
var _match_kills_by_peer: Dictionary = {}
var _match_assists_by_peer: Dictionary = {}
var _match_shots_by_peer: Dictionary = {}
var _match_hits_by_peer: Dictionary = {}
var _match_damage_by_peer: Dictionary = {}
var _match_damage_contributions_by_victim: Dictionary = {}
var _match_placements_by_peer: Dictionary = {}
var _match_alive_count: int = 0
var _match_result_reported: bool = false
var _match_closed: bool = false
var _progress_http: HTTPRequest
var _progress_retry_timer: Timer
var _progress_payload: Dictionary = {}
var _progress_retry_count: int = 0
var network_rtt_ms: float = -1.0
var network_jitter_ms: float = 0.0
var network_packet_loss_percent: float = 0.0
var _quality_probe_timer: float = 0.0
var _quality_probe_sequence: int = 0
var _quality_pending: Dictionary = {}
var _quality_sent_count: int = 0
var _quality_lost_count: int = 0
var _quality_last_rtt_ms: float = -1.0
var _disconnect_sweep_timer: float = 0.0
var _disconnected_accounts: Dictionary = {}
var _auto_reconnect_pending: bool = false
var _auto_reconnect_attempts: int = 0
var _match_elapsed: float = 0.0
var _safe_zone_last_broadcast: float = -1.0
var _safe_zone_circles: Array = []
var _safe_zone_damage_timer: float = 0.0

# Server-owned loot and match inventory. Clients submit IDs only; positions and
# item quantities are always selected/validated by the server.
const LOOT_PICKUP_DISTANCE := 3.25
const MAX_INVENTORY_SLOTS := 24
const MAX_STACK_PER_ITEM := 250
const SERVER_ITEM_IDS := [
	"rifle", "pistol", "shotgun", "smg", "sniper",
	"backpack_small", "backpack_large", "rifle_ammo", "pistol_ammo",
	"shotgun_shells", "medkit", "heat_injector", "rare_key",
	"mech_interference_key"
]
var _server_loot: Dictionary = {}
var _client_loot: Dictionary = {}
var _server_inventory: Dictionary = {}
var _server_loadouts: Dictionary = {}
var _client_inventory: Dictionary = {}
var _client_loadouts: Dictionary = {}
var _next_loot_id: int = 1

func _ready() -> void:
	_setup_progress_reporter()
	if not MatchmakingClient.reconnect_finished.is_connected(_on_reconnect_allocation):
		MatchmakingClient.reconnect_finished.connect(_on_reconnect_allocation)
	_process_command_line()

func _setup_progress_reporter() -> void:
	_progress_http = HTTPRequest.new()
	_progress_http.name = "MatchProgressReporter"
	_progress_http.timeout = 12.0
	add_child(_progress_http)
	_progress_http.request_completed.connect(_on_progress_request_completed)
	_progress_retry_timer = Timer.new()
	_progress_retry_timer.name = "MatchProgressRetry"
	_progress_retry_timer.one_shot = true
	add_child(_progress_retry_timer)
	_progress_retry_timer.timeout.connect(_retry_progress_submission)

func _process(delta: float) -> void:
	if is_server:
		_process_disconnect_grace(delta)
		_process_server_rtt_probes(delta)
		if not match_started and not _match_closed and not human_peer_ids.is_empty():
			_queue_elapsed += delta
			if human_peer_ids.size() >= MAX_PLAYERS or _queue_elapsed >= QUEUE_SECONDS:
				_allocate_match()
		elif match_started:
			_match_elapsed += delta
			_process_server_reloads()
			_bot_ai_timer += delta
			if _bot_ai_timer >= 0.20:
				var bot_step := minf(_bot_ai_timer, 0.5)
				_bot_ai_timer = 0.0
				_process_server_bots(bot_step)
			_state_send_timer += delta
			if _state_send_timer >= STATE_SEND_INTERVAL:
				_state_send_timer = 0.0
				_broadcast_authoritative_states()
				_broadcast_safe_zone_snapshot()
			_safe_zone_damage_timer += delta
			if _safe_zone_damage_timer >= 0.5:
				var zone_step := _safe_zone_damage_timer
				_safe_zone_damage_timer = 0.0
				_process_server_safe_zone_damage(zone_step)
	else:
		_process_network_quality(delta)

func _process_command_line() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg == "--server":
			is_dedicated_server = true
		elif arg.begins_with("--port="):
			listen_port = clampi(arg.trim_prefix("--port=").to_int(), 1, 65535)
		elif arg.begins_with("--region="):
			server_region_id = arg.trim_prefix("--region=").to_lower()
	if is_dedicated_server:
		var server_error := start_dedicated_server(listen_port, server_region_id)
		if server_error == OK:
			call_deferred("_load_server_scene")

func _load_server_scene() -> void:
	get_tree().change_scene_to_file("res://server/server_main.tscn")

func start_dedicated_server(port: int = DEFAULT_PORT, region_id: String = "mena") -> Error:
	listen_port = clampi(port, 1, 65535)
	server_region_id = region_id.strip_edges().to_lower()
	if RegionDirectory.get_region(server_region_id).is_empty():
		_emit_status("معرّف المنطقة غير صالح: %s" % server_region_id)
		return ERR_INVALID_PARAMETER
	_server_peer = ENetMultiplayerPeer.new()
	var err := _server_peer.create_server(listen_port, MAX_PLAYERS)
	if err != OK:
		_emit_status("تعذر تشغيل الخادم: %s" % error_string(err))
		return err
	multiplayer.multiplayer_peer = _server_peer
	multiplayer.peer_connected.connect(_on_peer_connected)
	multiplayer.peer_disconnected.connect(_on_peer_disconnected)
	is_server = true
	connected = true
	_load_pending_progress_payload()
	_emit_status("خادم %s جاهز على المنفذ UDP %d — السعة %d لاعباً" % [server_region_id.to_upper(), listen_port, MAX_PLAYERS])
	return OK

func connect_to_matchmaking(address: String, port: int = DEFAULT_PORT, region_id: String = "mena") -> Error:
	if connected:
		return ERR_ALREADY_IN_USE
	selected_region_id = region_id.strip_edges().to_lower()
	if not AuthClient.is_authenticated_for(selected_region_id):
		_emit_status("سجّل الدخول إلى حساب %s أولاً." % selected_region_id.to_upper())
		return ERR_UNAUTHORIZED
	if RegionDirectory.get_region(selected_region_id).is_empty():
		return ERR_INVALID_PARAMETER
	server_address = address.strip_edges()
	if not MatchmakingClient._valid_server_host(server_address):
		return ERR_INVALID_PARAMETER
	if port < 1 or port > 65535:
		return ERR_INVALID_PARAMETER
	listen_port = port
	var client := ENetMultiplayerPeer.new()
	var err := client.create_client(server_address, listen_port)
	if err != OK:
		_emit_status("تعذر إنشاء الاتصال: %s" % error_string(err))
		return err
	multiplayer.multiplayer_peer = client
	multiplayer.connected_to_server.connect(_on_connected_to_server)
	multiplayer.connection_failed.connect(_on_connection_failed)
	multiplayer.server_disconnected.connect(_on_server_disconnected)
	_emit_status("جارٍ الاتصال بالخادم %s:%d..." % [server_address, listen_port])
	return OK

func disconnect_from_server() -> void:
	if multiplayer.multiplayer_peer != null:
		multiplayer.multiplayer_peer.close()
		multiplayer.multiplayer_peer = null
	connected = false
	queued = false
	match_started = false
	region_verified = false
	connected_region_id = ""
	human_peer_ids.clear()
	bot_slots = 0
	_queue_elapsed = 0.0
	_server_states.clear()
	_last_state_time.clear()
	_last_state_packet_time.clear()
	_rejected_state_packet_count = 0
	_server_position_history.clear()
	_peer_rtt_ms.clear()
	_server_rtt_pending.clear()
	_state_send_timer = 0.0
	_client_states.clear()
	_local_input_sequence = 0
	_last_acknowledged_input_sequence = 0
	_invalid_input_ack_count = 0
	_prediction_history_miss_count = 0
	_local_prediction_history.clear()
	_server_snapshot_sequence = 0
	_server_combat.clear()
	_server_inventory.clear()
	_server_loadouts.clear()
	_client_inventory.clear()
	_client_loadouts.clear()
	_server_loot.clear()
	_client_loot.clear()
	_next_loot_id = 1
	_last_shot_time.clear()
	_server_weapon_bloom.clear()
	_server_weapon_bloom_time.clear()
	_last_shot_request_sequence.clear()
	_client_shot_request_sequence = 0
	_combat_network_metrics = {"requests_received": 0, "requests_accepted": 0, "unauthorized_rejected": 0, "replay_rejected": 0, "cadence_rejected": 0, "dead_or_wrong_weapon_rejected": 0, "empty_ammo_rejected": 0, "hits_registered": 0, "shots_missed": 0, "history_unavailable_rejected": 0, "rewind_evaluations": 0, "projectile_simulations": 0, "projectile_terrain_blocked": 0, "projectile_hits": 0}
	_server_reload_finish.clear()
	_combat_event_sequence = 0
	_last_combat_event_sequence = 0
	_spectator_targets.clear()
	_server_bots.clear()
	_authenticated_accounts.clear()
	_peer_account_ids.clear()
	_disconnected_accounts.clear()
	_quality_pending.clear()
	_auto_reconnect_pending = false
	network_rtt_ms = -1.0
	network_jitter_ms = 0.0
	network_packet_loss_percent = 0.0
	_quality_sent_count = 0
	_quality_lost_count = 0
	_quality_last_rtt_ms = -1.0
	_bot_shot_time.clear()
	_bot_ai_timer = 0.0
	_bot_next_id = -1
	_emit_status("تم قطع الاتصال")

func _on_connected_to_server() -> void:
	connected = true
	queued = false
	region_verified = false
	_quality_pending.clear()
	_quality_sent_count = 0
	_quality_lost_count = 0
	network_rtt_ms = -1.0
	network_jitter_ms = 0.0
	network_packet_loss_percent = 0.0
	_emit_status("تم الاتصال بالشبكة — جارٍ التحقق من السيرفر الإقليمي %s..." % selected_region_id.to_upper())
	_rpc_validate_region.rpc_id(1, selected_region_id, AuthClient.access_token)

func _on_connection_failed() -> void:
	connected = false
	region_verified = false
	queued = false
	_quality_pending.clear()
	if not _auto_reconnect_pending:
		_auto_reconnect_attempts += 1
		if _auto_reconnect_attempts < 10:
			_auto_reconnect_pending = true
			if MatchmakingClient.reconnect_to_reserved_match() == OK:
				_emit_status("تعذر الاتصال بالخادم مؤقتاً — جارٍ استرجاع نفس المباراة...")
				return
			_auto_reconnect_pending = false
	_emit_status("فشل الاتصال. تحقق من عنوان الخادم والمنفذ والإنترنت.")

func _on_server_disconnected() -> void:
	connected = false
	region_verified = false
	connected_region_id = ""
	queued = false
	match_started = false
	_quality_pending.clear()
	_quality_probe_timer = 0.0
	_emit_status("انقطع الاتصال بالخادم — جارٍ محاولة استرجاع نفس المباراة...")
	_auto_reconnect_pending = true
	_auto_reconnect_attempts = 0
	if MatchmakingClient.reconnect_to_reserved_match() != OK:
		_auto_reconnect_pending = false
		_emit_status("انقطع الاتصال بالخادم. أعد المحاولة من قائمة الاتصال.")

func _on_reconnect_allocation(success: bool, message: String, allocation: Dictionary) -> void:
	if not _auto_reconnect_pending:
		return
	_auto_reconnect_pending = false
	if not success:
		_auto_reconnect_attempts += 1
		if _auto_reconnect_attempts < 10:
			_emit_status("تعذر الاسترجاع مؤقتاً — إعادة المحاولة %d/10" % _auto_reconnect_attempts)
			_auto_reconnect_pending = true
			_retry_reconnect_after_delay()
		else:
			_emit_status("تعذر استرجاع المباراة بعد عدة محاولات: %s" % message)
		return
	var host := str(allocation.get("host", ""))
	var port := int(allocation.get("port", DEFAULT_PORT))
	var region := str(allocation.get("region", ""))
	_match_id = str(allocation.get("match_id", ""))
	var err := connect_to_matchmaking(host, port, region)
	if err != OK:
		_emit_status("تم العثور على المباراة لكن فشل الاتصال بها: %s" % error_string(err))
	else:
		_emit_status("%s — جارٍ إعادة الاتصال" % message)

func _retry_reconnect_after_delay() -> void:
	await get_tree().create_timer(3.0).timeout
	if not _auto_reconnect_pending:
		return
	if MatchmakingClient.reconnect_to_reserved_match() != OK:
		_auto_reconnect_attempts += 1
		if _auto_reconnect_attempts < 10:
			_retry_reconnect_after_delay()
		else:
			_auto_reconnect_pending = false
			_emit_status("انتهت محاولات استرجاع المباراة. أعد المحاولة يدوياً.")

func _process_network_quality(delta: float) -> void:
	if not connected or not region_verified or multiplayer.multiplayer_peer == null:
		return
	_quality_probe_timer += delta
	var now_ms := Time.get_ticks_msec()
	for sequence: Variant in _quality_pending.keys():
		if now_ms - int(_quality_pending[sequence]) >= int(QUALITY_PROBE_TIMEOUT * 1000.0):
			_quality_pending.erase(sequence)
			_quality_lost_count += 1
			_update_packet_loss()
	if _quality_probe_timer < QUALITY_PROBE_INTERVAL:
		return
	_quality_probe_timer = 0.0
	_quality_probe_sequence += 1
	_quality_sent_count += 1
	_quality_pending[_quality_probe_sequence] = now_ms
	_rpc_quality_probe.rpc_id(1, _quality_probe_sequence)

func _update_packet_loss() -> void:
	if _quality_sent_count <= 0:
		return
	network_packet_loss_percent = (float(_quality_lost_count) / float(_quality_sent_count)) * 100.0
	network_quality_changed.emit(network_rtt_ms, network_jitter_ms, network_packet_loss_percent)

@rpc("any_peer", "unreliable", "call_remote")
func _rpc_quality_probe(sequence: int) -> void:
	if not is_server:
		return
	var peer_id := multiplayer.get_remote_sender_id()
	if not _peer_account_ids.has(peer_id):
		return
	_rpc_quality_probe_reply.rpc_id(peer_id, sequence)

@rpc("authority", "unreliable", "call_remote")
func _rpc_quality_probe_reply(sequence: int) -> void:
	if is_server:
		return
	if not _quality_pending.has(sequence):
		return
	var sent_at := int(_quality_pending[sequence])
	_quality_pending.erase(sequence)
	var measured := float(Time.get_ticks_msec() - sent_at)
	if network_rtt_ms < 0.0:
		network_rtt_ms = measured
	else:
		var difference := absf(measured - network_rtt_ms)
		network_jitter_ms = lerpf(network_jitter_ms, difference, 0.25)
		network_rtt_ms = lerpf(network_rtt_ms, measured, 0.2)
	network_quality_changed.emit(network_rtt_ms, network_jitter_ms, network_packet_loss_percent)

func _process_disconnect_grace(delta: float) -> void:
	if _disconnected_accounts.is_empty():
		return
	_disconnect_sweep_timer += delta
	if _disconnect_sweep_timer < 0.5:
		return
	_disconnect_sweep_timer = 0.0
	var now := Time.get_ticks_msec() / 1000.0
	for account_id: Variant in _disconnected_accounts.keys():
		var record: Dictionary = _disconnected_accounts[account_id]
		if now < float(record.get("expires_at", 0.0)):
			continue
		var old_peer_id := int(record.get("peer_id", 0))
		_disconnected_accounts.erase(account_id)
		if match_started and _match_accounts_by_peer.has(old_peer_id) and not bool(record.get("eliminated", false)):
			var combat: Dictionary = _server_combat.get(old_peer_id, {})
			combat["alive"] = false
			combat["health"] = 0.0
			_server_combat[old_peer_id] = combat
			var state: Dictionary = _server_states.get(old_peer_id, {})
			state["alive"] = false
			_server_states[old_peer_id] = state
			_record_match_elimination(old_peer_id, 0)
			_check_match_completion()

func _on_peer_connected(_peer_id: int) -> void:
	# Human peers are not admitted to matchmaking until their selected region
	# has been checked against this dedicated server's configured region.
	pass

@rpc("any_peer", "reliable", "call_remote")
func _rpc_validate_region(requested_region_id: String, access_token: String) -> void:
	if not is_server:
		return
	var peer_id := multiplayer.get_remote_sender_id()
	var requested := requested_region_id.strip_edges().to_lower()
	if access_token.length() > 4096:
		if _server_peer != null:
			_server_peer.disconnect_peer(peer_id)
		return
	var claims := _verify_account_token(access_token)
	var account_id := str(claims.get("sub", ""))
	var rejection_reason := ""
	if RegionDirectory.get_region(requested).is_empty() or requested != server_region_id:
		rejection_reason = "اخترت منطقة لا تطابق هذا الخادم."
	elif claims.is_empty() or account_id.is_empty() or str(claims.get("region", "")) != server_region_id:
		rejection_reason = "الحساب غير صالح أو انتهت جلسته أو لا ينتمي إلى هذه المنطقة. سجّل الدخول مجدداً."
	elif _authenticated_accounts.has(account_id):
		rejection_reason = "هذا الحساب متصل بالفعل بهذا الخادم."
	elif match_started and (not _disconnected_accounts.has(account_id) or Time.get_ticks_msec() / 1000.0 >= float(_disconnected_accounts.get(account_id, {}).get("expires_at", 0.0))):
		rejection_reason = "انتهت مهلة استرجاع المباراة."
	elif _match_closed or (not match_started and human_peer_ids.size() >= MAX_PLAYERS):
		rejection_reason = "الخادم ممتلئ أو بدأت المباراة بالفعل."
	var accepted := rejection_reason.is_empty()
	_rpc_region_validation_result.rpc_id(peer_id, accepted, server_region_id, rejection_reason, match_started)
	if not accepted:
		if _server_peer != null:
			_server_peer.disconnect_peer(peer_id)
		return
	_authenticated_accounts[account_id] = peer_id
	_peer_account_ids[peer_id] = account_id
	if _disconnected_accounts.has(account_id):
		if not _restore_disconnected_player(peer_id, account_id, str(claims.get("username", "Player"))):
			_authenticated_accounts.erase(account_id)
			_peer_account_ids.erase(peer_id)
			if _server_peer != null:
				_server_peer.disconnect_peer(peer_id)
	else:
		_register_verified_peer(peer_id, account_id, str(claims.get("username", "Player")))

func _verify_account_token(token: String) -> Dictionary:
	var secret := OS.get_environment("FELLAGUE_AUTH_SECRET")
	if secret.to_utf8_buffer().size() < 32 or token.is_empty():
		return {}
	var parts := token.split(".")
	if parts.size() != 3:
		return {}
	var header_text := parts[0].replace("-", "+").replace("_", "/")
	while header_text.length() % 4 != 0:
		header_text += "="
	var header_variant: Variant = JSON.parse_string(Marshalls.base64_to_raw(header_text).get_string_from_utf8())
	if not header_variant is Dictionary:
		return {}
	var token_header: Dictionary = header_variant
	if str(token_header.get("alg", "")) != "HS256" or str(token_header.get("typ", "")) != "JWT":
		return {}
	var signing_input := parts[0] + "." + parts[1]
	var signature_text := parts[2].replace("-", "+").replace("_", "/")
	while signature_text.length() % 4 != 0:
		signature_text += "="
	var supplied_signature := Marshalls.base64_to_raw(signature_text)
	var crypto := Crypto.new()
	var expected_signature := crypto.hmac_digest(HashingContext.HASH_SHA256, secret.to_utf8_buffer(), signing_input.to_utf8_buffer())
	if not crypto.constant_time_compare(expected_signature, supplied_signature):
		return {}
	var payload_text := parts[1].replace("-", "+").replace("_", "/")
	while payload_text.length() % 4 != 0:
		payload_text += "="
	var payload_variant: Variant = JSON.parse_string(Marshalls.base64_to_raw(payload_text).get_string_from_utf8())
	if not payload_variant is Dictionary:
		return {}
	var claims: Dictionary = payload_variant
	if str(claims.get("iss", "")) != "fellague-world-auth" or str(claims.get("aud", "")) != "fellague-world":
		return {}
	if int(claims.get("exp", 0)) <= int(Time.get_unix_time_from_system()):
		return {}
	if str(claims.get("region", "")) != server_region_id or str(claims.get("sub", "")).is_empty():
		return {}
	return claims

func _register_verified_peer(peer_id: int, account_id: String, username: String) -> void:
	if match_started or human_peer_ids.size() >= MAX_PLAYERS:
		if _server_peer != null:
			_server_peer.disconnect_peer(peer_id)
		return
	if human_peer_ids.has(peer_id):
		return
	human_peer_ids.append(peer_id)
	human_peer_ids.sort()
	_server_states[peer_id] = {"position": Vector3.ZERO, "yaw": 0.0, "pitch": 0.0, "aiming": false, "stance": 0, "alive": true, "initialized": false, "account_id": account_id, "username": username}
	_server_position_history[peer_id] = []
	_peer_rtt_ms[peer_id] = -1.0
	_server_combat[peer_id] = {"health": 100.0, "alive": true, "ammo": {}, "reserve": {}, "team_id": 0}
	_server_inventory[peer_id] = {}
	_server_loadouts[peer_id] = {"weapon": "", "backpack": "backpack_small", "slot_capacity": 24, "health": 100.0, "max_health": 100.0}
	_last_state_time[peer_id] = Time.get_ticks_msec() / 1000.0
	_last_state_packet_time.erase(peer_id)
	_emit_status("سيرفر %s — في الانتظار: %d / %d لاعباً حقيقياً" % [server_region_id.to_upper(), human_peer_ids.size(), MAX_PLAYERS])

@rpc("authority", "reliable", "call_remote")
func _rpc_region_validation_result(accepted: bool, actual_region_id: String, rejection_reason: String, server_match_started: bool) -> void:
	if is_server:
		return
	if not accepted or actual_region_id != selected_region_id:
		region_verified = false
		connected_region_id = actual_region_id
		disconnect_from_server()
		var message := rejection_reason
		if message.is_empty():
			message = "رفض الاتصال: اخترت %s لكن الخادم ينتمي إلى %s" % [selected_region_id.to_upper(), actual_region_id.to_upper()]
		_emit_status(message)
		return
	region_verified = true
	connected_region_id = actual_region_id
	queued = not server_match_started
	match_started = server_match_started
	_emit_status("تم استرجاع اتصالك بالمباراة" if server_match_started else "اتصال ناجح بسيرفر %s — تمت إضافتك إلى قائمة الانتظار" % actual_region_id.to_upper())

func _on_peer_disconnected(peer_id: int) -> void:
	if not is_server:
		return
	VehicleReplication.remove_peer(peer_id)
	# Keep a short server-side combat snapshot so a real player can reconnect
	# to the same live match without being eliminated immediately.
	human_peer_ids.erase(peer_id)
	var account_id := str(_peer_account_ids.get(peer_id, ""))
	if not account_id.is_empty():
		_authenticated_accounts.erase(account_id)
		if match_started and _server_combat.has(peer_id) and bool(_server_combat[peer_id].get("alive", false)):
			_disconnected_accounts[account_id] = {
				"snapshot_version": 1,
				"account_id": account_id,
				"match_id": _match_id,
				"captured_at_ms": Time.get_ticks_msec(),
				"peer_id": peer_id,
				"expires_at": Time.get_ticks_msec() / 1000.0 + DISCONNECT_GRACE_SECONDS,
				"username": str(_server_states.get(peer_id, {}).get("username", "Player")),
				"state": _server_states.get(peer_id, {}).duplicate(true),
				"combat": _server_combat.get(peer_id, {}).duplicate(true),
				"inventory": _server_inventory.get(peer_id, {}).duplicate(true),
				"loadout": _server_loadouts.get(peer_id, {}).duplicate(true),
				"match_stats": _capture_player_match_stats(peer_id)
			}
	_peer_account_ids.erase(peer_id)
	_server_states.erase(peer_id)
	_server_position_history.erase(peer_id)
	_peer_rtt_ms.erase(peer_id)
	_server_combat.erase(peer_id)
	_server_inventory.erase(peer_id)
	_server_loadouts.erase(peer_id)
	_last_shot_time.erase(peer_id)
	_server_weapon_bloom.erase(peer_id)
	_server_weapon_bloom_time.erase(peer_id)
	_last_shot_request_sequence.erase(peer_id)
	_server_reload_finish.erase(peer_id)
	_spectator_targets.erase(peer_id)
	_last_state_time.erase(peer_id)
	_last_state_packet_time.erase(peer_id)
	if not match_started:
		_emit_status("غادر لاعب — الموجودون: %d" % human_peer_ids.size())

func _capture_player_match_stats(peer_id: int) -> Dictionary:
	return {
		"kills": int(_match_kills_by_peer.get(peer_id, 0)),
		"assists": int(_match_assists_by_peer.get(peer_id, 0)),
		"shots": int(_match_shots_by_peer.get(peer_id, 0)),
		"hits": int(_match_hits_by_peer.get(peer_id, 0)),
		"damage": float(_match_damage_by_peer.get(peer_id, 0.0)),
		"placement": int(_match_placements_by_peer.get(peer_id, 0))
	}

func _validate_disconnected_snapshot(record: Dictionary, account_id: String) -> bool:
	if int(record.get("snapshot_version", 0)) != 1:
		return false
	if str(record.get("account_id", "")) != account_id or str(record.get("match_id", "")) != _match_id:
		return false
	var state: Variant = record.get("state", null)
	var combat: Variant = record.get("combat", null)
	var inventory: Variant = record.get("inventory", null)
	var loadout: Variant = record.get("loadout", null)
	if not state is Dictionary or not combat is Dictionary or not inventory is Dictionary or not loadout is Dictionary:
		return false
	if not state.has("position") or not state.get("position") is Vector3:
		return false
	var position: Vector3 = state["position"]
	if not is_finite(position.x) or not is_finite(position.y) or not is_finite(position.z):
		return false
	if absf(position.x) > MAX_STATE_COORDINATE or absf(position.y) > MAX_STATE_COORDINATE or absf(position.z) > MAX_STATE_COORDINATE:
		return false
	var health := float(combat.get("health", -1.0))
	if not is_finite(health) or health < 0.0 or health > 100.0 or not bool(combat.get("alive", false)):
		return false
	for item_id: Variant in inventory.keys():
		if not SERVER_ITEM_IDS.has(str(item_id)):
			return false
		var amount := int(inventory[item_id])
		if amount < 0 or amount > MAX_STACK_PER_ITEM:
			return false
	var weapon := str(loadout.get("weapon", ""))
	if not weapon.is_empty() and not SERVER_WEAPONS.has(weapon):
		return false
	return true

func _restore_disconnected_player(peer_id: int, account_id: String, username: String) -> bool:
	var record: Dictionary = _disconnected_accounts.get(account_id, {})
	if record.is_empty() or Time.get_ticks_msec() / 1000.0 >= float(record.get("expires_at", 0.0)):
		_disconnected_accounts.erase(account_id)
		return false
	if not _validate_disconnected_snapshot(record, account_id):
		return false
	var old_peer_id := int(record.get("peer_id", 0))
	var state: Dictionary = record["state"].duplicate(true)
	state["username"] = username
	var combat: Dictionary = record["combat"].duplicate(true)
	_server_states[peer_id] = state
	_server_position_history[peer_id] = []
	_peer_rtt_ms[peer_id] = -1.0
	_server_combat[peer_id] = combat
	_server_inventory[peer_id] = record["inventory"].duplicate(true)
	_server_loadouts[peer_id] = record["loadout"].duplicate(true)
	_last_state_time[peer_id] = Time.get_ticks_msec() / 1000.0
	_last_state_packet_time.erase(peer_id)
	human_peer_ids.append(peer_id)
	human_peer_ids.sort()
	if _match_accounts_by_peer.has(old_peer_id):
		_match_accounts_by_peer[peer_id] = _match_accounts_by_peer[old_peer_id]
		_match_accounts_by_peer.erase(old_peer_id)
	var stats: Dictionary = record.get("match_stats", {})
	_match_kills_by_peer[peer_id] = int(stats.get("kills", _match_kills_by_peer.get(old_peer_id, 0)))
	_match_assists_by_peer[peer_id] = int(stats.get("assists", _match_assists_by_peer.get(old_peer_id, 0)))
	_match_shots_by_peer[peer_id] = int(stats.get("shots", _match_shots_by_peer.get(old_peer_id, 0)))
	_match_hits_by_peer[peer_id] = int(stats.get("hits", _match_hits_by_peer.get(old_peer_id, 0)))
	_match_damage_by_peer[peer_id] = float(stats.get("damage", _match_damage_by_peer.get(old_peer_id, 0.0)))
	_match_placements_by_peer[peer_id] = int(stats.get("placement", _match_placements_by_peer.get(old_peer_id, 0)))
	for stat_map in [_match_kills_by_peer, _match_assists_by_peer, _match_shots_by_peer, _match_hits_by_peer, _match_damage_by_peer, _match_placements_by_peer]:
		if old_peer_id != peer_id:
			stat_map.erase(old_peer_id)
	for victim_key in _match_damage_contributions_by_victim.keys():
		var contributions: Dictionary = _match_damage_contributions_by_victim[victim_key]
		if contributions.has(str(old_peer_id)):
			contributions[str(peer_id)] = contributions[str(old_peer_id)]
			contributions.erase(str(old_peer_id))
			_match_damage_contributions_by_victim[victim_key] = contributions
	_disconnected_accounts.erase(account_id)
	_send_player_inventory(peer_id)
	_send_authoritative_restore_snapshot(peer_id, account_id)
	_emit_status("عاد لاعب حقيقي إلى نفس المباراة مع استعادة الحالة الكاملة — %s" % username)
	return true

func _send_authoritative_restore_snapshot(peer_id: int, account_id: String) -> void:
	if not is_server or not _server_states.has(peer_id) or not _server_combat.has(peer_id):
		return
	var payload := {
		"snapshot_version": 1,
		"match_id": _match_id,
		"account_id": account_id,
		"state": _server_states[peer_id].duplicate(true),
		"combat": _server_combat[peer_id].duplicate(true),
		"inventory": _server_inventory.get(peer_id, {}).duplicate(true),
		"loadout": _server_loadouts.get(peer_id, {}).duplicate(true),
		"server_time_ms": Time.get_ticks_msec()
	}
	_rpc_receive_authoritative_restore.rpc_id(peer_id, payload)

@rpc("authority", "reliable", "call_remote")
func _rpc_receive_authoritative_restore(payload: Dictionary) -> void:
	if is_server or not region_verified or not match_started:
		return
	if int(payload.get("snapshot_version", 0)) != 1 or str(payload.get("match_id", "")) != _match_id:
		return
	var state: Variant = payload.get("state", null)
	var combat: Variant = payload.get("combat", null)
	if not state is Dictionary or not combat is Dictionary or not state.get("position") is Vector3:
		return
	_client_states[multiplayer.get_unique_id()] = state.duplicate(true)
	_client_inventory = payload.get("inventory", {}).duplicate(true)
	_client_loadouts[multiplayer.get_unique_id()] = payload.get("loadout", {}).duplicate(true)
	authoritative_player_state_restored.emit(payload.duplicate(true))
	player_inventory_changed.emit(multiplayer.get_unique_id(), _client_inventory.duplicate(true))
	player_loadout_changed.emit(multiplayer.get_unique_id(), _client_loadouts[multiplayer.get_unique_id()].duplicate(true))

func _initialize_safe_zone() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(_match_id)
	var center := Vector2(rng.randf_range(-120.0, 120.0), rng.randf_range(-120.0, 120.0))
	var radius := 9000.0
	_safe_zone_circles = [[center, radius]]
	for phase: Array in SAFE_ZONE_PHASES:
		var next_radius := float(phase[0])
		var slack := minf(maxf(radius - next_radius, 0.0) * 0.18, 1100.0)
		center += Vector2.from_angle(rng.randf() * TAU) * rng.randf() * slack
		radius = next_radius
		_safe_zone_circles.append([center, radius])

func _server_safe_zone_state(t: float) -> Dictionary:
	var clock := maxf(t - 20.0, 0.0)
	for k in SAFE_ZONE_PHASES.size():
		var from: Array = _safe_zone_circles[k]
		var to: Array = _safe_zone_circles[k + 1]
		var phase: Array = SAFE_ZONE_PHASES[k]
		if clock < float(phase[1]):
			return {"center": from[0], "radius": float(from[1]), "next_center": to[0],
				"next_radius": float(to[1]), "damage": 0.0 if k == 0 else float(SAFE_ZONE_PHASES[k - 1][3]),
				"status": "waiting", "timer": float(phase[1]) - clock}
		clock -= float(phase[1])
		if clock < float(phase[2]):
			var factor := clock / float(phase[2])
			return {"center": (from[0] as Vector2).lerp(to[0] as Vector2, factor),
				"radius": lerpf(float(from[1]), float(to[1]), factor),
				"next_center": to[0], "next_radius": float(to[1]),
				"damage": float(phase[3]), "status": "moving", "timer": float(phase[2]) - clock}
		clock -= float(phase[2])
	var last: Array = _safe_zone_circles[_safe_zone_circles.size() - 1]
	return {"center": last[0], "radius": float(last[1]), "next_center": last[0],
		"next_radius": float(last[1]), "damage": float(SAFE_ZONE_PHASES[-1][3]),
		"status": "final", "timer": 0.0}

func _broadcast_safe_zone_snapshot() -> void:
	if not match_started or _safe_zone_circles.is_empty():
		return
	if _match_elapsed - _safe_zone_last_broadcast < 1.0:
		return
	_safe_zone_last_broadcast = _match_elapsed
	var state := _server_safe_zone_state(_match_elapsed)
	_rpc_receive_safe_zone_snapshot.rpc(state)

@rpc("authority", "call_local", "reliable")
func _rpc_receive_safe_zone_snapshot(snapshot: Dictionary) -> void:
	if is_server:
		return
	var center: Variant = snapshot.get("center", null)
	var next_center: Variant = snapshot.get("next_center", null)
	if not center is Vector2 or not next_center is Vector2:
		return
	safe_zone_snapshot_received.emit({
		"center": center,
		"radius": clampf(float(snapshot.get("radius", 9000.0)), 500.0, 9000.0),
		"next_center": next_center,
		"next_radius": clampf(float(snapshot.get("next_radius", 9000.0)), 500.0, 9000.0),
		"damage": clampf(float(snapshot.get("damage", 0.0)), 0.0, 14.0),
		"status": str(snapshot.get("status", "waiting")),
		"timer": maxf(float(snapshot.get("timer", 0.0)), 0.0)
	})

func _process_server_safe_zone_damage(step_seconds: float) -> void:
	if not match_started or _safe_zone_circles.is_empty():
		return
	var state := _server_safe_zone_state(_match_elapsed)
	var damage_per_second := float(state["damage"])
	if damage_per_second <= 0.0:
		return
	var center: Vector2 = state["center"]
	var radius := float(state["radius"])
	for peer_key in _server_combat.keys():
		var peer_id := int(peer_key)
		var combat: Dictionary = _server_combat[peer_key]
		if not bool(combat.get("alive", false)):
			continue
		var player_state: Dictionary = _server_states.get(peer_id, {})
		var position: Variant = player_state.get("position", null)
		if not position is Vector3:
			continue
		var flat := Vector2(position.x, position.z)
		if flat.distance_to(center) <= radius:
			continue
		var health_before := maxf(0.0, float(combat.get("health", 100.0)))
		var health_after := maxf(0.0, health_before - damage_per_second * step_seconds)
		combat["health"] = health_after
		combat["alive"] = health_after > 0.0
		_server_combat[peer_id] = combat
		if health_after <= 0.0:
			_finalize_player_elimination(peer_id, 0, "storm")

func _allocate_match() -> void:
	if match_started or _match_closed or human_peer_ids.is_empty():
		return
	match_started = true
	queued = false
	_match_id = "%s_%d_%d_%d" % [server_region_id, int(Time.get_unix_time_from_system()), OS.get_process_id(), randi()]
	_match_elapsed = 0.0
	_safe_zone_last_broadcast = -1.0
	_safe_zone_damage_timer = 0.0
	_initialize_safe_zone()
	_match_accounts_by_peer.clear()
	_match_kills_by_peer.clear()
	_match_assists_by_peer.clear()
	_match_shots_by_peer.clear()
	_match_hits_by_peer.clear()
	_match_damage_by_peer.clear()
	_match_damage_contributions_by_victim.clear()
	_match_placements_by_peer.clear()
	_match_result_reported = false
	_progress_payload.clear()
	_progress_retry_count = 0
	var humans := human_peer_ids.size()
	for peer_id: int in human_peer_ids:
		var account_id := str(_peer_account_ids.get(peer_id, ""))
		if not account_id.is_empty():
			_match_accounts_by_peer[peer_id] = account_id
			_match_kills_by_peer[peer_id] = 0
			_match_assists_by_peer[peer_id] = 0
			_match_shots_by_peer[peer_id] = 0
			_match_hits_by_peer[peer_id] = 0
			_match_damage_by_peer[peer_id] = 0.0
	_match_alive_count = humans
	for index in human_peer_ids.size():
		var peer_id: int = human_peer_ids[index]
		var state: Dictionary = _server_states.get(peer_id, {})
		state["team_id"] = floori(float(index) / 4.0)
		_server_states[peer_id] = state
		var combat: Dictionary = _server_combat.get(peer_id, {})
		combat["team_id"] = int(state.get("team_id", 0))
		_server_combat[peer_id] = combat
	bot_slots = maxi(0, MAX_PLAYERS - humans)
	_match_alive_count += bot_slots
	_spawn_server_bots(bot_slots, humans)
	_emit_status("تم تكوين المباراة: %d لاعباً حقيقياً + %d بوت" % [humans, bot_slots])
	_seed_match_loot()
	_rpc_match_allocated.rpc(humans, bot_slots, human_peer_ids)
	_broadcast_loot_snapshot()
	for peer_id: int in human_peer_ids:
		_send_player_inventory(peer_id)

@rpc("authority", "call_local", "reliable")
func _rpc_match_allocated(human_count: int, bots: int, peer_ids: Array) -> void:
	match_started = true
	queued = false
	bot_slots = clampi(bots, 0, MAX_PLAYERS)
	human_peer_ids.clear()
	for id in peer_ids:
		human_peer_ids.append(int(id))
	match_allocated.emit(human_count, bot_slots, human_peer_ids.duplicate())
	_emit_status("تخصيص المباراة: %d لاعبين حقيقيين و%d بوت" % [human_count, bot_slots])


## Server-owned, bounded history. Only movement samples accepted by the server enter this buffer.
func _stance_hitbox_scale(stance: int) -> float:
	match stance:
		1: return 0.78
		2: return 0.46
		_: return 1.0

func _record_server_position_sample(peer_id: int, state: Dictionary, sample_time: float) -> void:
	var history: Array = _server_position_history.get(peer_id, [])
	history.append({
		"time": sample_time,
		"position": state.get("position", Vector3.ZERO),
		"yaw": float(state.get("yaw", 0.0)),
		"pitch": float(state.get("pitch", 0.0)),
		"stance": clampi(int(state.get("stance", 0)), 0, 2),
		"aiming": bool(state.get("aiming", false)),
		"horizontal_speed": maxf(0.0, float(state.get("horizontal_speed", 0.0))),
		"vertical_speed": float(state.get("vertical_speed", 0.0)),
		"locomotion_state": clampi(int(state.get("locomotion_state", 0)), 0, 2),
		"hitbox_height_scale": clampf(float(state.get("hitbox_height_scale", _stance_hitbox_scale(int(state.get("stance", 0))))), 0.40, 1.05)
	})
	while history.size() > HISTORY_MAX_SAMPLES:
		history.pop_front()
	while history.size() > 1 and sample_time - float(history[0].get("time", sample_time)) > HISTORY_WINDOW_SECONDS:
		history.pop_front()
	_server_position_history[peer_id] = history

func _historical_player_state(peer_id: int, wanted_time: float) -> Dictionary:
	var history: Array = _server_position_history.get(peer_id, [])
	if history.is_empty():
		return {"valid": false}
	var first: Dictionary = history[0]
	var last: Dictionary = history[-1]
	var first_time := float(first.get("time", wanted_time))
	var last_time := float(last.get("time", wanted_time))
	# Never silently rewind to an arbitrarily old edge sample. Small edge gaps are
	# tolerated because movement snapshots and shot RPCs do not arrive in lockstep.
	if wanted_time < first_time - HISTORY_MAX_EDGE_GAP_SECONDS:
		return {"valid": false, "reason": "older_than_history"}
	if wanted_time > last_time + HISTORY_MAX_LATEST_AGE_SECONDS:
		return {"valid": false, "reason": "history_stale"}
	if wanted_time <= first_time:
		return {"valid": true, "position": first.get("position", Vector3.ZERO), "yaw": first.get("yaw", 0.0), "pitch": first.get("pitch", 0.0), "stance": int(first.get("stance", 0)), "aiming": bool(first.get("aiming", false)), "horizontal_speed": float(first.get("horizontal_speed", 0.0)), "vertical_speed": float(first.get("vertical_speed", 0.0)), "locomotion_state": int(first.get("locomotion_state", 0)), "hitbox_height_scale": float(first.get("hitbox_height_scale", _stance_hitbox_scale(int(first.get("stance", 0))))), "sample_time": first_time}
	for index in range(1, history.size()):
		var newer: Dictionary = history[index]
		var older: Dictionary = history[index - 1]
		var newer_time := float(newer.get("time", wanted_time))
		if wanted_time <= newer_time:
			var older_time := float(older.get("time", newer_time))
			var span := maxf(0.001, newer_time - older_time)
			var weight := clampf((wanted_time - older_time) / span, 0.0, 1.0)
			return {"valid": true, "position": Vector3(older.get("position", Vector3.ZERO)).lerp(Vector3(newer.get("position", Vector3.ZERO)), weight), "yaw": lerp_angle(float(older.get("yaw", 0.0)), float(newer.get("yaw", 0.0)), weight), "pitch": lerpf(float(older.get("pitch", 0.0)), float(newer.get("pitch", 0.0)), weight), "stance": int(older.get("stance", 0)) if weight < 0.5 else int(newer.get("stance", 0)), "aiming": bool(older.get("aiming", false)) if weight < 0.5 else bool(newer.get("aiming", false)), "horizontal_speed": lerpf(float(older.get("horizontal_speed", 0.0)), float(newer.get("horizontal_speed", 0.0)), weight), "vertical_speed": lerpf(float(older.get("vertical_speed", 0.0)), float(newer.get("vertical_speed", 0.0)), weight), "locomotion_state": int(older.get("locomotion_state", 0)) if weight < 0.5 else int(newer.get("locomotion_state", 0)), "hitbox_height_scale": lerpf(float(older.get("hitbox_height_scale", 1.0)), float(newer.get("hitbox_height_scale", 1.0)), weight), "sample_time": wanted_time}
	return {"valid": true, "position": last.get("position", Vector3.ZERO), "yaw": last.get("yaw", 0.0), "pitch": last.get("pitch", 0.0), "stance": int(last.get("stance", 0)), "aiming": bool(last.get("aiming", false)), "horizontal_speed": float(last.get("horizontal_speed", 0.0)), "vertical_speed": float(last.get("vertical_speed", 0.0)), "locomotion_state": int(last.get("locomotion_state", 0)), "hitbox_height_scale": float(last.get("hitbox_height_scale", _stance_hitbox_scale(int(last.get("stance", 0))))), "sample_time": last_time}

func _process_server_rtt_probes(delta: float) -> void:
	if not match_started or multiplayer.multiplayer_peer == null:
		return
	_server_rtt_probe_timer += delta
	if _server_rtt_probe_timer < SERVER_RTT_PROBE_INTERVAL:
		return
	_server_rtt_probe_timer = 0.0
	_server_rtt_probe_sequence += 1
	var now_ms := Time.get_ticks_msec()
	for peer_id in human_peer_ids:
		_server_rtt_pending[peer_id] = {"sequence": _server_rtt_probe_sequence, "sent_ms": now_ms}
		_rpc_server_latency_probe.rpc_id(peer_id, _server_rtt_probe_sequence, now_ms)

@rpc("authority", "unreliable", "call_remote")
func _rpc_server_latency_probe(sequence: int, sent_ms: int) -> void:
	if is_server:
		return
	_rpc_server_latency_reply.rpc_id(1, sequence, sent_ms)

@rpc("any_peer", "unreliable", "call_remote")
func _rpc_server_latency_reply(sequence: int, sent_ms: int) -> void:
	if not is_server:
		return
	var peer_id := multiplayer.get_remote_sender_id()
	var pending: Dictionary = _server_rtt_pending.get(peer_id, {})
	if int(pending.get("sequence", -1)) != sequence or int(pending.get("sent_ms", -1)) != sent_ms:
		return
	_server_rtt_pending.erase(peer_id)
	_peer_rtt_ms[peer_id] = clampf(float(Time.get_ticks_msec() - sent_ms), 0.0, 2000.0)

func _is_finite_vector3(value: Vector3) -> bool:
	return is_finite(value.x) and is_finite(value.y) and is_finite(value.z)

## Client submits a movement sample. The server clamps displacement and angle values,
## then publishes only server-accepted states to every connected client.
func submit_local_state(position: Vector3, yaw: float, pitch: float, alive: bool = true, aiming: bool = false, stance: int = 0) -> void:
	if not connected or is_server or not match_started:
		return
	_local_input_sequence += 1
	_local_prediction_history.append({"sequence": _local_input_sequence, "position": position, "time_ms": Time.get_ticks_msec(), "yaw": yaw, "pitch": pitch})
	while _local_prediction_history.size() > 64:
		_local_prediction_history.pop_front()
	_rpc_submit_state.rpc_id(1, position, yaw, pitch, alive, _local_input_sequence, aiming, stance)

@rpc("any_peer", "unreliable", "call_remote")
func _rpc_submit_state(position: Vector3, yaw: float, pitch: float, alive: bool, input_sequence: int, aiming: bool, stance: int) -> void:
	if not is_server or not match_started:
		return
	var sender := multiplayer.get_remote_sender_id()
	if not human_peer_ids.has(sender) or not _server_states.has(sender):
		return
	var now := Time.get_ticks_msec() / 1000.0
	# Reject malformed/non-finite samples before any vector arithmetic or angle wrapping.
	if not _is_finite_vector3(position) or not is_finite(yaw) or not is_finite(pitch) or stance < 0 or stance > 2:
		_rejected_state_packet_count += 1
		return
	if absf(position.x) > MAX_STATE_COORDINATE or absf(position.z) > MAX_STATE_COORDINATE or position.y < -100.0 or position.y > 2000.0:
		_rejected_state_packet_count += 1
		return
	# The client normally sends at 20 Hz. A 120 Hz ceiling tolerates bursts and
	# high-refresh clients while preventing packet floods from driving server work.
	var previous_packet_time := float(_last_state_packet_time.get(sender, -1.0))
	if previous_packet_time >= 0.0 and now - previous_packet_time < MIN_STATE_PACKET_INTERVAL:
		_rejected_state_packet_count += 1
		return
	_last_state_packet_time[sender] = now
	var previous_time := float(_last_state_time.get(sender, now))
	var elapsed := clampf(now - previous_time, 0.0, 0.25)
	var state: Dictionary = _server_states[sender]
	var previous_input_sequence := int(state.get("last_input_sequence", 0))
	if input_sequence <= previous_input_sequence or input_sequence - previous_input_sequence > 4096:
		_rejected_state_packet_count += 1
		return
	var combat_guard: Dictionary = _server_combat.get(sender, {})
	if not bool(combat_guard.get("alive", false)):
		return
	var old_position: Vector3 = state.get("position", Vector3.ZERO)
	var target := position
	var first_authoritative_sample := not bool(state.get("initialized", false))
	if first_authoritative_sample:
		# First accepted sample establishes the authenticated spawn point. Bound it to
		# a generous world envelope; subsequent samples are movement-rate limited.
		if absf(target.x) > 10000.0 or absf(target.z) > 10000.0 or target.y < -100.0 or target.y > 2000.0:
			return
		state["initialized"] = true
	else:
		var displacement := target - old_position
		# Aim/stance are gameplay intents, but their movement penalties are enforced
		# here so a modified client cannot claim tight ADS/prone spread while sprinting.
		var movement_speed_limit := MAX_AUTH_MOVE_SPEED
		if stance == 2:
			movement_speed_limit = 0.6
		elif stance == 1:
			movement_speed_limit = 1.7
		elif aiming:
			movement_speed_limit = 2.8
		var max_distance := movement_speed_limit * maxf(elapsed, 0.05) + 0.35
		if displacement.length() > max_distance:
			target = old_position + displacement.normalized() * max_distance
		# Prevent impossible vertical teleporting while allowing plane/fall/chute phases.
		var vertical_delta := clampf(target.y - old_position.y, -MAX_AUTH_VERTICAL_SPEED * maxf(elapsed, 0.05) - 0.5, MAX_AUTH_VERTICAL_SPEED * maxf(elapsed, 0.05) + 0.5)
		target.y = old_position.y + vertical_delta
	var accepted_delta: Vector3 = target - old_position
	var sample_delta := maxf(elapsed, 0.001)
	var horizontal_speed := 0.0 if first_authoritative_sample else Vector2(accepted_delta.x, accepted_delta.z).length() / sample_delta
	var vertical_speed := 0.0 if first_authoritative_sample else accepted_delta.y / sample_delta
	var previous_stance := clampi(int(state.get("stance", 0)), 0, 2)
	var previous_scale := float(state.get("hitbox_height_scale", _stance_hitbox_scale(previous_stance)))
	var transition_from := float(state.get("stance_transition_from_scale", previous_scale))
	var transition_to := float(state.get("stance_transition_to_scale", _stance_hitbox_scale(previous_stance)))
	var transition_started := float(state.get("stance_transition_started_at", now))
	if stance != previous_stance:
		var previous_alpha := clampf((now - transition_started) / STANCE_HITBOX_TRANSITION_SECONDS, 0.0, 1.0)
		previous_scale = lerpf(transition_from, transition_to, previous_alpha)
		transition_from = previous_scale
		transition_to = _stance_hitbox_scale(stance)
		transition_started = now
	var transition_alpha := clampf((now - transition_started) / STANCE_HITBOX_TRANSITION_SECONDS, 0.0, 1.0)
	var hitbox_height_scale := lerpf(transition_from, transition_to, transition_alpha)
	var locomotion_state := 2 if absf(vertical_speed) >= AIRBORNE_ANIMATION_VERTICAL_SPEED else (1 if horizontal_speed >= 0.55 else 0)
	state["position"] = target
	state["yaw"] = wrapf(yaw, -PI, PI)
	state["pitch"] = clampf(pitch, -1.45, 1.45)
	state["aiming"] = aiming
	state["stance"] = stance
	state["horizontal_speed"] = minf(horizontal_speed, MAX_AUTH_MOVE_SPEED)
	state["vertical_speed"] = clampf(vertical_speed, -MAX_AUTH_VERTICAL_SPEED, MAX_AUTH_VERTICAL_SPEED)
	state["locomotion_state"] = locomotion_state
	state["hitbox_height_scale"] = hitbox_height_scale
	state["stance_transition_from_scale"] = transition_from
	state["stance_transition_to_scale"] = transition_to
	state["stance_transition_started_at"] = transition_started
	var authoritative_combat: Dictionary = _server_combat.get(sender, {})
	state["alive"] = bool(authoritative_combat.get("alive", true))
	state["last_input_sequence"] = maxi(int(state.get("last_input_sequence", 0)), input_sequence)
	_server_states[sender] = state
	_last_state_time[sender] = now
	_record_server_position_sample(sender, state, now)

## Projectile trajectory is evaluated by the server. Clients provide neither
## projectile positions nor impact times; only accepted server poses and RTT are used.
func _projectile_position(origin: Vector3, direction: Vector3, speed: float, gravity_scale: float, flight_time: float) -> Vector3:
	var velocity := direction * speed
	return origin + velocity * flight_time + Vector3.DOWN * (0.5 * 9.8 * gravity_scale * flight_time * flight_time)

func _build_authoritative_projectile_path(origin: Vector3, direction: Vector3, weapon_def: Dictionary) -> Array[Vector3]:
	var speed := maxf(1.0, float(weapon_def.get("projectile_speed", 800.0)))
	var max_range := maxf(1.0, float(weapon_def.get("range", 100.0)))
	var flight_time := max_range / speed
	var segment_count := clampi(ceili(max_range / 5.0), 1, 128)
	var path: Array[Vector3] = []
	for index in range(segment_count + 1):
		var sample_time := flight_time * float(index) / float(segment_count)
		path.append(_projectile_position(origin, direction, speed, float(weapon_def.get("gravity_scale", 1.0)), sample_time))
	return path

func _projectile_terrain_block_index(path: Array[Vector3]) -> int:
	for index in range(path.size() - 1):
		if _bot_terrain_blocks_shot(path[index], path[index + 1]):
			return index
	return -1

func _historical_player_velocity(peer_id: int) -> Vector3:
	var history: Array = _server_position_history.get(peer_id, [])
	if history.size() < 2:
		return Vector3.ZERO
	var older: Dictionary = history[history.size() - 2]
	var newer: Dictionary = history[history.size() - 1]
	var elapsed := float(newer.get("time", 0.0)) - float(older.get("time", 0.0))
	if elapsed < 0.01 or elapsed > 0.25:
		return Vector3.ZERO
	var velocity: Vector3 = (Vector3(newer.get("position", Vector3.ZERO)) - Vector3(older.get("position", Vector3.ZERO))) / elapsed
	if velocity.length() > MAX_AUTH_MOVE_SPEED:
		velocity = velocity.normalized() * MAX_AUTH_MOVE_SPEED
	return velocity

func _projectile_segment_distance(point: Vector3, segment_start: Vector3, segment_end: Vector3) -> Dictionary:
	var segment := segment_end - segment_start
	var length_squared := segment.length_squared()
	var weight := 0.0
	if length_squared > 0.0001:
		weight = clampf((point - segment_start).dot(segment) / length_squared, 0.0, 1.0)
	var closest := segment_start + segment * weight
	return {"distance": closest.distance_to(point), "weight": weight}


## Server-owned anatomical hit volumes. Positions are measured from the target's
## authoritative foot/root position; the client never supplies a hit zone.
## Convert a bind-pose rig coordinate into the server's historical root/yaw frame.
## Calibration source: assets/characters/player/body.glb (183-joint anatomical rig).
func _rig_hitbox_point(root: Vector3, yaw: float, local_point: Vector3, height_scale: float) -> Vector3:
	var right := Vector3(cos(yaw), 0.0, -sin(yaw))
	var forward := Vector3(sin(yaw), 0.0, cos(yaw))
	return root + right * local_point.x + Vector3.UP * (local_point.y * height_scale) + forward * local_point.z

## Closest points between the swept projectile segment and an anatomical capsule.
## The capsule endpoints are reconstructed from the validated character rig bind pose.
func _projectile_capsule_distance(segment_start: Vector3, segment_end: Vector3, capsule_start: Vector3, capsule_end: Vector3) -> Dictionary:
	var pair := Geometry3D.get_closest_points_between_segments(segment_start, segment_end, capsule_start, capsule_end)
	var bullet_point: Vector3 = pair[0]
	var capsule_point: Vector3 = pair[1]
	var bullet_segment := segment_end - segment_start
	var length_squared := bullet_segment.length_squared()
	var weight := 0.0
	if length_squared > 0.0001:
		weight = clampf((bullet_point - segment_start).dot(bullet_segment) / length_squared, 0.0, 1.0)
	return {"distance": bullet_point.distance_to(capsule_point), "weight": weight}

## Server-owned anatomical hit volumes calibrated against the shipped 183-bone rig.
## These are bind-pose capsules, not claims of live bone-driven server animation.
func _evaluate_player_hitbox(segment_start: Vector3, segment_end: Vector3, target_root: Vector3, target_yaw: float, weapon_hit_radius: float, stance: int = 0, historical_height_scale: float = -1.0) -> Dictionary:
	var height_scale := clampf(historical_height_scale, 0.40, 1.05) if historical_height_scale >= 0.0 else _stance_hitbox_scale(stance)
	var projectile_tolerance := clampf(weapon_hit_radius * 0.18, 0.10, 0.19)
	var volumes: Array[Dictionary] = [
		{"zone": "head", "from": Vector3(0.004, 1.527, -0.016), "to": Vector3(0.004, 1.527, -0.016), "radius": 0.115, "multiplier": 2.0},
		{"zone": "torso", "from": Vector3(-0.002, 1.415, -0.018), "to": Vector3(-0.004, 0.951, -0.069), "radius": 0.175, "multiplier": 1.0},
		{"zone": "pelvis", "from": Vector3(-0.004, 0.951, -0.069), "to": Vector3(-0.004, 0.951, -0.069), "radius": 0.16, "multiplier": 0.85},
		{"zone": "left_arm", "from": Vector3(0.144, 1.399, -0.013), "to": Vector3(0.200, 1.122, -0.050), "radius": 0.085, "multiplier": 0.75},
		{"zone": "right_arm", "from": Vector3(-0.151, 1.404, -0.004), "to": Vector3(-0.217, 1.127, -0.040), "radius": 0.085, "multiplier": 0.75},
		{"zone": "left_leg", "from": Vector3(0.075, 0.885, -0.038), "to": Vector3(0.058, 0.459, -0.048), "radius": 0.105, "multiplier": 0.70},
		{"zone": "right_leg", "from": Vector3(-0.087, 0.885, -0.038), "to": Vector3(-0.070, 0.459, -0.048), "radius": 0.105, "multiplier": 0.70},
		{"zone": "left_lower_leg", "from": Vector3(0.058, 0.459, -0.048), "to": Vector3(0.028, 0.077, -0.033), "radius": 0.075, "multiplier": 0.70},
		{"zone": "right_lower_leg", "from": Vector3(-0.070, 0.459, -0.048), "to": Vector3(-0.041, 0.077, -0.033), "radius": 0.075, "multiplier": 0.70}
	]
	var best_score := INF
	var best_hit: Dictionary = {"hit": false, "zone": "", "multiplier": 1.0, "distance": INF, "weight": 0.0}
	for volume in volumes:
		var capsule_start := _rig_hitbox_point(target_root, target_yaw, volume["from"], height_scale)
		var capsule_end := _rig_hitbox_point(target_root, target_yaw, volume["to"], height_scale)
		var closest := _projectile_capsule_distance(segment_start, segment_end, capsule_start, capsule_end)
		var allowed_radius := float(volume["radius"]) + projectile_tolerance
		var distance := float(closest["distance"])
		var score := distance / maxf(allowed_radius, 0.001)
		if score <= 1.0 and score < best_score:
			best_score = score
			best_hit = {"hit": true, "zone": str(volume["zone"]), "multiplier": float(volume["multiplier"]), "distance": distance, "weight": float(closest["weight"])}
	return best_hit

func _apply_hit_zone_damage(base_damage: float, hit_record: Dictionary) -> float:
	var zone_counts: Dictionary = hit_record.get("zone_counts", {})
	var total_damage := 0.0
	for zone_key in zone_counts.keys():
		var zone := str(zone_key)
		var multiplier := 1.0
		match zone:
			"head": multiplier = 2.0
			"pelvis": multiplier = 0.85
			"left_arm", "right_arm": multiplier = 0.75
			"left_leg", "right_leg": multiplier = 0.70
			_: multiplier = 1.0
		total_damage += base_damage * float(zone_counts[zone_key]) * multiplier
	return maxf(0.0, total_damage)

## Client requests a shot. Weapon cadence, ammunition, target selection and damage
## are decided by the host; client-side hit results are never trusted online.
func request_authoritative_shot(weapon_id: String) -> void:
	if not connected or is_server or not match_started or not SERVER_WEAPONS.has(weapon_id):
		return
	_client_shot_request_sequence += 1
	_rpc_request_shot.rpc_id(1, weapon_id, _client_shot_request_sequence)

@rpc("any_peer", "reliable", "call_remote")
func _rpc_request_shot(weapon_id: String, request_sequence: int) -> void:
	if not is_server:
		return
	_combat_network_metrics["requests_received"] = int(_combat_network_metrics.get("requests_received", 0)) + 1
	if not match_started or not SERVER_WEAPONS.has(weapon_id) or request_sequence <= 0:
		_combat_network_metrics["unauthorized_rejected"] = int(_combat_network_metrics.get("unauthorized_rejected", 0)) + 1
		return
	var sender := multiplayer.get_remote_sender_id()
	if not human_peer_ids.has(sender) or not _server_states.has(sender) or not _server_combat.has(sender):
		_combat_network_metrics["unauthorized_rejected"] = int(_combat_network_metrics.get("unauthorized_rejected", 0)) + 1
		return
	var last_request_sequence := int(_last_shot_request_sequence.get(sender, 0))
	if request_sequence <= last_request_sequence:
		_combat_network_metrics["replay_rejected"] = int(_combat_network_metrics.get("replay_rejected", 0)) + 1
		return
	# Consume the request ID even if cadence/ammo checks later reject the shot;
	# replaying the same request can never become a second shot.
	_last_shot_request_sequence[sender] = request_sequence
	var now := Time.get_ticks_msec() / 1000.0
	var def: Dictionary = SERVER_WEAPONS[weapon_id]
	var last_time := float(_last_shot_time.get(sender, -1000.0))
	if now - last_time < float(def["rate"]):
		_combat_network_metrics["cadence_rejected"] = int(_combat_network_metrics.get("cadence_rejected", 0)) + 1
		return
	var combat: Dictionary = _server_combat[sender]
	var loadout: Dictionary = _server_loadouts.get(sender, {})
	if not bool(combat.get("alive", false)) or str(loadout.get("weapon", "")) != weapon_id:
		_combat_network_metrics["dead_or_wrong_weapon_rejected"] = int(_combat_network_metrics.get("dead_or_wrong_weapon_rejected", 0)) + 1
		return
	var ammo_by_weapon: Dictionary = combat.get("ammo", {})
	var ammo_left := int(ammo_by_weapon.get(weapon_id, int(def["mag"])))
	if ammo_left <= 0:
		_combat_network_metrics["empty_ammo_rejected"] = int(_combat_network_metrics.get("empty_ammo_rejected", 0)) + 1
		return
	ammo_by_weapon[weapon_id] = ammo_left - 1
	combat["ammo"] = ammo_by_weapon
	_server_combat[sender] = combat
	_last_shot_time[sender] = now
	_combat_network_metrics["requests_accepted"] = int(_combat_network_metrics.get("requests_accepted", 0)) + 1
	var shot_id := "%s:%d:%d" % [_match_id, sender, request_sequence]
	if _match_shots_by_peer.has(sender):
		_match_shots_by_peer[sender] = int(_match_shots_by_peer.get(sender, 0)) + 1
	var shooter: Dictionary = _server_states[sender]
	# Rewind is derived from a server-measured RTT, never from a client timestamp.
	var measured_rtt_ms := float(_peer_rtt_ms.get(sender, -1.0))
	var rewind_seconds := clampf(measured_rtt_ms / 2000.0, 0.0, MAX_REWIND_SECONDS) if measured_rtt_ms >= 0.0 else 0.0
	var evaluation_time := now - rewind_seconds
	var historical_shooter := _historical_player_state(sender, evaluation_time)
	if not bool(historical_shooter.get("valid", false)):
		# A missing shooter history must not consume a valid shot without resolving it.
		# Fall back to the current server-approved shooter pose with no rewind.
		_combat_network_metrics["history_unavailable_rejected"] = int(_combat_network_metrics.get("history_unavailable_rejected", 0)) + 1
		historical_shooter = {"valid": true, "position": shooter.get("position", Vector3.ZERO), "yaw": shooter.get("yaw", 0.0), "pitch": shooter.get("pitch", 0.0)}
	else:
		_combat_network_metrics["rewind_evaluations"] = int(_combat_network_metrics.get("rewind_evaluations", 0)) + 1
	var yaw := float(historical_shooter.get("yaw", shooter.get("yaw", 0.0)))
	var pitch := float(historical_shooter.get("pitch", shooter.get("pitch", 0.0)))
	var base_direction := Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch)).normalized()
	var origin: Vector3 = historical_shooter.get("position", shooter.get("position", Vector3.ZERO)) + Vector3.UP * 1.25
	var aim_spread := float(def.get("ads_spread", 1.0)) if bool(shooter.get("aiming", false)) else float(def.get("hip_spread", 2.0))
	var shooter_velocity := _historical_player_velocity(sender)
	if Vector2(shooter_velocity.x, shooter_velocity.z).length() > 0.8:
		aim_spread *= 1.5
	var previous_bloom := float(_server_weapon_bloom.get(sender, 0.0))
	var previous_bloom_time := float(_server_weapon_bloom_time.get(sender, now))
	var bloom := maxf(0.0, previous_bloom - maxf(0.0, now - previous_bloom_time) * 1.6)
	aim_spread *= 1.0 + bloom
	_server_weapon_bloom[sender] = minf(bloom + 0.12, 1.0)
	_server_weapon_bloom_time[sender] = now
	var pellet_count := clampi(int(def.get("pellets", 1)), 1, 16)
	var pellet_targets: Dictionary = {}
	var first_hit_peer := 0
	var first_hit_flight_time := INF
	var terrain_blocked_pellets := 0
	for pellet_index in range(pellet_count):
		var pellet_seed := hash([sender, request_sequence, pellet_index])
		var pellet_direction := WeaponRules.spread_direction(base_direction, aim_spread, pellet_seed)
		_combat_network_metrics["projectile_simulations"] = int(_combat_network_metrics.get("projectile_simulations", 0)) + 1
		var projectile_speed := maxf(1.0, float(def.get("projectile_speed", 800.0)))
		var projectile_path := _build_authoritative_projectile_path(origin, pellet_direction, def)
		var terrain_block_index := _projectile_terrain_block_index(projectile_path)
		if terrain_block_index >= 0:
			terrain_blocked_pellets += 1
			_combat_network_metrics["projectile_terrain_blocked"] = int(_combat_network_metrics.get("projectile_terrain_blocked", 0)) + 1
		var best_peer := 0
		var best_flight_time := INF
		var best_hit_zone := ""
		var target_ids: Array[int] = []
		target_ids.append_array(human_peer_ids)
		for bot_key in _server_bots.keys():
			target_ids.append(int(bot_key))
		for target_id: int in target_ids:
			if target_id == sender or not _server_states.has(target_id) or not _server_combat.has(target_id):
				continue
			var target_combat: Dictionary = _server_combat[target_id]
			if not bool(target_combat.get("alive", false)) or int(target_combat.get("team_id", -1)) == int(combat.get("team_id", -2)):
				continue
			var target_state: Dictionary = _server_states[target_id]
			var historical_target: Dictionary = _historical_player_state(target_id, evaluation_time) if target_id > 0 else {"valid": true, "position": target_state.get("position", Vector3.ZERO)}
			if not bool(historical_target.get("valid", false)):
				_combat_network_metrics["history_unavailable_rejected"] = int(_combat_network_metrics.get("history_unavailable_rejected", 0)) + 1
				continue
			var target_root: Vector3 = historical_target.get("position", target_state.get("position", Vector3.ZERO))
			var target_yaw := float(historical_target.get("yaw", target_state.get("yaw", 0.0)))
			var target_stance := clampi(int(historical_target.get("stance", target_state.get("stance", 0))), 0, 2)
			var target_velocity := _historical_player_velocity(target_id) if target_id > 0 else Vector3.ZERO
			var hit_radius := maxf(0.2, float(def.get("hit_radius", 0.85)))
			var final_segment := projectile_path.size() - 2
			if terrain_block_index >= 0:
				final_segment = mini(final_segment, terrain_block_index - 1)
			for segment_index in range(maxi(0, final_segment + 1)):
				var segment_start: Vector3 = projectile_path[segment_index]
				var segment_end: Vector3 = projectile_path[segment_index + 1]
				var segment_start_time := float(segment_index) * (float(def["range"]) / projectile_speed) / float(maxi(1, projectile_path.size() - 1))
				var segment_end_time := float(segment_index + 1) * (float(def["range"]) / projectile_speed) / float(maxi(1, projectile_path.size() - 1))
				var midpoint_time := (segment_start_time + segment_end_time) * 0.5
				var predicted_root := target_root + target_velocity * midpoint_time
				var hit_data := _evaluate_player_hitbox(segment_start, segment_end, predicted_root, target_yaw, hit_radius, target_stance, float(historical_target.get("hitbox_height_scale", -1.0)))
				if bool(hit_data.get("hit", false)):
					var impact_time := lerpf(segment_start_time, segment_end_time, float(hit_data.get("weight", 0.0)))
					if impact_time < best_flight_time:
						best_flight_time = impact_time
						best_peer = target_id
						best_hit_zone = str(hit_data.get("zone", "torso"))
					break
		if best_peer != 0:
			_combat_network_metrics["projectile_hits"] = int(_combat_network_metrics.get("projectile_hits", 0)) + 1
			if not pellet_targets.has(best_peer):
				pellet_targets[best_peer] = {"count": 0, "flight_time": best_flight_time, "zone_counts": {}}
			var hit_record: Dictionary = pellet_targets[best_peer]
			hit_record["count"] = int(hit_record.get("count", 0)) + 1
			var zone_counts: Dictionary = hit_record.get("zone_counts", {})
			zone_counts[best_hit_zone] = int(zone_counts.get(best_hit_zone, 0)) + 1
			hit_record["zone_counts"] = zone_counts
			hit_record["flight_time"] = minf(float(hit_record.get("flight_time", INF)), best_flight_time)
			pellet_targets[best_peer] = hit_record
			if first_hit_peer == 0 or best_flight_time < first_hit_flight_time:
				first_hit_peer = best_peer
				first_hit_flight_time = best_flight_time
	var hit_summaries: Array[Dictionary] = []
	for target_key in pellet_targets.keys():
		var target_peer := int(target_key)
		var hit_record: Dictionary = pellet_targets[target_key]
		hit_summaries.append({"target": target_peer, "pellets": int(hit_record.get("count", 0)), "zones": hit_record.get("zone_counts", {}).duplicate(true)})
	var any_hit := not pellet_targets.is_empty()
	var impact_distance := first_hit_flight_time * maxf(1.0, float(def.get("projectile_speed", 800.0))) if any_hit else 0.0
	_broadcast_combat_event({"type": "shot", "shooter": sender, "shot_id": shot_id, "request_sequence": request_sequence, "weapon": weapon_id, "ammo": int(ammo_by_weapon[weapon_id]), "hit": any_hit, "target": first_hit_peer, "pellet_hits": hit_summaries, "spread_seed": hash([sender, request_sequence, 0]), "projectile_flight_time": first_hit_flight_time if any_hit else -1.0, "projectile_distance": impact_distance, "terrain_blocked_pellets": terrain_blocked_pellets})
	if any_hit:
		_combat_network_metrics["hits_registered"] = int(_combat_network_metrics.get("hits_registered", 0)) + 1
		if _match_hits_by_peer.has(sender):
			_match_hits_by_peer[sender] = int(_match_hits_by_peer.get(sender, 0)) + 1
		for target_key in pellet_targets.keys():
			var target_peer := int(target_key)
			if not _server_combat.has(target_peer):
				continue
			var hit_record: Dictionary = pellet_targets[target_key]
			var victim: Dictionary = _server_combat[target_peer]
			if not bool(victim.get("alive", false)):
				continue
			var health_before := maxf(0.0, float(victim.get("health", 100.0)))
			var pellet_damage := float(def["damage"]) * float(hit_record.get("count", 0))
			# Keep the legacy base calculation visible for telemetry, then apply
			# server-derived body-zone multipliers before capping by current health.
			pellet_damage = _apply_hit_zone_damage(float(def["damage"]), hit_record)
			var applied_damage := minf(health_before, pellet_damage)
			if _match_damage_by_peer.has(sender):
				_match_damage_by_peer[sender] = float(_match_damage_by_peer.get(sender, 0.0)) + applied_damage
			_record_match_damage_contribution(target_peer, sender, applied_damage)
			var new_health := maxf(0.0, health_before - applied_damage)
			victim["health"] = new_health
			victim["alive"] = new_health > 0.0
			_server_combat[target_peer] = victim
			_broadcast_combat_event({"type": "damage", "shooter": sender, "shot_id": shot_id, "victim": target_peer, "health": new_health, "alive": new_health > 0.0, "weapon": weapon_id, "ammo": int(ammo_by_weapon[weapon_id]), "pellets": int(hit_record.get("count", 0)), "damage": applied_damage, "hit_zones": hit_record.get("zone_counts", {}).duplicate(true)})
			if new_health <= 0.0:
				_finalize_player_elimination(target_peer, sender, weapon_id)
	else:
		_combat_network_metrics["shots_missed"] = int(_combat_network_metrics.get("shots_missed", 0)) + 1

## Finalize death once on the authority. Inventory is converted to world loot at the
## server-approved death position, then equipment is cleared and clients are notified.
func _finalize_player_elimination(victim_peer_id: int, killer_peer_id: int, weapon_id: String) -> void:
	if not is_server or not _server_combat.has(victim_peer_id):
		return
	var combat: Dictionary = _server_combat[victim_peer_id]
	if bool(combat.get("elimination_processed", false)):
		return
	combat["alive"] = false
	combat["health"] = 0.0
	combat["elimination_processed"] = true
	_server_combat[victim_peer_id] = combat
	_server_reload_finish.erase(victim_peer_id)
	var state: Dictionary = _server_states.get(victim_peer_id, {})
	state["alive"] = false
	_server_states[victim_peer_id] = state
	var death_position: Vector3 = state.get("position", Vector3.ZERO)
	var inventory: Dictionary = _server_inventory.get(victim_peer_id, {})
	var drop_count := 0
	var angle_step := TAU / maxf(1.0, float(inventory.size()))
	var item_index := 0
	for raw_item_id in inventory.keys():
		var item_id := str(raw_item_id)
		var quantity := clampi(int(inventory[raw_item_id]), 0, MAX_STACK_PER_ITEM)
		if not SERVER_ITEM_IDS.has(item_id) or quantity <= 0:
			continue
		var angle := angle_step * float(item_index)
		var offset := Vector3(cos(angle), 0.0, sin(angle)) * 0.85
		var loot_id := _next_loot_id
		_next_loot_id += 1
		_server_loot[loot_id] = {"id": item_id, "quantity": quantity, "position": death_position + offset + Vector3.UP * 0.35}
		drop_count += 1
		item_index += 1
	_server_inventory[victim_peer_id] = {}
	var loadout: Dictionary = _server_loadouts.get(victim_peer_id, {})
	loadout["weapon"] = ""
	loadout["backpack"] = "backpack_small"
	loadout["slot_capacity"] = MAX_INVENTORY_SLOTS
	loadout["health"] = 0.0
	_server_loadouts[victim_peer_id] = loadout
	if victim_peer_id > 0:
		_send_player_inventory(victim_peer_id)
		_broadcast_player_loadout(victim_peer_id)
	_broadcast_loot_snapshot()
	# Automatically place the eliminated player into spectator selection and move
	# any existing spectators away from the player who has just died.
	if victim_peer_id > 0:
		var first_target := _find_living_spectator_target(victim_peer_id)
		_spectator_targets[victim_peer_id] = first_target
		_rpc_receive_spectator_target.rpc_id(victim_peer_id, first_target)
		for watcher_key in _spectator_targets.keys():
			var watcher_id := int(watcher_key)
			if watcher_id == victim_peer_id or int(_spectator_targets[watcher_key]) != victim_peer_id:
				continue
			var replacement := _find_living_spectator_target(watcher_id)
			_spectator_targets[watcher_id] = replacement
			_rpc_receive_spectator_target.rpc_id(watcher_id, replacement)
	else:
		_bot_shot_time.erase(victim_peer_id)
	var elimination_result := _record_match_elimination(victim_peer_id, killer_peer_id)
	if not bool(elimination_result.get("accepted", false)):
		return
	_broadcast_combat_event({"type": "eliminated", "elimination_id": "%s:%s" % [_match_id, str(victim_peer_id)], "victim": victim_peer_id, "killer": killer_peer_id, "weapon": weapon_id, "position": death_position, "dropped_stacks": drop_count, "victim_is_bot": victim_peer_id < 0, "placement": int(elimination_result.get("placement", 0)), "killer_kills": int(elimination_result.get("killer_kills", 0)), "assists": elimination_result.get("assists", []), "alive_count": int(elimination_result.get("alive_count", _match_alive_count))})
	_check_match_completion()

func _record_match_damage_contribution(victim_peer_id: int, attacker_peer_id: int, damage_amount: float) -> void:
	# Only server-validated damage enters this ledger. Keep a bounded 30-second
	# window so stale chip damage cannot grant an assist much later.
	if not is_server or not match_started or victim_peer_id == attacker_peer_id or damage_amount <= 0.0:
		return
	var contributions: Dictionary = _match_damage_contributions_by_victim.get(victim_peer_id, {})
	var attacker_key := str(attacker_peer_id)
	var entry: Dictionary = contributions.get(attacker_key, {"damage": 0.0, "last_hit": 0.0})
	entry["damage"] = float(entry.get("damage", 0.0)) + damage_amount
	entry["last_hit"] = Time.get_ticks_msec() / 1000.0
	contributions[attacker_key] = entry
	_match_damage_contributions_by_victim[victim_peer_id] = contributions

func _collect_match_assists(victim_peer_id: int, killer_peer_id: int) -> Array[int]:
	var credited: Array[int] = []
	var contributions: Dictionary = _match_damage_contributions_by_victim.get(victim_peer_id, {})
	var now := Time.get_ticks_msec() / 1000.0
	for attacker_key in contributions.keys():
		var attacker_id := int(attacker_key)
		var entry: Dictionary = contributions[attacker_key]
		if attacker_id <= 0 or attacker_id == killer_peer_id or attacker_id == victim_peer_id:
			continue
		if not _match_accounts_by_peer.has(attacker_id) or not _match_assists_by_peer.has(attacker_id):
			continue
		if now - float(entry.get("last_hit", 0.0)) > 30.0 or float(entry.get("damage", 0.0)) < 20.0:
			continue
		_match_assists_by_peer[attacker_id] = int(_match_assists_by_peer.get(attacker_id, 0)) + 1
		credited.append(attacker_id)
	credited.sort()
	_match_damage_contributions_by_victim.erase(victim_peer_id)
	return credited

func _record_match_elimination(victim_peer_id: int, killer_peer_id: int) -> Dictionary:
	# The victim is the idempotency key: a death can affect placement, alive count,
	# and kill progression only once, even if multiple damage paths race.
	if not is_server or not match_started or _match_placements_by_peer.has(victim_peer_id):
		return {"accepted": false, "reason": "duplicate_or_inactive"}
	var placement := maxi(1, _match_alive_count)
	_match_placements_by_peer[victim_peer_id] = placement
	if victim_peer_id > 0 and _match_accounts_by_peer.has(victim_peer_id):
		_match_kills_by_peer[victim_peer_id] = int(_match_kills_by_peer.get(victim_peer_id, 0))
	if killer_peer_id > 0 and killer_peer_id != victim_peer_id and _match_accounts_by_peer.has(killer_peer_id):
		_match_kills_by_peer[killer_peer_id] = int(_match_kills_by_peer.get(killer_peer_id, 0)) + 1
	var assists := _collect_match_assists(victim_peer_id, killer_peer_id)
	_match_alive_count = maxi(0, _match_alive_count - 1)
	return {"accepted": true, "placement": placement, "killer_kills": int(_match_kills_by_peer.get(killer_peer_id, 0)), "assists": assists, "alive_count": _match_alive_count}

func _find_last_living_match_fighter() -> int:
	for peer_id: int in human_peer_ids:
		if _server_combat.has(peer_id) and bool(_server_combat[peer_id].get("alive", false)):
			return peer_id
	for bot_key in _server_bots.keys():
		var bot_id := int(bot_key)
		if _server_combat.has(bot_id) and bool(_server_combat[bot_id].get("alive", false)):
			return bot_id
	return 0

func _check_match_completion() -> void:
	if not is_server or not match_started or _match_result_reported or _match_alive_count > 1:
		return
	var winner_peer_id := _find_last_living_match_fighter() if _match_alive_count == 1 else 0
	if winner_peer_id > 0 and _match_accounts_by_peer.has(winner_peer_id):
		_match_placements_by_peer[winner_peer_id] = 1
	_finish_authoritative_match(winner_peer_id)

func _finish_authoritative_match(winner_peer_id: int) -> void:
	if _match_result_reported:
		return
	_match_result_reported = true
	_match_closed = true
	var result_rows: Array[Dictionary] = []
	for peer_key in _match_accounts_by_peer.keys():
		var peer_id := int(peer_key)
		var account_id := str(_match_accounts_by_peer[peer_key])
		var placement := int(_match_placements_by_peer.get(peer_id, 0))
		if account_id.is_empty() or placement < 1 or placement > MAX_PLAYERS:
			continue
		result_rows.append({
			"account_id": account_id,
			"kills": clampi(int(_match_kills_by_peer.get(peer_id, 0)), 0, MAX_PLAYERS),
			"assists": clampi(int(_match_assists_by_peer.get(peer_id, 0)), 0, MAX_PLAYERS),
			"shots": clampi(int(_match_shots_by_peer.get(peer_id, 0)), 0, 10000),
			"hits": clampi(int(_match_hits_by_peer.get(peer_id, 0)), 0, 10000),
			"damage": clampi(roundi(float(_match_damage_by_peer.get(peer_id, 0.0))), 0, 100000),
			"placement": placement,
			"won": winner_peer_id > 0 and peer_id == winner_peer_id
		})
	match_started = false
	queued = false
	_rpc_match_finished.rpc(_match_id, winner_peer_id)
	match_finished.emit(_match_id, winner_peer_id)
	_emit_status("انتهت المباراة %s — الفائز: %s — جارٍ حفظ النتائج" % [_match_id, str(winner_peer_id)])
	if result_rows.is_empty():
		return
	_progress_payload = {"match_id": _match_id, "results": result_rows}
	_progress_retry_count = 0
	_persist_progress_payload()
	_submit_progress_payload()

@rpc("authority", "reliable", "call_remote")
func _rpc_match_finished(match_id: String, winner_peer_id: int) -> void:
	if is_server:
		return
	match_started = false
	queued = false
	match_finished.emit(match_id, winner_peer_id)

func _progress_outbox_dir() -> String:
	return "user://match_result_outbox/%s" % server_region_id

func _progress_outbox_file(match_id: String) -> String:
	return _progress_outbox_dir().path_join(match_id + ".json")

func _persist_progress_payload() -> void:
	if _progress_payload.is_empty() or str(_progress_payload.get("match_id", "")).is_empty():
		return
	var directory := _progress_outbox_dir()
	var absolute_directory := ProjectSettings.globalize_path(directory)
	var mkdir_error := DirAccess.make_dir_recursive_absolute(absolute_directory)
	if mkdir_error != OK and mkdir_error != ERR_ALREADY_EXISTS:
		push_error("Could not create local match-result outbox: %s" % error_string(mkdir_error))
		return
	var file := FileAccess.open(_progress_outbox_file(str(_progress_payload["match_id"])), FileAccess.WRITE)
	if file == null:
		push_error("Could not persist match-result outbox file (error %d)." % FileAccess.get_open_error())
		return
	file.store_string(JSON.stringify(_progress_payload))
	file.flush()
	file.close()

func _load_pending_progress_payload() -> void:
	var directory := DirAccess.open(_progress_outbox_dir())
	if directory == null:
		return
	directory.list_dir_begin()
	var file_name := directory.get_next()
	while not file_name.is_empty():
		if not directory.current_is_dir() and file_name.ends_with(".json"):
			var file := FileAccess.open(_progress_outbox_dir().path_join(file_name), FileAccess.READ)
			if file != null:
				var parsed: Variant = JSON.parse_string(file.get_as_text())
				file.close()
				if parsed is Dictionary and str(parsed.get("match_id", "")).begins_with(server_region_id + "_") and parsed.get("results", []) is Array:
					# A process that starts with pending results acts as an outbox
					# flusher only; it must not overwrite an older batch with a new match.
					_match_closed = true
					_progress_payload = parsed
					_match_id = str(parsed.get("match_id", ""))
					_progress_retry_count = 0
					directory.list_dir_end()
					_submit_progress_payload()
					return
		file_name = directory.get_next()
	directory.list_dir_end()

func _remove_persisted_progress_payload() -> void:
	if _match_id.is_empty():
		return
	var path := _progress_outbox_file(_match_id)
	if FileAccess.file_exists(path):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(path))

func _submit_progress_payload() -> void:
	if not is_server or _progress_payload.is_empty() or _progress_http == null:
		return
	var base_url := OS.get_environment("FELLAGUE_PROGRESS_API_URL").strip_edges().trim_suffix("/")
	var internal_key := OS.get_environment("FELLAGUE_INTERNAL_API_KEY")
	var local_http := base_url.begins_with("http://127.0.0.1") or base_url.begins_with("http://localhost")
	if (not base_url.begins_with("https://") and not local_http) or internal_key.to_utf8_buffer().size() < 32:
		push_error("Match result retained in local outbox. Configure HTTPS FELLAGUE_PROGRESS_API_URL and a 32+ byte FELLAGUE_INTERNAL_API_KEY on the dedicated server.")
		return
	var endpoint := base_url + "/internal/v1/match-result"
	var headers := PackedStringArray([
		"Content-Type: application/json",
		"X-Fellague-Internal-Key: " + internal_key,
		"Cache-Control: no-store"
	])
	var err := _progress_http.request(endpoint, headers, HTTPClient.METHOD_POST, JSON.stringify(_progress_payload))
	if err != OK:
		_schedule_progress_retry("request_start_error_%s" % error_string(err))

func _on_progress_request_completed(result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	if response_code >= 200 and response_code < 300:
		_remove_persisted_progress_payload()
		_progress_payload.clear()
		_progress_retry_count = 0
		_emit_status("تم حفظ نتائج المباراة في قاعدة بيانات السيرفر %s" % server_region_id.to_upper())
		_load_pending_progress_payload()
		return
	if response_code >= 400 and response_code < 500 and response_code != 429:
		push_error("Progress API rejected match %s (HTTP %d): %s" % [_match_id, response_code, body.get_string_from_utf8()])
		return
	_schedule_progress_retry("http_%d_result_%d" % [response_code, result])

func _schedule_progress_retry(reason: String) -> void:
	if _progress_retry_count >= 3:
		_persist_progress_payload()
		push_error("Could not submit match %s after retries (%s). Result remains in the local outbox for the next server start." % [_match_id, reason])
		return
	_progress_retry_count += 1
	if _progress_retry_timer != null:
		_progress_retry_timer.wait_time = 1.5 * pow(2.0, float(_progress_retry_count - 1))
		_progress_retry_timer.start()

func _retry_progress_submission() -> void:
	_submit_progress_payload()

## Server-owned AI fighters. Negative IDs are reserved for bots and cannot collide
## with ENet peer IDs. The headless server simulates their movement and fire; clients
## receive the same authoritative snapshots as human fighters.
func _spawn_server_bots(count: int, human_count: int) -> void:
	_server_bots.clear()
	_bot_shot_time.clear()
	_bot_next_id = -1
	var rng := RandomNumberGenerator.new()
	rng.randomize()
	for index in count:
		var bot_id := _bot_next_id
		_bot_next_id -= 1
		var zone_id := (index % 25) + 1
		var center_2d: Vector2 = MapData.center(zone_id)
		var spawn := center_2d + Vector2(rng.randf_range(-180.0, 180.0), rng.randf_range(-180.0, 180.0))
		var spawn_position := Vector3(spawn.x, TerrainHeight.height(spawn.x, spawn.y) + 1.0, spawn.y)
		var team_id := floori(float(human_count + index) / 4.0)
		_server_bots[bot_id] = {"id": bot_id, "name": "BOT-%02d" % (index + 1), "think": 0.0, "target": 0, "fire_at": 0.0, "weapon": "rifle"}
		_server_states[bot_id] = {"position": spawn_position, "yaw": 0.0, "pitch": 0.0, "alive": true, "initialized": true, "team_id": team_id, "is_bot": true}
		_server_combat[bot_id] = {"health": 100.0, "alive": true, "ammo": {"rifle": 30}, "reserve": {"rifle": 90}, "team_id": team_id, "elimination_processed": false}
		_server_inventory[bot_id] = {"rifle": 1, "rifle_ammo": 90}
		_server_loadouts[bot_id] = {"weapon": "ak", "backpack": "backpack_small", "slot_capacity": MAX_INVENTORY_SLOTS, "health": 100.0, "max_health": 100.0}
		_bot_shot_time[bot_id] = 0.0

func _process_server_bots(delta: float) -> void:
	if not is_server or not match_started:
		return
	var now := Time.get_ticks_msec() / 1000.0
	for bot_key in _server_bots.keys():
		var bot_id := int(bot_key)
		var combat: Dictionary = _server_combat.get(bot_id, {})
		if combat.is_empty() or not bool(combat.get("alive", false)):
			continue
		var state: Dictionary = _server_states.get(bot_id, {})
		if state.is_empty():
			continue
		var position: Vector3 = state.get("position", Vector3.ZERO)
		var target_id := _nearest_bot_enemy(bot_id, position, int(combat.get("team_id", -1)))
		var target_state: Dictionary = _server_states.get(target_id, {}) if target_id != 0 else {}
		var target_position: Vector3 = target_state.get("position", Vector3.ZERO)
		var distance := position.distance_to(target_position) if target_id != 0 else INF
		var health := float(combat.get("health", 100.0))

		# Heal from the bot's own server inventory; clients cannot grant bot items.
		if health <= 58.0:
			_bot_use_medkit(bot_id)
			combat = _server_combat.get(bot_id, combat)
			health = float(combat.get("health", health))

		# Bots loot only when there is no immediate close-range threat, or when
		# their health/ammunition makes a supply run more valuable than fighting.
		var loot_id := _bot_select_loot_target(bot_id, position, combat)
		var urgent_loot := health <= 45.0 or int(combat.get("ammo", {}).get("rifle", 0)) <= 5
		if loot_id > 0 and (target_id == 0 or distance > 42.0 or urgent_loot):
			var loot_position: Vector3 = _server_loot[loot_id].get("position", position)
			if position.distance_to(loot_position) <= BOT_PICKUP_DISTANCE:
				_bot_pickup_loot(bot_id, loot_id)
			else:
				position = _bot_move_toward(position, loot_position, delta, 3.4)
			state["position"] = position
			state["yaw"] = atan2(loot_position.x - position.x, loot_position.z - position.z)
			_server_states[bot_id] = state
			continue

		if target_id == 0:
			# Patrol around the current region's landmark instead of standing idle.
			var zone_id := MapData.zone_at(position.x, position.z)
			if zone_id > 0:
				var patrol_center: Vector2 = MapData.center(zone_id)
				var phase := float(abs(bot_id) % 17) * 0.37 + now * 0.08
				var patrol_goal := Vector3(patrol_center.x + cos(phase) * 95.0, position.y, patrol_center.y + sin(phase) * 95.0)
				position = _bot_move_toward(position, patrol_goal, delta, 2.6)
				state["position"] = position
				_server_states[bot_id] = state
			continue

		var offset := target_position - position
		var flat := Vector3(offset.x, 0.0, offset.z)
		if flat.length() > 0.01:
			state["yaw"] = atan2(flat.x, flat.z)
			state["pitch"] = clampf(atan2(offset.y, maxf(flat.length(), 0.01)), -0.35, 0.35)
		# Prefer a real terrain ridge when exposed. The server samples the same
		# deterministic terrain height function used by the map, not a client claim.
		var cover_goal := Vector3.ZERO
		if distance <= 70.0 and now >= float(_server_bots[bot_id].get("cover_until", 0.0)):
			cover_goal = _bot_find_terrain_cover(position, target_position)
		if cover_goal != Vector3.ZERO:
			var new_cover_record: Dictionary = _server_bots[bot_id]
			new_cover_record["cover_until"] = now + BOT_COVER_RECHECK_SECONDS
			new_cover_record["cover_goal"] = cover_goal
			_server_bots[bot_id] = new_cover_record
		var active_cover_record: Dictionary = _server_bots[bot_id]
		var active_cover: Vector3 = active_cover_record.get("cover_goal", Vector3.ZERO)
		# Read the expiry from this bot's active record. The previous revision
		# accidentally referenced bot_record, which only exists in target selection.
		if active_cover != Vector3.ZERO and now < float(active_cover_record.get("cover_until", 0.0)) and position.distance_to(active_cover) > 2.0:
			position = _bot_move_toward(position, active_cover, delta, 3.2)
		elif distance > 16.0:
			position = _bot_move_toward(position, target_position, delta, 4.0)
		state["position"] = position

		var ammo_by_weapon: Dictionary = combat.get("ammo", {})
		var reserve_by_weapon: Dictionary = combat.get("reserve", {})
		var bot_ammo := int(ammo_by_weapon.get("rifle", 0))
		if bot_ammo <= 0:
			var reserve_ammo := int(reserve_by_weapon.get("rifle", 0))
			if reserve_ammo > 0 and now >= float(_bot_shot_time.get(bot_id, 0.0)):
				var refill := mini(30, reserve_ammo)
				ammo_by_weapon["rifle"] = refill
				reserve_by_weapon["rifle"] = reserve_ammo - refill
				combat["ammo"] = ammo_by_weapon
				combat["reserve"] = reserve_by_weapon
				_server_combat[bot_id] = combat
				_bot_shot_time[bot_id] = now + 2.0
			continue
		if distance <= 65.0 and bot_ammo > 0 and now >= float(_bot_shot_time.get(bot_id, 0.0)) and not _bot_terrain_blocks_shot(position + Vector3.UP * 1.0, target_position + Vector3.UP * 0.9):
			_bot_shot_time[bot_id] = now + 1.15
			ammo_by_weapon["rifle"] = bot_ammo - 1
			combat["ammo"] = ammo_by_weapon
			_server_combat[bot_id] = combat
			var victim: Dictionary = _server_combat[target_id]
			_record_match_damage_contribution(target_id, bot_id, 8.0)
			var new_health := maxf(0.0, float(victim.get("health", 100.0)) - 8.0)
			victim["health"] = new_health
			victim["alive"] = new_health > 0.0
			_server_combat[target_id] = victim
			_broadcast_combat_event({"type": "damage", "shooter": bot_id, "victim": target_id, "health": new_health, "alive": new_health > 0.0, "weapon": "rifle", "victim_is_bot": target_id < 0})
			if new_health <= 0.0:
				_finalize_player_elimination(target_id, bot_id, "rifle")
		_server_states[bot_id] = state

func _bot_move_toward(origin: Vector3, destination: Vector3, delta: float, speed: float) -> Vector3:
	var flat_goal := Vector3(destination.x, origin.y, destination.z)
	var to_goal := flat_goal - origin
	if to_goal.length() < 0.1:
		return origin
	var desired := to_goal.normalized()
	var best_direction := desired
	var best_score := INF
	# Lightweight 8-direction local steering. Steep terrain penalties avoid
	# obvious mountain-face shortcuts without loading NavigationServer on the host.
	for direction_index in 8:
		var angle := float(direction_index) * TAU / 8.0
		var candidate_direction := Vector3(cos(angle), 0.0, sin(angle))
		var candidate := origin + candidate_direction * 4.0
		var candidate_height := TerrainHeight.height(candidate.x, candidate.z)
		var slope_delta := absf(candidate_height - origin.y + 1.0)
		var alignment_penalty := (1.0 - candidate_direction.dot(desired)) * 5.0
		var score := candidate.distance_to(flat_goal) + slope_delta * 2.2 + alignment_penalty
		if slope_delta > 5.0:
			score += 100.0
		if score < best_score:
			best_score = score
			best_direction = candidate_direction
	var moved := origin + best_direction * minf(speed * delta, to_goal.length())
	moved.y = TerrainHeight.height(moved.x, moved.z) + 1.0
	return moved

func _bot_terrain_blocks_shot(origin: Vector3, destination: Vector3) -> bool:
	var segment := destination - origin
	var horizontal := Vector2(segment.x, segment.z).length()
	if horizontal < BOT_TERRAIN_SAMPLE_STEP:
		return false
	var sample_count := ceili(horizontal / BOT_TERRAIN_SAMPLE_STEP)
	for sample_index in range(1, sample_count):
		var weight := float(sample_index) / float(sample_count)
		var sample_x := lerpf(origin.x, destination.x, weight)
		var sample_z := lerpf(origin.z, destination.z, weight)
		var ray_height := lerpf(origin.y, destination.y, weight)
		if TerrainHeight.height(sample_x, sample_z) + 0.35 > ray_height:
			return true
	return false

func _bot_find_terrain_cover(origin: Vector3, threat: Vector3) -> Vector3:
	if _bot_terrain_blocks_shot(origin + Vector3.UP * 1.0, threat + Vector3.UP * 0.9):
		return Vector3.ZERO
	var best_cover := Vector3.ZERO
	var best_score := INF
	for ring_index in 2:
		var radius := 9.0 + float(ring_index) * 7.0
		for direction_index in 12:
			var angle := TAU * float(direction_index) / 12.0
			var candidate := Vector3(origin.x + cos(angle) * radius, 0.0, origin.z + sin(angle) * radius)
			candidate.y = TerrainHeight.height(candidate.x, candidate.z) + 1.0
			if absf(candidate.y - origin.y) > 7.0:
				continue
			if not _bot_terrain_blocks_shot(candidate + Vector3.UP * 1.0, threat + Vector3.UP * 0.9):
				continue
			var score := origin.distance_to(candidate) + candidate.distance_to(threat) * 0.04
			if score < best_score:
				best_score = score
				best_cover = candidate
	return best_cover

func _bot_select_loot_target(bot_id: int, position: Vector3, combat: Dictionary) -> int:
	var inventory: Dictionary = _server_inventory.get(bot_id, {})
	var health := float(combat.get("health", 100.0))
	var ammo := int(combat.get("ammo", {}).get("rifle", 0))
	var best_id := 0
	var best_score := INF
	for loot_key in _server_loot.keys():
		var loot_id := int(loot_key)
		var loot: Dictionary = _server_loot[loot_id]
		var item_id := str(loot.get("id", ""))
		var item_position: Vector3 = loot.get("position", Vector3.ZERO)
		var distance := position.distance_to(item_position)
		if distance > BOT_LOOT_SCAN_RADIUS:
			continue
		var value := 0.0
		if item_id == "medkit" and health <= 78.0:
			value = 95.0 - health
		elif item_id == "rifle_ammo" and ammo < 24:
			value = 55.0
		elif SERVER_WEAPONS.has(item_id) and str(_server_loadouts.get(bot_id, {}).get("weapon", "")) == "":
			value = 70.0
		elif item_id == "backpack_large" and str(_server_loadouts.get(bot_id, {}).get("backpack", "")) != "backpack_large":
			value = 35.0
		if value <= 0.0:
			continue
		var score := distance - value * 0.35
		if score < best_score:
			best_score = score
			best_id = loot_id
	return best_id

func _bot_pickup_loot(bot_id: int, loot_id: int) -> void:
	if not _server_loot.has(loot_id) or not _server_inventory.has(bot_id):
		return
	var loot: Dictionary = _server_loot[loot_id]
	var item_id := str(loot.get("id", ""))
	var quantity := int(loot.get("quantity", 0))
	if not SERVER_ITEM_IDS.has(item_id) or quantity <= 0:
		return
	var inventory: Dictionary = _server_inventory[bot_id]
	var current := int(inventory.get(item_id, 0))
	var accepted := mini(quantity, MAX_STACK_PER_ITEM - current)
	if accepted <= 0:
		return
	inventory[item_id] = current + accepted
	_server_inventory[bot_id] = inventory
	var combat: Dictionary = _server_combat[bot_id]
	if item_id == "rifle_ammo":
		var reserve: Dictionary = combat.get("reserve", {})
		reserve["rifle"] = int(reserve.get("rifle", 0)) + accepted
		combat["reserve"] = reserve
		_server_combat[bot_id] = combat
	elif SERVER_WEAPONS.has(item_id):
		var loadout: Dictionary = _server_loadouts.get(bot_id, {})
		if str(loadout.get("weapon", "")) == "":
			loadout["weapon"] = "ak" if item_id == "rifle" else item_id
			_server_loadouts[bot_id] = loadout
	elif item_id == "backpack_large":
		var loadout: Dictionary = _server_loadouts.get(bot_id, {})
		loadout["backpack"] = item_id
		loadout["slot_capacity"] = 36
		_server_loadouts[bot_id] = loadout
	if accepted >= quantity:
		_server_loot.erase(loot_id)
	else:
		loot["quantity"] = quantity - accepted
		_server_loot[loot_id] = loot

func _bot_use_medkit(bot_id: int) -> void:
	var inventory: Dictionary = _server_inventory.get(bot_id, {})
	var count := int(inventory.get("medkit", 0))
	var combat: Dictionary = _server_combat.get(bot_id, {})
	var health := float(combat.get("health", 100.0))
	if count <= 0 or health >= 85.0:
		return
	inventory["medkit"] = count - 1
	if int(inventory["medkit"]) <= 0:
		inventory.erase("medkit")
	combat["health"] = minf(100.0, health + 45.0)
	_server_inventory[bot_id] = inventory
	_server_combat[bot_id] = combat

func _nearest_bot_enemy(bot_id: int, origin: Vector3, team_id: int) -> int:
	var best_id := 0
	var best_distance := 145.0
	var candidates: Array[int] = []
	candidates.append_array(human_peer_ids)
	for bot_key in _server_bots.keys():
		candidates.append(int(bot_key))
	for candidate_id in candidates:
		if candidate_id == bot_id:
			continue
		var combat: Dictionary = _server_combat.get(candidate_id, {})
		if combat.is_empty() or not bool(combat.get("alive", false)) or int(combat.get("team_id", -2)) == team_id:
			continue
		var state: Dictionary = _server_states.get(candidate_id, {})
		if state.is_empty() or not bool(state.get("initialized", true)):
			continue
		var distance := origin.distance_to(state.get("position", Vector3.ZERO))
		# Squad members converge on an enemy already engaged by a nearby ally.
		var squad_bonus := 0.0
		if candidate_id > 0:
			for ally_key in _server_bots.keys():
				var ally_id := int(ally_key)
				if ally_id == bot_id or int(_server_combat.get(ally_id, {}).get("team_id", -3)) != team_id:
					continue
				if int(_server_bots[ally_id].get("target", 0)) == candidate_id:
					squad_bonus = 18.0
					break
		var tactical_distance := maxf(0.0, distance - squad_bonus)
		if tactical_distance < best_distance:
			best_distance = tactical_distance
			best_id = candidate_id
	if best_id != 0 and _server_bots.has(bot_id):
		var bot_record: Dictionary = _server_bots[bot_id]
		if int(bot_record.get("target", 0)) != best_id:
			bot_record.erase("cover_goal")
			bot_record["cover_until"] = 0.0
		bot_record["target"] = best_id
		_server_bots[bot_id] = bot_record
	return best_id

func _find_living_spectator_target(excluded_peer_id: int) -> int:
	for candidate_id: int in human_peer_ids:
		if candidate_id == excluded_peer_id or not _server_combat.has(candidate_id):
			continue
		if bool(_server_combat[candidate_id].get("alive", false)):
			return candidate_id
	for bot_key in _server_bots.keys():
		var bot_id := int(bot_key)
		if bot_id != excluded_peer_id and bool(_server_combat.get(bot_id, {}).get("alive", false)):
			return bot_id
	return 0

## Dead clients can request a spectator target. The authority only approves living
## players; the client remains responsible for attaching its spectator camera.
func request_spectator_target(target_peer_id: int) -> void:
	if connected and not is_server and match_started and target_peer_id != 0:
		_rpc_request_spectator_target.rpc_id(1, target_peer_id)

@rpc("any_peer", "reliable", "call_remote")
func _rpc_request_spectator_target(target_peer_id: int) -> void:
	if not is_server or not match_started:
		return
	var sender := multiplayer.get_remote_sender_id()
	if not human_peer_ids.has(sender) or not _server_combat.has(sender) or bool(_server_combat[sender].get("alive", false)):
		return
	var valid_human := human_peer_ids.has(target_peer_id)
	var valid_bot := _server_bots.has(target_peer_id)
	if (not valid_human and not valid_bot) or not _server_combat.has(target_peer_id) or not bool(_server_combat[target_peer_id].get("alive", false)):
		return
	_spectator_targets[sender] = target_peer_id
	_rpc_receive_spectator_target.rpc_id(sender, target_peer_id)

@rpc("authority", "reliable", "call_remote")
func _rpc_receive_spectator_target(target_peer_id: int) -> void:
	if is_server:
		return
	spectator_target_changed.emit(target_peer_id)

func get_spectator_candidates() -> Array[int]:
	var candidates: Array[int] = []
	if is_server:
		for peer_id: int in human_peer_ids:
			if _server_combat.has(peer_id) and bool(_server_combat[peer_id].get("alive", false)):
				candidates.append(peer_id)
		for bot_key in _server_bots.keys():
			var bot_id := int(bot_key)
			if _server_combat.has(bot_id) and bool(_server_combat[bot_id].get("alive", false)):
				candidates.append(bot_id)
	else:
		for peer_key in _client_states:
			var peer_id := int(peer_key)
			if bool(_client_states[peer_key].get("alive", false)):
				candidates.append(peer_id)
	return candidates

## Reload requests carry only the weapon id. The server owns reserve ammo and timing.
func request_authoritative_reload(weapon_id: String) -> void:
	if not connected or is_server or not match_started or not SERVER_WEAPONS.has(weapon_id):
		return
	_rpc_request_reload.rpc_id(1, weapon_id)

@rpc("any_peer", "reliable", "call_remote")
func _rpc_request_reload(weapon_id: String) -> void:
	if not is_server or not match_started or not SERVER_WEAPONS.has(weapon_id):
		return
	var sender := multiplayer.get_remote_sender_id()
	if not human_peer_ids.has(sender) or not _server_combat.has(sender):
		return
	var combat: Dictionary = _server_combat[sender]
	var loadout: Dictionary = _server_loadouts.get(sender, {})
	if not bool(combat.get("alive", false)) or _server_reload_finish.has(sender) or str(loadout.get("weapon", "")) != weapon_id:
		return
	var def: Dictionary = SERVER_WEAPONS[weapon_id]
	var ammo_by_weapon: Dictionary = combat.get("ammo", {})
	var current_ammo := int(ammo_by_weapon.get(weapon_id, int(def["mag"])))
	var ammo_item := _ammo_item_for_weapon(weapon_id)
	var inventory: Dictionary = _server_inventory.get(sender, {})
	var reserve_ammo := int(inventory.get(ammo_item, 0))
	if current_ammo >= int(def["mag"]) or reserve_ammo <= 0:
		return
	_server_reload_finish[sender] = {"weapon": weapon_id, "finish": Time.get_ticks_msec() / 1000.0 + float(def["reload"])}
	_broadcast_combat_event({"type": "reload_started", "shooter": sender, "weapon": weapon_id})

func _ammo_item_for_weapon(weapon_id: String) -> String:
	match weapon_id:
		"rifle", "ak": return "rifle_ammo"
		"pistol": return "pistol_ammo"
		"shotgun": return "shotgun_shells"
		"smg": return "rifle_ammo"
		"sniper": return "rifle_ammo"
	return ""

func _process_server_reloads() -> void:
	var now := Time.get_ticks_msec() / 1000.0
	for peer_value in _server_reload_finish.keys():
		var peer_id := int(peer_value)
		var reload_data: Dictionary = _server_reload_finish[peer_id]
		if now < float(reload_data.get("finish", now + 1.0)):
			continue
		_server_reload_finish.erase(peer_id)
		if not _server_combat.has(peer_id):
			continue
		var weapon_id := String(reload_data.get("weapon", ""))
		if not SERVER_WEAPONS.has(weapon_id):
			continue
		var combat: Dictionary = _server_combat[peer_id]
		if not bool(combat.get("alive", false)):
			continue
		var def: Dictionary = SERVER_WEAPONS[weapon_id]
		var ammo_by_weapon: Dictionary = combat.get("ammo", {})
		var ammo_item := _ammo_item_for_weapon(weapon_id)
		var inventory: Dictionary = _server_inventory.get(peer_id, {})
		var current_ammo := int(ammo_by_weapon.get(weapon_id, int(def["mag"])))
		var reserve_ammo := int(inventory.get(ammo_item, 0))
		var transfer := mini(int(def["mag"]) - current_ammo, reserve_ammo)
		if transfer <= 0:
			continue
		current_ammo += transfer
		reserve_ammo -= transfer
		ammo_by_weapon[weapon_id] = current_ammo
		combat["ammo"] = ammo_by_weapon
		_server_combat[peer_id] = combat
		if reserve_ammo <= 0:
			inventory.erase(ammo_item)
		else:
			inventory[ammo_item] = reserve_ammo
		_server_inventory[peer_id] = inventory
		_send_player_inventory(peer_id)
		_broadcast_combat_event({"type": "reload_complete", "shooter": peer_id, "weapon": weapon_id, "ammo": current_ammo, "reserve": reserve_ammo})

func _broadcast_combat_event(event: Dictionary) -> void:
	if not is_server:
		return
	_combat_event_sequence += 1
	var authoritative_event := event.duplicate(true)
	authoritative_event["sequence"] = _combat_event_sequence
	authoritative_event["server_time_ms"] = Time.get_ticks_msec()
	authoritative_event["match_id"] = _match_id
	_rpc_receive_combat_event.rpc(authoritative_event)

@rpc("authority", "reliable", "call_remote")
func _rpc_receive_combat_event(event: Dictionary) -> void:
	if is_server or not event is Dictionary:
		return
	var sequence := int(event.get("sequence", 0))
	if sequence <= _last_combat_event_sequence or sequence <= 0:
		return
	_last_combat_event_sequence = sequence
	var safe_event := event.duplicate(true)
	combat_event_received.emit(safe_event)
	if str(safe_event.get("type", "")) == "eliminated":
		elimination_received.emit(safe_event)

func get_combat_network_diagnostics() -> Dictionary:
	if not is_server:
		return {}
	return _combat_network_metrics.duplicate(true)

func get_authoritative_combat_state(peer_id: int) -> Dictionary:
	if not is_server:
		return {}
	return (_server_combat.get(peer_id, {}) as Dictionary).duplicate(true)

func _broadcast_authoritative_states() -> void:
	if _server_states.is_empty():
		return	
	_server_snapshot_sequence += 1	
	var server_time_ms := Time.get_ticks_msec()
	var packet: Dictionary = {}
	for peer_id: int in _server_states:
		var state: Dictionary = _server_states[peer_id]
		packet[peer_id] = [state["position"], state["yaw"], state["pitch"], state["alive"], int(state.get("team_id", 0)), bool(state.get("is_bot", false)), int(state.get("last_input_sequence", 0)), int(state.get("stance", 0)), bool(state.get("aiming", false)), int(state.get("locomotion_state", 0)), float(state.get("horizontal_speed", 0.0)), float(state.get("vertical_speed", 0.0))]
	_rpc_receive_states.rpc(packet, _server_snapshot_sequence, server_time_ms)

@rpc("authority", "unreliable", "call_remote")
func _rpc_receive_states(packet: Dictionary, snapshot_sequence: int, server_time_ms: int) -> void:
	if is_server:
		return
	var cleaned: Dictionary = {}
	for key in packet:
		var values: Array = packet[key]
		if values.size() < 5 or typeof(values[0]) != TYPE_VECTOR3:
			continue
		cleaned[int(key)] = {"position": values[0], "yaw": float(values[1]), "pitch": float(values[2]), "alive": bool(values[3]), "team_id": int(values[4]), "is_bot": bool(values[5]) if values.size() > 5 else false, "last_input_sequence": int(values[6]) if values.size() > 6 else 0, "stance": clampi(int(values[7]), 0, 2) if values.size() > 7 else 0, "aiming": bool(values[8]) if values.size() > 8 else false, "locomotion_state": clampi(int(values[9]), 0, 2) if values.size() > 9 else 0, "horizontal_speed": clampf(float(values[10]), 0.0, MAX_AUTH_MOVE_SPEED) if values.size() > 10 else 0.0, "vertical_speed": clampf(float(values[11]), -MAX_AUTH_VERTICAL_SPEED, MAX_AUTH_VERTICAL_SPEED) if values.size() > 11 else 0.0}
	var local_peer_id := multiplayer.get_unique_id()
	if cleaned.has(local_peer_id):
		var local_state: Dictionary = cleaned[local_peer_id]
		var acknowledged := int(local_state.get("last_input_sequence", 0))
		# A server snapshot may only acknowledge input the client actually issued.
		# Ignore impossible/future acknowledgements without blocking remote replication.
		if acknowledged > _local_input_sequence:
			_invalid_input_ack_count += 1
		elif acknowledged > _last_acknowledged_input_sequence:
			var acknowledged_prediction: Vector3 = local_state.position
			var prediction_found := false
			for prediction in _local_prediction_history:
				if int(prediction.get("sequence", 0)) == acknowledged:
					acknowledged_prediction = prediction.get("position", local_state.position)
					prediction_found = true
					break
			if not prediction_found:
				_prediction_history_miss_count += 1
			# Retire only entries covered by this monotonic, locally-issued acknowledgement.
			while not _local_prediction_history.is_empty() and int(_local_prediction_history[0].get("sequence", 0)) <= acknowledged:
				_local_prediction_history.pop_front()
			_last_acknowledged_input_sequence = acknowledged
			var error := local_state.position - acknowledged_prediction
			# If history rolled over, the authoritative pose is the safe baseline (zero error).
			local_state_reconciled.emit(local_state.position, error, acknowledged)
	_client_states = cleaned
	remote_snapshot_received.emit(_client_states.duplicate(true), snapshot_sequence, server_time_ms)
	remote_states_changed.emit(_client_states.duplicate(true))

func get_remote_states() -> Dictionary:
	return _client_states.duplicate(true)

## Populate the full 25-region map once per match. The headless server uses the
## same deterministic terrain function as clients, but never loads 3D scenes.
func _seed_match_loot() -> void:
	if not is_server or not _server_loot.is_empty():
		return
	var rng := RandomNumberGenerator.new()
	rng.seed = 169_250_601
	var item_pool := [
		"rifle", "rifle", "smg", "shotgun", "pistol", "sniper",
		"rifle_ammo", "rifle_ammo", "pistol_ammo", "shotgun_shells",
		"medkit", "medkit", "heat_injector", "backpack_small", "backpack_large",
		"rare_key", "mech_interference_key"
	]
	for zone_id: int in MapData.zone_ids():
		var center: Vector2 = MapData.center(zone_id)
		# Six independent pickup points per region, outside the dense central core.
		for slot in 6:
			var angle := TAU * (float(slot) / 6.0) + rng.randf_range(-0.22, 0.22)
			var radius := rng.randf_range(125.0, 235.0)
			var x := center.x + cos(angle) * radius
			var z := center.y + sin(angle) * radius
			var item_id: String = item_pool[rng.randi_range(0, item_pool.size() - 1)]
			var quantity := 1
			if item_id.ends_with("_ammo") or item_id == "shotgun_shells":
				quantity = rng.randi_range(18, 48)
			elif item_id == "medkit" or item_id == "heat_injector":
				quantity = rng.randi_range(1, 2)
			var ground_y := TerrainHeight.height(x, z)
			var loot_id := _next_loot_id
			_next_loot_id += 1
			_server_loot[loot_id] = {"id": item_id, "quantity": mini(quantity, MAX_STACK_PER_ITEM), "position": Vector3(x, ground_y + 0.45, z)}

## Register a server-authored loot pickup from a map/region spawn controller.
## Returns 0 when called by a client or with invalid data.
func register_server_loot(item_id: String, quantity: int, world_position: Vector3) -> int:
	if not is_server or not SERVER_ITEM_IDS.has(item_id) or quantity <= 0:
		return 0
	if absf(world_position.x) > 10000.0 or absf(world_position.z) > 10000.0 or world_position.y < -100.0 or world_position.y > 2000.0:
		return 0
	var loot_id := _next_loot_id
	_next_loot_id += 1
	_server_loot[loot_id] = {"id": item_id, "quantity": mini(quantity, MAX_STACK_PER_ITEM), "position": world_position}
	_broadcast_loot_snapshot()
	return loot_id

## Clients request a pickup by server-issued loot ID; no client item/position data.
func request_loot_pickup(loot_id: int) -> void:
	if connected and not is_server and match_started and loot_id > 0:
		_rpc_request_loot_pickup.rpc_id(1, loot_id)

@rpc("any_peer", "reliable", "call_remote")
func _rpc_request_loot_pickup(loot_id: int) -> void:
	if not is_server or not match_started:
		return
	var sender := multiplayer.get_remote_sender_id()
	if not human_peer_ids.has(sender) or not _server_states.has(sender) or not _server_inventory.has(sender):
		return
	if not _server_combat.has(sender) or not bool(_server_combat[sender].get("alive", false)):
		return
	if not _server_loot.has(loot_id):
		return
	var loot: Dictionary = _server_loot[loot_id]
	var player_state: Dictionary = _server_states[sender]
	var player_position: Vector3 = player_state.get("position", Vector3.ZERO)
	var loot_position: Vector3 = loot.get("position", Vector3.ZERO)
	if player_position.distance_to(loot_position) > LOOT_PICKUP_DISTANCE:
		return
	var inventory: Dictionary = _server_inventory[sender]
	var item_id := String(loot.get("id", ""))
	var quantity := int(loot.get("quantity", 0))
	if not SERVER_ITEM_IDS.has(item_id) or quantity <= 0:
		return
	var current := int(inventory.get(item_id, 0))
	var accepted := mini(quantity, MAX_STACK_PER_ITEM - current)
	if accepted <= 0:
		return
	var used_slots := 0
	for key in inventory:
		if int(inventory[key]) > 0:
			used_slots += 1
	var loadout: Dictionary = _server_loadouts.get(sender, {})
	var slot_limit := clampi(int(loadout.get("slot_capacity", MAX_INVENTORY_SLOTS)), 1, 40)
	if current <= 0 and used_slots >= slot_limit:
		return
	inventory[item_id] = current + accepted
	_server_inventory[sender] = inventory
	if SERVER_WEAPONS.has(item_id):
		var current_loadout: Dictionary = _server_loadouts.get(sender, {})
		if str(current_loadout.get("weapon", "")) == "":
			current_loadout["weapon"] = "ak" if item_id == "rifle" else item_id
			_server_loadouts[sender] = current_loadout
			_broadcast_player_loadout(sender)
	if accepted >= quantity:
		_server_loot.erase(loot_id)
	else:
		loot["quantity"] = quantity - accepted
		_server_loot[loot_id] = loot
	_broadcast_loot_snapshot()
	_send_player_inventory(sender)

## Drop requests also carry IDs/amount only. The server chooses the drop position.
func request_loot_drop(item_id: String, quantity: int = 1) -> void:
	if connected and not is_server and match_started and SERVER_ITEM_IDS.has(item_id) and quantity > 0:
		_rpc_request_loot_drop.rpc_id(1, item_id, mini(quantity, MAX_STACK_PER_ITEM))

@rpc("any_peer", "reliable", "call_remote")
func _rpc_request_loot_drop(item_id: String, quantity: int) -> void:
	if not is_server or not match_started or not SERVER_ITEM_IDS.has(item_id) or quantity <= 0:
		return
	var sender := multiplayer.get_remote_sender_id()
	if not human_peer_ids.has(sender) or not _server_inventory.has(sender) or not _server_states.has(sender):
		return
	if not _server_combat.has(sender) or not bool(_server_combat[sender].get("alive", false)):
		return
	var inventory: Dictionary = _server_inventory[sender]
	var owned := int(inventory.get(item_id, 0))
	var amount := mini(quantity, owned)
	if amount <= 0:
		return
	var remaining := owned - amount
	if remaining == 0:
		inventory.erase(item_id)
	else:
		inventory[item_id] = remaining
	_server_inventory[sender] = inventory
	var loadout: Dictionary = _server_loadouts.get(sender, {})
	if str(loadout.get("weapon", "")) == item_id:
		loadout["weapon"] = ""
	if str(loadout.get("backpack", "")) == item_id:
		loadout["backpack"] = "backpack_small"
		loadout["slot_capacity"] = 24
	_server_loadouts[sender] = loadout
	_broadcast_player_loadout(sender)
	var state: Dictionary = _server_states[sender]
	var position: Vector3 = state.get("position", Vector3.ZERO)
	var yaw := float(state.get("yaw", 0.0))
	var drop_position := position + Vector3(sin(yaw), 0.0, cos(yaw)) * 1.5
	register_server_loot(item_id, amount, drop_position)
	_send_player_inventory(sender)

@rpc("authority", "reliable", "call_remote")
func _rpc_receive_inventory(inventory: Dictionary) -> void:
	if is_server:
		return
	var safe_inventory: Dictionary = {}
	for key in inventory:
		if SERVER_ITEM_IDS.has(str(key)):
			var count := clampi(int(inventory[key]), 0, MAX_STACK_PER_ITEM)
			if count > 0:
				safe_inventory[str(key)] = count
	_client_inventory = safe_inventory.duplicate(true)
	player_inventory_changed.emit(multiplayer.get_unique_id(), safe_inventory)

## Equip/use requests are intents only. The server validates ownership and applies state.
func request_equip_item(item_id: String) -> void:
	if connected and not is_server and match_started and SERVER_ITEM_IDS.has(item_id):
		_rpc_request_equip_item.rpc_id(1, item_id)

@rpc("any_peer", "reliable", "call_remote")
func _rpc_request_equip_item(item_id: String) -> void:
	if not is_server or not match_started or not SERVER_ITEM_IDS.has(item_id):
		return
	var sender := multiplayer.get_remote_sender_id()
	if not human_peer_ids.has(sender) or not _server_inventory.has(sender) or not _server_loadouts.has(sender):
		return
	var combat_state: Dictionary = _server_combat.get(sender, {})
	if not bool(combat_state.get("alive", false)):
		return
	var inventory: Dictionary = _server_inventory[sender]
	if int(inventory.get(item_id, 0)) <= 0:
		return
	var loadout: Dictionary = _server_loadouts[sender]
	if SERVER_WEAPONS.has(item_id):
		loadout["weapon"] = "ak" if item_id == "rifle" else item_id
	elif item_id == "backpack_small" or item_id == "backpack_large":
		loadout["backpack"] = item_id
		loadout["slot_capacity"] = 24 if item_id == "backpack_small" else 40
	else:
		return
	_server_loadouts[sender] = loadout
	_broadcast_player_loadout(sender)

func request_use_item(item_id: String) -> void:
	if connected and not is_server and match_started and ["medkit", "heat_injector"].has(item_id):
		_rpc_request_use_item.rpc_id(1, item_id)

@rpc("any_peer", "reliable", "call_remote")
func _rpc_request_use_item(item_id: String) -> void:
	if not is_server or not match_started or not ["medkit", "heat_injector"].has(item_id):
		return
	var sender := multiplayer.get_remote_sender_id()
	if not human_peer_ids.has(sender) or not _server_inventory.has(sender) or not _server_combat.has(sender):
		return
	var combat: Dictionary = _server_combat[sender]
	if not bool(combat.get("alive", false)) or float(combat.get("health", 0.0)) >= 100.0:
		return
	var inventory: Dictionary = _server_inventory[sender]
	if int(inventory.get(item_id, 0)) <= 0:
		return
	var heal_amount := 45.0 if item_id == "medkit" else 25.0
	combat["health"] = minf(100.0, float(combat.get("health", 100.0)) + heal_amount)
	_server_combat[sender] = combat
	var remaining := int(inventory[item_id]) - 1
	if remaining <= 0:
		inventory.erase(item_id)
	else:
		inventory[item_id] = remaining
	_server_inventory[sender] = inventory
	var loadout: Dictionary = _server_loadouts.get(sender, {})
	loadout["health"] = float(combat["health"])
	_server_loadouts[sender] = loadout
	_send_player_inventory(sender)
	_broadcast_player_loadout(sender)
	_broadcast_combat_event({"type": "heal", "player": sender, "health": float(combat["health"]), "item": item_id})

func _send_player_inventory(peer_id: int) -> void:
	if not is_server or not _server_inventory.has(peer_id):
		return
	_rpc_receive_inventory.rpc_id(peer_id, _server_inventory[peer_id].duplicate(true))
	if _server_loadouts.has(peer_id):
		_rpc_receive_player_loadout.rpc_id(peer_id, peer_id, _server_loadouts[peer_id].duplicate(true))

func _broadcast_player_loadout(peer_id: int) -> void:
	if is_server and _server_loadouts.has(peer_id):
		_rpc_receive_player_loadout.rpc(peer_id, _server_loadouts[peer_id].duplicate(true))

@rpc("authority", "reliable", "call_remote")
func _rpc_receive_player_loadout(peer_id: int, loadout: Dictionary) -> void:
	if is_server:
		return
	var safe := {
		"weapon": str(loadout.get("weapon", "")),
		"backpack": str(loadout.get("backpack", "backpack_small")),
		"slot_capacity": clampi(int(loadout.get("slot_capacity", 24)), 1, 40),
		"health": clampf(float(loadout.get("health", 100.0)), 0.0, 100.0),
		"max_health": 100.0
	}
	if safe["weapon"] != "" and not SERVER_WEAPONS.has(safe["weapon"]):
		safe["weapon"] = ""
	if not ["backpack_small", "backpack_large"].has(safe["backpack"]):
		safe["backpack"] = "backpack_small"
	_client_loadouts[peer_id] = safe.duplicate(true)
	player_loadout_changed.emit(peer_id, safe)

func get_client_player_state() -> Dictionary:
	return _client_states.get(multiplayer.get_unique_id(), {}).duplicate(true)

func get_client_inventory() -> Dictionary:
	return _client_inventory.duplicate(true)

func get_client_loadout(peer_id: int) -> Dictionary:
	return (_client_loadouts.get(peer_id, {}) as Dictionary).duplicate(true)

func get_server_inventory(peer_id: int) -> Dictionary:
	if not is_server:
		return {}
	return (_server_inventory.get(peer_id, {}) as Dictionary).duplicate(true)

func get_server_loot_snapshot() -> Dictionary:
	if is_server:
		return _server_loot.duplicate(true)
	return _client_loot.duplicate(true)

func _broadcast_loot_snapshot() -> void:
	if not is_server:
		return
	_rpc_receive_loot_snapshot.rpc(_server_loot.duplicate(true))

@rpc("authority", "reliable", "call_remote")
func _rpc_receive_loot_snapshot(snapshot: Dictionary) -> void:
	if is_server:
		return
	var safe_snapshot: Dictionary = {}
	for key in snapshot:
		var entry: Variant = snapshot[key]
		if not entry is Dictionary:
			continue
		var item_id := str(entry.get("id", ""))
		var quantity := int(entry.get("quantity", 0))
		var position: Variant = entry.get("position", Vector3.ZERO)
		if SERVER_ITEM_IDS.has(item_id) and quantity > 0 and position is Vector3:
			safe_snapshot[int(key)] = {"id": item_id, "quantity": mini(quantity, MAX_STACK_PER_ITEM), "position": position}
	_client_loot = safe_snapshot
	loot_state_changed.emit(_client_loot.duplicate(true))

func _emit_status(message: String) -> void:
	status_changed.emit(message)
