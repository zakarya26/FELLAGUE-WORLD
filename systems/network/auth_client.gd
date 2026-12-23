extends Node
class_name FellagueAuthClient

signal authentication_finished(success: bool, message: String, profile: Dictionary)

const RegionDirectory = preload("res://systems/network/region_directory.gd")

var access_token: String = ""
var profile: Dictionary = {}
var region_id: String = ""
var api_base_url: String = ""
var _request: HTTPRequest
var _pending: bool = false

func _ready() -> void:
	_request = HTTPRequest.new()
	_request.timeout = 12.0
	add_child(_request)
	_request.request_completed.connect(_on_request_completed)

func is_authenticated_for(region: String) -> bool:
	return not access_token.is_empty() and region_id == region and not profile.is_empty()

func register_account(base_url: String, region: String, username: String, password: String) -> Error:
	return _send_auth_request(base_url, region, "/v1/register", username, password)

func login_account(base_url: String, region: String, username: String, password: String) -> Error:
	return _send_auth_request(base_url, region, "/v1/login", username, password)

func _send_auth_request(base_url: String, region: String, path: String, username: String, password: String) -> Error:
	if _pending:
		return ERR_BUSY
	var normalized_url := base_url.strip_edges().trim_suffix("/")
	if not (normalized_url.begins_with("https://") or normalized_url.begins_with("http://127.0.0.1") or normalized_url.begins_with("http://localhost")):
		return ERR_INVALID_PARAMETER
	if RegionDirectory.get_region(region).is_empty() or username.strip_edges().is_empty() or password.is_empty():
		return ERR_INVALID_PARAMETER
	var headers := PackedStringArray(["Content-Type: application/json", "Accept: application/json"])
	var body := JSON.stringify({"username": username.strip_edges(), "password": password})
	api_base_url = normalized_url
	region_id = region
	_pending = true
	var err := _request.request(normalized_url + path, headers, HTTPClient.METHOD_POST, body)
	if err != OK:
		_pending = false
	return err

func clear_session() -> void:
	access_token = ""
	profile.clear()
	region_id = ""

func _on_request_completed(result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	_pending = false
	var parsed: Variant = JSON.parse_string(body.get_string_from_utf8())
	if result != HTTPRequest.RESULT_SUCCESS:
		authentication_finished.emit(false, "تعذر الوصول إلى خدمة الحسابات. تحقق من عنوان API والاتصال.", {})
		return
	if response_code < 200 or response_code >= 300 or not parsed is Dictionary:
		var message := "فشل تسجيل الحساب أو الدخول."
		if parsed is Dictionary:
			message = str(parsed.get("message", parsed.get("error", message)))
		authentication_finished.emit(false, message, {})
		return
	access_token = str(parsed.get("access_token", ""))
	profile = parsed.get("profile", {}) if parsed.get("profile", {}) is Dictionary else {}
	if access_token.is_empty() or profile.is_empty() or str(profile.get("region", "")) != region_id:
		clear_session()
		authentication_finished.emit(false, "استجابة خدمة الحسابات غير صالحة أو تخص منطقة أخرى.", {})
		return
	authentication_finished.emit(true, "تم تسجيل الدخول بنجاح: %s" % str(profile.get("username", "Player")), profile.duplicate(true))
