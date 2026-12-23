extends Node
class_name FellagueVehicleGarageAPI

## Authenticated regional account API adapter. Ownership and cosmetics are
## always resolved by the account service from the bearer token.
signal inventory_loaded(success: bool, vehicles: Array, message: String)
signal cosmetics_saved(success: bool, vehicle_id: String, message: String)

var _request: HTTPRequest
var _pending_action := ""
var _pending_vehicle_id := ""
var _pending_region := ""

func _ready() -> void:
	_request = HTTPRequest.new()
	_request.timeout = 12.0
	add_child(_request)
	_request.request_completed.connect(_on_request_completed)

func request_inventory() -> Error:
	if not AuthClient.is_authenticated_for(AuthClient.region_id):
		return ERR_UNAUTHORIZED
	if _request.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED or not _pending_action.is_empty():
		return ERR_BUSY
	_pending_action = "inventory"
	_pending_region = AuthClient.region_id
	var headers := PackedStringArray(["Authorization: Bearer " + AuthClient.access_token, "Accept: application/json"])
	var err := _request.request(AuthClient.api_base_url + "/v1/vehicles", headers, HTTPClient.METHOD_GET)
	if err != OK:
		_pending_action = ""
	return err

func save_cosmetics(vehicle_id: String, paint_id: String, rim_finish_id: String, decal_id: String) -> Error:
	if not AuthClient.is_authenticated_for(AuthClient.region_id):
		return ERR_UNAUTHORIZED
	if vehicle_id.is_empty() or vehicle_id.length() > 96:
		return ERR_INVALID_PARAMETER
	if _request.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED or not _pending_action.is_empty():
		return ERR_BUSY
	_pending_action = "save_cosmetics"
	_pending_vehicle_id = vehicle_id
	var headers := PackedStringArray(["Authorization: Bearer " + AuthClient.access_token, "Content-Type: application/json", "Accept: application/json"])
	var body := JSON.stringify({"vehicle_id": vehicle_id, "paint_id": paint_id, "rim_finish_id": rim_finish_id, "decal_id": decal_id})
	var err := _request.request(AuthClient.api_base_url + "/v1/vehicles/cosmetics", headers, HTTPClient.METHOD_POST, body)
	if err != OK:
		_pending_action = ""
		_pending_vehicle_id = ""
	return err

func _on_request_completed(result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	var action := _pending_action
	var vehicle_id := _pending_vehicle_id
	_pending_action = ""
	_pending_vehicle_id = ""
	var parsed: Variant = JSON.parse_string(body.get_string_from_utf8())
	var ok := result == HTTPRequest.RESULT_SUCCESS and response_code >= 200 and response_code < 300 and parsed is Dictionary
	if action == "inventory":
		if ok and str(parsed.get("region", "")) == _pending_region and parsed.get("vehicles", []) is Array:
			inventory_loaded.emit(true, parsed.get("vehicles", []), "تم تحميل مركبات الحساب من قاعدة بيانات المنطقة.")
		else:
			var message := "تعذر تحميل مخزون المركبات من خدمة الحسابات."
			if parsed is Dictionary:
				message = str(parsed.get("message", parsed.get("error", message)))
			inventory_loaded.emit(false, [], message)
	elif action == "save_cosmetics":
		var message := "تم حفظ تخصيص المركبة في حسابك." if ok else "رفضت خدمة الحسابات حفظ التخصيص؛ تحقق من الملكية والخيارات."
		if not ok and parsed is Dictionary:
			message = str(parsed.get("message", parsed.get("error", message)))
		cosmetics_saved.emit(ok, vehicle_id, message)
