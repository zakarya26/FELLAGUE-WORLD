extends Node
class_name FellagueMatchmakingClient

signal matchmaking_finished(success: bool, message: String, allocation: Dictionary)
signal reconnect_finished(success: bool, message: String, allocation: Dictionary)

const RegionDirectory = preload("res://systems/network/region_directory.gd")

var _request: HTTPRequest
var _heartbeat_request: HTTPRequest
var _heartbeat_timer: Timer
var _pending: bool = false
var _region_id: String = ""
var _gateway_url: String = ""
var _access_token: String = ""
var _request_kind: String = "queue"
var _has_reservation: bool = false

static func _valid_server_host(host: String) -> bool:
	var value := host.strip_edges()
	if value.is_empty() or value.length() > 253:
		return false
	if value.contains(" ") or value.contains("\t") or value.contains("\n") or value.contains("/") or value.contains("@") or value.contains("?") or value.contains("#"):
		return false
	if value.begins_with("http:") or value.begins_with("https:"):
		return false
	if value.is_valid_ip_address():
		return true
	if value.to_lower() == "localhost":
		return true
	if not value.contains(".") and not value.contains(":"):
		return false
	if value.contains(":"):
		# Bracketed and unbracketed IPv6 addresses are accepted only as valid IPs.
		return false
	for label: String in value.split("."):
		if label.is_empty() or label.length() > 63 or label.begins_with("-") or label.ends_with("-"):
			return false
		for ch: String in label:
			if not ((ch >= "a" and ch <= "z") or (ch >= "A" and ch <= "Z") or (ch >= "0" and ch <= "9") or ch == "-"):
				return false
	return true

static func _valid_allocation_port(value: Variant) -> bool:
	if typeof(value) == TYPE_BOOL:
		return false
	if typeof(value) != TYPE_INT:
		return false
	return int(value) >= 1 and int(value) <= 65535

func _ready() -> void:
	_request = HTTPRequest.new()
	_request.timeout = 15.0
	add_child(_request)
	_request.request_completed.connect(_on_request_completed)
	_heartbeat_request = HTTPRequest.new()
	_heartbeat_request.name = "MatchReservationHeartbeat"
	_heartbeat_request.timeout = 8.0
	add_child(_heartbeat_request)
	_heartbeat_request.request_completed.connect(_on_heartbeat_completed)
	_heartbeat_timer = Timer.new()
	_heartbeat_timer.name = "MatchReservationHeartbeatTimer"
	_heartbeat_timer.wait_time = 30.0
	_heartbeat_timer.one_shot = false
	add_child(_heartbeat_timer)
	_heartbeat_timer.timeout.connect(_send_heartbeat)

func play_now(gateway_url: String, region: String, access_token: String) -> Error:
	if _pending:
		return ERR_BUSY
	var base_url := gateway_url.strip_edges().trim_suffix("/")
	if not (base_url.begins_with("https://") or base_url.begins_with("http://127.0.0.1") or base_url.begins_with("http://localhost")):
		return ERR_INVALID_PARAMETER
	if RegionDirectory.get_region(region).is_empty() or access_token.is_empty():
		return ERR_INVALID_PARAMETER
	var headers := PackedStringArray([
		"Authorization: Bearer " + access_token,
		"Content-Type: application/json",
		"Accept: application/json"
	])
	_region_id = region
	_gateway_url = base_url
	_access_token = access_token
	_request_kind = "play"
	_pending = true
	var err := _request.request(base_url + "/v1/play", headers, HTTPClient.METHOD_POST, "{}")
	if err != OK:
		_pending = false
	return err

func reconnect_to_reserved_match() -> Error:
	if _pending or not _has_reservation or _gateway_url.is_empty() or _access_token.is_empty():
		return ERR_UNAVAILABLE
	var headers := PackedStringArray([
		"Authorization: Bearer " + _access_token,
		"Content-Type: application/json",
		"Accept: application/json"
	])
	_request_kind = "reconnect"
	_pending = true
	var err := _request.request(_gateway_url + "/v1/matchmaking/reconnect", headers, HTTPClient.METHOD_POST, "{}")
	if err != OK:
		_pending = false
	return err

func clear_reservation() -> void:
	_has_reservation = false
	_heartbeat_timer.stop()
	_gateway_url = ""
	_access_token = ""
	_region_id = ""

func _send_heartbeat() -> void:
	if not _has_reservation or _pending or _heartbeat_request.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	var headers := PackedStringArray(["Authorization: Bearer " + _access_token, "Content-Type: application/json"])
	_heartbeat_request.request(_gateway_url + "/v1/matchmaking/heartbeat", headers, HTTPClient.METHOD_POST, "{}")

func _on_heartbeat_completed(_result: int, response_code: int, _headers: PackedStringArray, _body: PackedByteArray) -> void:
	if response_code == 401 or response_code == 404:
		_has_reservation = false
		_heartbeat_timer.stop()

func _on_request_completed(result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	_pending = false
	var parsed: Variant = JSON.parse_string(body.get_string_from_utf8())
	if result != HTTPRequest.RESULT_SUCCESS:
		if _request_kind == "reconnect":
			reconnect_finished.emit(false, "تعذر الوصول إلى خدمة استرجاع المباراة.", {})
		else:
			matchmaking_finished.emit(false, "تعذر الوصول إلى خدمة توزيع المباريات. تحقق من الإنترنت.", {})
		return
	if response_code < 200 or response_code >= 300 or not parsed is Dictionary:
		var reason := "لم نتمكن من تخصيص مباراة. حاول مجدداً."
		if parsed is Dictionary:
			reason = str(parsed.get("message", parsed.get("error", reason)))
		if _request_kind == "reconnect":
			reconnect_finished.emit(false, reason, {})
		else:
			matchmaking_finished.emit(false, reason, {})
		return
	var allocation: Dictionary = parsed
	var host := str(allocation.get("host", "")).strip_edges()
	var port_is_valid := _valid_allocation_port(allocation.get("port", null))
	if str(allocation.get("region", "")).strip_edges() != _region_id or not _valid_server_host(host) or not port_is_valid:
		if _request_kind == "reconnect":
			reconnect_finished.emit(false, "استجابة استرجاع المباراة غير صالحة أو تخص منطقة أخرى.", {})
		else:
			matchmaking_finished.emit(false, "استجابة نظام المطابقة غير صالحة أو تخص منطقة أخرى.", {})
		return
	_has_reservation = true
	if not _heartbeat_timer.is_stopped():
		_heartbeat_timer.stop()
	_heartbeat_timer.start()
	var action_text := "تم استرجاع اتصال المباراة" if _request_kind == "reconnect" else "تم العثور على مباراة تلقائياً"
	var message := "%s %s — %d / 60 لاعباً محجوزاً" % [action_text, _region_id.to_upper(), int(allocation.get("reserved_players", 0))]
	if _request_kind == "reconnect":
		reconnect_finished.emit(true, message, allocation.duplicate(true))
	else:
		matchmaking_finished.emit(true, message, allocation.duplicate(true))
