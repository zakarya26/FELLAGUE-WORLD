extends Node
class_name FellagueGameplayReplication

## Client-side presentation bridge for the authoritative ENet state stream.
## It buffers server snapshots and interpolates remote players; it never decides hits,
## health, inventory, damage, or match results.

signal remote_pose_updated(peer_id: int, position: Vector3, yaw: float, pitch: float, alive: bool)
signal remote_animation_state_updated(peer_id: int, stance: int, aiming: bool, locomotion_state: int, horizontal_speed: float, vertical_speed: float)
signal replication_health_changed(buffered_peers: int)
signal local_reconciliation_visual_offset_changed(offset: Vector3, acknowledged_input_sequence: int)

const BASE_INTERPOLATION_DELAY := 0.085
const MIN_INTERPOLATION_DELAY := 0.075
const MAX_INTERPOLATION_DELAY := 0.20
const RTT_INTERPOLATION_WEIGHT := 0.18
const LOSS_INTERPOLATION_STEP := 0.018
const CLEAN_SNAPSHOTS_TO_RECOVER := 4
const MAX_EXTRAPOLATION := 0.045
const MAX_EXTRAPOLATION_SPEED := 14.0
const TELEPORT_RESET_DISTANCE := 35.0
const MAX_SNAPSHOTS_PER_PEER := 8
const MAX_BUFFERED_PEERS := 64
const MAX_LOCAL_VISUAL_CORRECTION := 2.0
const LOCAL_CORRECTION_DECAY_RATE := 14.0

var _buffers: Dictionary = {}
var _last_emitted: Dictionary = {}
var _last_authoritative: Dictionary = {}
var _last_velocity: Dictionary = {}
var _last_snapshot_sequence: int = -1
var _last_server_time_ms: int = -1
var _stale_snapshot_count: int = 0
var _missing_snapshot_count: int = 0
var _received_snapshot_count: int = 0
var _last_snapshot_gap: int = 0
var _consecutive_loss_events: int = 0
var _clean_snapshots_since_loss: int = 0
var _loss_recovery_events: int = 0
var _local_visual_correction_offset: Vector3 = Vector3.ZERO
var _local_reconciliation_count: int = 0
var _local_large_correction_count: int = 0

func _ready() -> void:
	if not NetSession.remote_snapshot_received.is_connected(_on_remote_snapshot_received):
		NetSession.remote_snapshot_received.connect(_on_remote_snapshot_received)
	if not NetSession.match_allocated.is_connected(_on_match_allocated):
		NetSession.match_allocated.connect(_on_match_allocated)
	if not NetSession.local_state_reconciled.is_connected(_on_local_state_reconciled):
		NetSession.local_state_reconciled.connect(_on_local_state_reconciled)

func _on_match_allocated(_human_count: int, _bot_count: int, _peer_ids: Array) -> void:
	clear()

func _process(delta: float) -> void:
	emit_interpolated_poses()
	_decay_local_visual_correction(delta)

func _on_local_state_reconciled(_authoritative_position: Vector3, position_error: Vector3, acknowledged_input_sequence: int) -> void:
	## Reconciliation affects presentation only. Server movement and hit validation stay authoritative.
	if not _is_finite_vector(position_error):
		return
	_local_reconciliation_count += 1
	var correction := -position_error
	if correction.length() > MAX_LOCAL_VISUAL_CORRECTION:
		_local_large_correction_count += 1
		_local_visual_correction_offset = Vector3.ZERO
	else:
		_local_visual_correction_offset += correction
		if _local_visual_correction_offset.length() > MAX_LOCAL_VISUAL_CORRECTION:
			_local_visual_correction_offset = _local_visual_correction_offset.normalized() * MAX_LOCAL_VISUAL_CORRECTION
	local_reconciliation_visual_offset_changed.emit(_local_visual_correction_offset, acknowledged_input_sequence)

func _decay_local_visual_correction(delta: float) -> void:
	if delta <= 0.0 or _local_visual_correction_offset.is_zero_approx():
		return
	_local_visual_correction_offset = _local_visual_correction_offset.move_toward(Vector3.ZERO, LOCAL_CORRECTION_DECAY_RATE * delta)
	if _local_visual_correction_offset.length() < 0.001:
		_local_visual_correction_offset = Vector3.ZERO

func get_local_visual_correction_offset() -> Vector3:
	return _local_visual_correction_offset

func _is_finite_vector(value: Vector3) -> bool:
	return is_finite(value.x) and is_finite(value.y) and is_finite(value.z)

