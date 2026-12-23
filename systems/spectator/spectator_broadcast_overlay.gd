extends VBoxContainer
class_name FellagueSpectatorBroadcastOverlay

## Public delayed esports broadcast overlay. It only consumes the gateway's
## allow-listed commentary/scoreboard feed; it never receives private actor state.
const REQUEST_TIMEOUT := 10.0
const POLL_SECONDS := 4.0
const MAX_VISIBLE_LINES := 8

var _base_url := ""
var _match_id := ""
var _language := "all"
var _after_sequence := -1
var _http: HTTPRequest
var _timer: Timer
var _headline: Label
var _commentary: RichTextLabel
var _scoreboard: RichTextLabel
var _busy := false

func _ready() -> void:
	add_theme_constant_override("separation", 6)
	var title := Label.new()
	title.text = "GLOBAL ESPORTS BROADCAST"
	title.add_theme_font_size_override("font_size", 18)
	add_child(title)
	_headline = Label.new()
	_headline.text = "بانتظار بيانات البث العامة المؤخرة من السيرفر."
	_headline.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	add_child(_headline)
	_commentary = RichTextLabel.new()
	_commentary.custom_minimum_size.y = 72
	_commentary.fit_content = true
	_commentary.bbcode_enabled = false
	_commentary.text = "لا يوجد تعليق مباشر حالياً."
	add_child(_commentary)
	_scoreboard = RichTextLabel.new()
	_scoreboard.custom_minimum_size.y = 90
	_scoreboard.fit_content = true
	_scoreboard.bbcode_enabled = false
	_scoreboard.text = "لوحة النتائج ستظهر عند توفر تحديث عام."
	add_child(_scoreboard)
	_http = HTTPRequest.new()
	_http.timeout = REQUEST_TIMEOUT
	_http.request_completed.connect(_on_request_completed)
	add_child(_http)
	_timer = Timer.new()
	_timer.wait_time = POLL_SECONDS
	_timer.timeout.connect(_request_feed)
	add_child(_timer)

func configure(base_url: String, match_id: String, language: String = "all") -> void:
	_base_url = base_url.strip_edges().trim_suffix("/")
	_match_id = match_id.strip_edges()
	_language = language if language in ["all", "ar", "en", "fr", "es"] else "all"
	_after_sequence = -1
	_commentary.text = "بانتظار التعليق."
	_scoreboard.text = "بانتظار لوحة النتائج."
	if visible:
		_start_polling()

func _notification(what: int) -> void:
	if what == NOTIFICATION_VISIBILITY_CHANGED and is_node_ready():
		if visible:
			_start_polling()
		else:
			_timer.stop()

func _start_polling() -> void:
	if _base_url.is_empty() or _match_id.is_empty():
		_headline.text = "افتح المشاهدة المباشرة أولاً لتحميل بيانات البث."
		return
	if _timer.is_stopped():
		_timer.start()
	_request_feed()

func _request_feed() -> void:
	if _busy or _http.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	_busy = true
	var language_query := "" if _language == "all" else "&language=%s" % _language.uri_encode()
	var url := "%s/v1/broadcast/matches/%s/feed?after_sequence=%d&limit=20%s" % [_base_url, _match_id.uri_encode(), _after_sequence, language_query]
	var error := _http.request(url, PackedStringArray(["Accept: application/json"]), HTTPClient.METHOD_GET)
	if error != OK:
		_busy = false
		_headline.text = "تعذر بدء طلب بيانات البث: %s" % error_string(error)

func _on_request_completed(result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	_busy = false
	if result != HTTPRequest.RESULT_SUCCESS or response_code < 200 or response_code >= 300:
		_headline.text = "بيانات البث غير متاحة حالياً؛ تستمر المشاهدة الأساسية بشكل مستقل."
		return
	var parsed: Variant = JSON.parse_string(body.get_string_from_utf8())
	if not parsed is Dictionary:
		_headline.text = "استجابة البث غير صالحة."
		return
	var response: Dictionary = parsed
	var events: Variant = response.get("events", [])
	if not events is Array:
		_headline.text = "تنسيق أحداث البث غير صالح."
		return
	var added := 0
	for item: Variant in events:
		if not item is Dictionary:
			continue
		var event: Dictionary = item
		var sequence := int(event.get("sequence", -1))
		if sequence <= _after_sequence:
			continue
		_after_sequence = sequence
		_render_broadcast_event(str(event.get("kind", "")), event.get("data", {}))
		added += 1
	_after_sequence = max(_after_sequence, int(response.get("next_sequence", _after_sequence)))
	_headline.text = "بث عالمي | اللغة: %s | تأخير آمن: %d ثانية | أحداث جديدة: %d" % [_language, int(response.get("delay_seconds", 0)), added]

func _render_broadcast_event(kind: String, raw_data: Variant) -> void:
	if not raw_data is Dictionary:
		return
	var data: Dictionary = raw_data
	match kind:
		"commentary":
			var caster := str(data.get("caster", "معلق" )).substr(0, 48)
			var text := str(data.get("text", "")).substr(0, 500)
			_commentary.append_text("\n%s: %s" % [caster, text])
			_trim_rich_text(_commentary, MAX_VISIBLE_LINES)
		"scoreboard":
			var teams: Variant = data.get("teams", [])
			if teams is Array:
				var lines := "النتائج العامة\n"
				for team: Variant in teams:
					if team is Dictionary:
						lines += "%s  |  %d\n" % [str(team.get("team_name", "فريق")).substr(0, 48), int(team.get("score", 0))]
				_scoreboard.text = lines
		"highlight":
			_commentary.append_text("\n★ %s — %s" % [str(data.get("label", "لقطة مميزة")).substr(0, 80), str(data.get("team_name", "")).substr(0, 48)])
			_trim_rich_text(_commentary, MAX_VISIBLE_LINES)
		"status":
			_headline.text = "%s | الجولة %d" % [str(data.get("label", "حالة المباراة")).substr(0, 80), int(data.get("round", 0))]

func _trim_rich_text(label: RichTextLabel, max_lines: int) -> void:
	if label.get_line_count() > max_lines:
		label.clear()
		label.append_text("تم اختصار التعليقات القديمة لتقليل الذاكرة.")