func submit_local_pose(position: Vector3, yaw: float, pitch: float, alive: bool = true, aiming: bool = false, stance: int = 0) -> void:
	## Forward a sample only; server-side movement/combat validation remains authoritative.
	NetSession.submit_local_state(position, yaw, pitch, alive, aiming, stance)

func _on_remote_states_changed(states: Dictionary) -> void:
	_on_remote_snapshot_received(states, _last_snapshot_sequence + 1, Time.get_ticks_msec())

func _on_remote_snapshot_received(states: Dictionary, snapshot_sequence: int, server_time_ms: int) -> void:
	if snapshot_sequence <= _last_snapshot_sequence or server_time_ms < _last_server_time_ms:
		_stale_snapshot_count += 1
		return
	if _last_snapshot_sequence >= 0 and snapshot_sequence > _last_snapshot_sequence + 1:
		_last_snapshot_gap = snapshot_sequence - _last_snapshot_sequence - 1
		_missing_snapshot_count += _last_snapshot_gap
		_consecutive_loss_events += 1
		_clean_snapshots_since_loss = 0
	else:
		_last_snapshot_gap = 0
		if _consecutive_loss_events > 0:
			_clean_snapshots_since_loss += 1
			if _clean_snapshots_since_loss >= CLEAN_SNAPSHOTS_TO_RECOVER:
				_consecutive_loss_events = 0
				_clean_snapshots_since_loss = 0
				_loss_recovery_events += 1
	_received_snapshot_count += 1
	_last_snapshot_sequence = snapshot_sequence
	_last_server_time_ms = server_time_ms
	var now := Time.get_ticks_usec() / 1000000.0
	var active_peer_ids: Dictionary = {}
	for raw_peer_id in states:
		active_peer_ids[int(raw_peer_id)] = true
	for buffered_id in _buffers.keys():
		if not active_peer_ids.has(int(buffered_id)):
			_buffers.erase(buffered_id)
			_last_authoritative.erase(buffered_id)
			_last_velocity.erase(buffered_id)
	for raw_peer_id in states:
		var peer_id := int(raw_peer_id)
		if peer_id == multiplayer.get_unique_id():
			continue
		var state: Dictionary = states[raw_peer_id]
		if not state.has("position") or not (state["position"] is Vector3):
			continue
		var samples: Array = _buffers.get(peer_id, [])
		var sample := {"time": now, "server_time_ms": server_time_ms, "sequence": snapshot_sequence, "position": state.position, "yaw": float(state.get("yaw", 0.0)), "pitch": float(state.get("pitch", 0.0)), "alive": bool(state.get("alive", true)), "stance": clampi(int(state.get("stance", 0)), 0, 2), "aiming": bool(state.get("aiming", false)), "locomotion_state": clampi(int(state.get("locomotion_state", 0)), 0, 2), "horizontal_speed": clampf(float(state.get("horizontal_speed", 0.0)), 0.0, 12.0), "vertical_speed": clampf(float(state.get("vertical_speed", 0.0)), -18.0, 18.0)}
		if not samples.is_empty():
			var previous: Dictionary = samples[-1]
			var elapsed := now - float(previous.time)
			if elapsed <= 0.0:
				continue
			var displacement: Vector3 = sample.position - previous.position
			if displacement.length() > TELEPORT_RESET_DISTANCE:
				samples.clear()
				_last_velocity.erase(peer_id)
			else:
				_last_velocity[peer_id] = displacement / maxf(elapsed, 0.001)
			sample["velocity"] = _last_velocity.get(peer_id, Vector3.ZERO)
		samples.append(sample)
		while samples.size() > MAX_SNAPSHOTS_PER_PEER:
			samples.pop_front()
		_buffers[peer_id] = samples
		_last_authoritative[peer_id] = sample.duplicate(true)
	while _buffers.size() > MAX_BUFFERED_PEERS:
		var oldest_id = _buffers.keys()[0]
		_buffers.erase(oldest_id)
		_last_authoritative.erase(oldest_id)
		_last_velocity.erase(oldest_id)
	replication_health_changed.emit(_buffers.size())

func get_interpolated_pose(peer_id: int, now_seconds: float = -1.0) -> Dictionary:
	var samples: Array = _buffers.get(peer_id, [])
	if samples.is_empty():
		return {}
	var jitter_seconds := clampf(NetSession.network_jitter_ms / 1000.0, 0.0, 0.095)
	var rtt_seconds := clampf(NetSession.network_rtt_ms / 1000.0, 0.0, 0.25)
	var adaptive_delay := BASE_INTERPOLATION_DELAY + jitter_seconds * 0.9 + rtt_seconds * RTT_INTERPOLATION_WEIGHT
	# Briefly increase the render buffer after observed loss so the next authoritative
	# samples can arrive before rendering; bounded to avoid sluggish combat response.
	adaptive_delay += minf(float(_consecutive_loss_events) * LOSS_INTERPOLATION_STEP, MAX_INTERPOLATION_DELAY - BASE_INTERPOLATION_DELAY)
	var interpolation_delay := clampf(adaptive_delay, MIN_INTERPOLATION_DELAY, MAX_INTERPOLATION_DELAY)
	var render_time := (Time.get_ticks_usec() / 1000000.0 if now_seconds < 0.0 else now_seconds) - interpolation_delay
	while samples.size() > 2 and float(samples[1].time) <= render_time:
		samples.pop_front()
	_buffers[peer_id] = samples
	var a: Dictionary = samples[0]
	if samples.size() >= 2:
		var b: Dictionary = samples[1]
		var span := maxf(0.0001, float(b.time) - float(a.time))
		var weight := clampf((render_time - float(a.time)) / span, 0.0, 1.0)
		var yaw_delta := wrapf(float(b.yaw) - float(a.yaw), -PI, PI)
		return {"position": a.position.lerp(b.position, weight), "yaw": wrapf(float(a.yaw) + yaw_delta * weight, -PI, PI), "pitch": lerpf(float(a.pitch), float(b.pitch), weight), "alive": bool(b.alive), "stance": int(a.stance) if weight < 0.5 else int(b.stance), "aiming": bool(a.aiming) if weight < 0.5 else bool(b.aiming), "locomotion_state": int(a.locomotion_state) if weight < 0.5 else int(b.locomotion_state), "horizontal_speed": lerpf(float(a.horizontal_speed), float(b.horizontal_speed), weight), "vertical_speed": lerpf(float(a.vertical_speed), float(b.vertical_speed), weight)}
	var result := a.duplicate(true)
	var extrapolation := 0.0 if not bool(a.get("alive", true)) else clampf(render_time - float(a.time), 0.0, MAX_EXTRAPOLATION)
	var velocity: Vector3 = a.get("velocity", _last_velocity.get(peer_id, Vector3.ZERO))
	if velocity.length() > MAX_EXTRAPOLATION_SPEED:
		velocity = velocity.normalized() * MAX_EXTRAPOLATION_SPEED
	result["position"] = a.position + velocity * extrapolation
	result["extrapolation_seconds"] = extrapolation
	return result

func emit_interpolated_poses(now_seconds: float = -1.0) -> void:
	for peer_id in _buffers:
		var pose := get_interpolated_pose(int(peer_id), now_seconds)
		if not pose.is_empty():
			remote_pose_updated.emit(int(peer_id), pose.position, float(pose.yaw), float(pose.pitch), bool(pose.alive))
			remote_animation_state_updated.emit(int(peer_id), int(pose.get("stance", 0)), bool(pose.get("aiming", false)), int(pose.get("locomotion_state", 0)), float(pose.get("horizontal_speed", 0.0)), float(pose.get("vertical_speed", 0.0)))

func clear() -> void:
	_buffers.clear()
	_last_emitted.clear()
	_last_authoritative.clear()
	_last_velocity.clear()
	_local_visual_correction_offset = Vector3.ZERO
	_local_reconciliation_count = 0
	_local_large_correction_count = 0
	_last_snapshot_sequence = -1
	_last_server_time_ms = -1
	_stale_snapshot_count = 0
	_missing_snapshot_count = 0
	_received_snapshot_count = 0
	_last_snapshot_gap = 0
	_consecutive_loss_events = 0
	_clean_snapshots_since_loss = 0
	_loss_recovery_events = 0
	replication_health_changed.emit(0)

func get_replication_diagnostics() -> Dictionary:
	return {
		"received_snapshots": _received_snapshot_count,
		"missing_snapshots": _missing_snapshot_count,
		"last_snapshot_gap": _last_snapshot_gap,
		"stale_snapshots": _stale_snapshot_count,
		"buffered_peers": _buffers.size(),
		"last_snapshot_sequence": _last_snapshot_sequence,
		"last_server_time_ms": _last_server_time_ms,
		"consecutive_loss_events": _consecutive_loss_events,
		"clean_snapshots_since_loss": _clean_snapshots_since_loss,
		"loss_recovery_events": _loss_recovery_events,
		"local_reconciliation_count": _local_reconciliation_count,
		"local_large_correction_count": _local_large_correction_count,
		"local_visual_correction_magnitude": _local_visual_correction_offset.length()
	}
