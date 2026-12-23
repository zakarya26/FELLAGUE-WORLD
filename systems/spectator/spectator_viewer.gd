extends Control
class_name FellagueSpectatorViewer

## Client-side delayed spectator feed and completed-match replay browser.
## The API gateway must expose the routes documented in SPECTATOR_CLIENT_API.md.

const MAX_VISIBLE_EVENTS := 160
const REQUEST_TIMEOUT := 12.0
const POLL_MIN_SECONDS := 1.5
const POLL_MAX_SECONDS := 8.0
const REPLAY_WORLD: PackedScene = preload("res://scenes/spectator/spectator_replay_world.tscn")
const BROADCAST_OVERLAY_SCRIPT = preload("res://systems/spectator/spectator_broadcast_overlay.gd")

var _http: HTTPRequest
var _base_url: LineEdit
var _match_id: LineEdit
var _status: Label
var _events: RichTextLabel
var _world_view: SubViewportContainer
var _replay_world: FellagueSpectatorReplayWorld
var _camera_status: Label
var _sequence_label: Label
var _minimap: FellagueSpectatorMiniMap
var _poll_timer: Timer
var _play_timer: Timer
var _request_kind := ""
var _after_sequence := -1
var _batches: Array[Dictionary] = []
var _replay_index := 0
var _is_replay := false
var _playing := false
var _playback_speed := 1.0
var _poll_idle_seconds := 3.0
var _batch_limit := 30
var _performance_profile := "balanced"
var _network_status: Label
var _broadcast_overlay: FellagueSpectatorBroadcastOverlay
var _broadcast_language := "all"
var _broadcast_language_picker: OptionButton

func _ready() -> void:
	_build_ui()
	_http = HTTPRequest.new()
	_http.timeout = REQUEST_TIMEOUT
	add_child(_http)
	_http.request_completed.connect(_on_request_completed)
	_poll_timer = Timer.new()
	_poll_timer.wait_time = _poll_idle_seconds
	_poll_timer.timeout.connect(_request_feed)
	add_child(_poll_timer)
	_play_timer = Timer.new()
	_play_timer.wait_time = 0.5
	_play_timer.timeout.connect(_play_next_batch)
	add_child(_play_timer)

func _build_ui() -> void:
	var background := ColorRect.new()
	background.color = Color(0.025, 0.055, 0.09, 0.97)
	background.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(background)
	var margin := MarginContainer.new()
	margin.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	margin.add_theme_constant_override("margin_left", 24)
	margin.add_theme_constant_override("margin_right", 24)
	margin.add_theme_constant_override("margin_top", 20)
	margin.add_theme_constant_override("margin_bottom", 20)
	add_child(margin)
	var layout := VBoxContainer.new()
	layout.add_theme_constant_override("separation", 10)
	margin.add_child(layout)
	var title := Label.new()
	title.text = "FELLAGUE WORLD  |  SPECTATOR & REPLAY"
	title.add_theme_font_size_override("font_size", 28)
	layout.add_child(title)
	var inputs := HBoxContainer.new()
	_base_url = LineEdit.new()
	_base_url.placeholder_text = "HTTPS Spectator API URL"
	_base_url.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_match_id = LineEdit.new()
	_match_id.placeholder_text = "Match ID"
	_match_id.custom_minimum_size.x = 220
	inputs.add_child(_base_url)
	inputs.add_child(_match_id)
	layout.add_child(inputs)
	var actions := HBoxContainer.new()
	_add_button(actions, "مشاهدة مباشرة (بتأخير آمن)", _start_live)
	_add_button(actions, "إعادة المباراة", _start_replay)
	_add_button(actions, "إيقاف / متابعة", _toggle_playback)
	_add_button(actions, "عودة", func() -> void: get_tree().change_scene_to_file("res://scenes/main/lobby.tscn"))
	layout.add_child(actions)
	var playback := HBoxContainer.new()
	_add_button(playback, "0.5x", func() -> void: _set_speed(0.5))
	_add_button(playback, "1x", func() -> void: _set_speed(1.0))
	_add_button(playback, "2x", func() -> void: _set_speed(2.0))
	_add_button(playback, "توفير البيانات", _set_data_saver_profile)
	_add_button(playback, "جودة متوازنة", _set_balanced_profile)	
	_sequence_label = Label.new()
	_sequence_label.text = "Sequence: -"
	playback.add_child(_sequence_label)
	_network_status = Label.new()
	_network_status.text = "الشبكة: متوازنة"
	playback.add_child(_network_status)
	layout.add_child(playback)
	_status = Label.new()
	_status.text = "أدخل عنوان خدمة المشاهدة ومعرّف المباراة. المشاهدة الحية تستخدم التأخير الذي يفرضه السيرفر."
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	layout.add_child(_status)
	var broadcast_button := HBoxContainer.new()
	_add_button(broadcast_button, "لوحة البث العالمي", _toggle_broadcast_overlay)
	_broadcast_language_picker = OptionButton.new()
	for language_label in ["كل اللغات", "العربية", "English", "Français", "Español"]:
		_broadcast_language_picker.add_item(language_label)
	_broadcast_language_picker.item_selected.connect(_on_broadcast_language_selected)
	broadcast_button.add_child(_broadcast_language_picker)
	layout.add_child(broadcast_button)
	_broadcast_overlay = BROADCAST_OVERLAY_SCRIPT.new() as FellagueSpectatorBroadcastOverlay
	_broadcast_overlay.visible = false
	layout.add_child(_broadcast_overlay)
	var world_controls := HBoxContainer.new()
	_add_button(world_controls, "الكاميرا التالية", _follow_next_actor)
	_add_button(world_controls, "متابعة / حرة", _toggle_camera_mode)
	_add_button(world_controls, "كاميرا سينمائية", _enable_cinematic_camera)
	_camera_status = Label.new()
	_camera_status.text = "الكاميرا: متابعة اللاعب"
	_camera_status.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	world_controls.add_child(_camera_status)
	layout.add_child(world_controls)
	var advanced_camera_controls := HBoxContainer.new()
	_add_button(advanced_camera_controls, "من الأعلى", _enable_overhead_camera)
	_add_button(advanced_camera_controls, "زاوية البث", _enable_broadcast_camera)
	_add_button(advanced_camera_controls, "تقريب +", func() -> void: _adjust_camera_zoom(-1.0))
	_add_button(advanced_camera_controls, "إبعاد −", func() -> void: _adjust_camera_zoom(1.0))
	layout.add_child(advanced_camera_controls)
	_world_view = SubViewportContainer.new()
	_world_view.custom_minimum_size = Vector2(0, 250)
	_world_view.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_world_view.stretch = true
	_world_view.mouse_filter = Control.MOUSE_FILTER_STOP
	_world_view.gui_input.connect(_on_world_view_input)
	var world_viewport := SubViewport.new()
	world_viewport.size = Vector2i(960, 540)
	world_viewport.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	_world_view.add_child(world_viewport)
	_replay_world = REPLAY_WORLD.instantiate() as FellagueSpectatorReplayWorld
	world_viewport.add_child(_replay_world)
	layout.add_child(_world_view)
	_minimap = FellagueSpectatorMiniMap.new()
	_minimap.custom_minimum_size = Vector2(150, 110)
	_minimap.size_flags_horizontal = Control.SIZE_SHRINK_END
	layout.add_child(_minimap)
	_events = RichTextLabel.new()
	_events.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_events.fit_content = false
	_events.scroll_following = true
	_events.bbcode_enabled = true
	_events.text = "[color=gray]لا توجد أحداث محمّلة.[/color]"
	layout.add_child(_events)

func _add_button(parent: HBoxContainer, caption: String, callback: Callable) -> void:
	var button := Button.new()
	button.text = caption
	button.custom_minimum_size = Vector2(120, 46)
	button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	button.pressed.connect(callback)
	parent.add_child(button)

func _validated_base_url() -> String:
	var value := _base_url.text.strip_edges().trim_suffix("/")
	if not (value.begins_with("https://") or value.begins_with("http://127.0.0.1") or value.begins_with("http://localhost")):
		return ""
	return value

func _validated_match_id() -> String:
	var value := _match_id.text.strip_edges()
	if value.length() < 8 or value.length() > 80:
		return ""
	for character in value:
		if not (character.is_valid_ascii_identifier()):
			if character not in ["-", "_"]:
				return ""
	return value

func _start_live() -> void:
	if not _validate_inputs():
		return
	_is_replay = false
	_batches.clear()
	_after_sequence = -1
	_playing = false
	_play_timer.stop()
	_poll_idle_seconds = 3.0 if _performance_profile == "balanced" else 6.0
	_poll_timer.wait_time = _poll_idle_seconds
	_poll_timer.start()
	_request_feed()
	if is_instance_valid(_broadcast_overlay):
		_broadcast_overlay.configure(_validated_base_url(), _validated_match_id(), _broadcast_language)

func _toggle_broadcast_overlay() -> void:
	if not is_instance_valid(_broadcast_overlay):
		return
	_broadcast_overlay.visible = not _broadcast_overlay.visible
	if _broadcast_overlay.visible:
		_broadcast_overlay.configure(_validated_base_url(), _validated_match_id(), _broadcast_language)


func _on_broadcast_language_selected(index: int) -> void:
	var languages := ["all", "ar", "en", "fr", "es"]
	if index < 0 or index >= languages.size():
		return
	_broadcast_language = languages[index]
	if is_instance_valid(_broadcast_overlay) and _broadcast_overlay.visible:
		_broadcast_overlay.configure(_validated_base_url(), _validated_match_id(), _broadcast_language)

func _start_replay() -> void:
	if not _validate_inputs():
		return
	_poll_timer.stop()
	_play_timer.stop()
	_is_replay = true
	_playing = false
	_after_sequence = -1
	_replay_index = 0
	_batches.clear()
	_request_kind = "replay"
	var url := "%s/v1/spectator/matches/%s/replay?after_sequence=-1&limit=250" % [_validated_base_url(), _validated_match_id().uri_encode()]
	_send_get(url)

func _validate_inputs() -> bool:
	if _validated_base_url().is_empty() or _validated_match_id().is_empty():
		_status.text = "تحقق من عنوان HTTPS ومعرّف المباراة (8 إلى 80 حرفاً)."
		return false
	return true

func _request_feed() -> void:
	if _http == null or _http.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	_request_kind = "feed"
	var url := "%s/v1/spectator/matches/%s/feed?after_sequence=%d&limit=%d" % [_validated_base_url(), _validated_match_id().uri_encode(), _after_sequence, _batch_limit]
	_send_get(url)

func _send_get(url: String) -> void:
	if _http.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	var headers := PackedStringArray(["Accept: application/json"])
	var error := _http.request(url, headers, HTTPClient.METHOD_GET)
	if error != OK:
		_status.text = "تعذر بدء طلب المشاهدة: %s" % error_string(error)

func _on_request_completed(result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	var parsed: Variant = JSON.parse_string(body.get_string_from_utf8())
	if result != HTTPRequest.RESULT_SUCCESS:
		_status.text = "تعذر الاتصال بخدمة المشاهدة. تحقق من الشبكة وعنوان API."
		return
	if response_code < 200 or response_code >= 300 or not parsed is Dictionary:
		var reason := "استجابة خدمة المشاهدة غير صالحة."
		if parsed is Dictionary:
			reason = str(parsed.get("error", reason))
		_status.text = "HTTP %d — %s" % [response_code, reason]
		if _request_kind == "replay":
			_status.text += " | لا تتاح الإعادة إلا بعد إنهاء المباراة واعتمادها من السيرفر."
		return
	var response: Dictionary = parsed
	var received: Variant = response.get("batches", [])
	if not received is Array:
		_status.text = "تنسيق حزم الأحداث غير صالح."
		return
	var added := 0
	var live_batches: Array[Dictionary] = []
	for item: Variant in received:
		if not item is Dictionary:
			continue
		var batch: Dictionary = item
		var sequence := int(batch.get("sequence", -1))
		if sequence <= _after_sequence and not _is_replay:
			continue
		if _is_replay:
			_batches.append(batch.duplicate(true))
		else:
			live_batches.append(batch)
			_after_sequence = maxi(_after_sequence, sequence)
		added += 1
	if _request_kind == "feed":
		var delay := int(response.get("delay_seconds", 0))
		_update_adaptive_polling(added)
		_status.text = "مشاهدة مباشرة آمنة | تأخير السيرفر: %d ثانية | حزم جديدة: %d" % [delay, added]
		_sequence_label.text = "Sequence: %d" % _after_sequence
		for batch: Dictionary in live_batches:
			_render_batch(batch)
	else:
		_status.text = "تم تحميل %d حزمة إعادة. استخدم متابعة لبدء العرض." % _batches.size()
		_sequence_label.text = "Replay: %d batches" % _batches.size()
		_replay_index = 0
		if not _batches.is_empty():
			_render_batch(_batches[0])

func _update_adaptive_polling(added: int) -> void:
	## Back off when the feed is quiet; return to a faster cadence when activity resumes.
	if added > 0:
		_poll_idle_seconds = maxf(POLL_MIN_SECONDS, _poll_idle_seconds * 0.75)
	else:
		_poll_idle_seconds = minf(POLL_MAX_SECONDS, _poll_idle_seconds + 1.0)
	if _performance_profile == "data_saver":
		_poll_idle_seconds = maxf(5.0, _poll_idle_seconds)
	_poll_timer.wait_time = _poll_idle_seconds
	if is_instance_valid(_network_status):
		_network_status.text = "الشبكة: %s | طلب كل %.1f ث" % ["توفير البيانات" if _performance_profile == "data_saver" else "متوازنة", _poll_idle_seconds]

func _set_data_saver_profile() -> void:
	_performance_profile = "data_saver"
	_batch_limit = 10
	_poll_idle_seconds = maxf(5.0, _poll_idle_seconds)
	_poll_timer.wait_time = _poll_idle_seconds
	if is_instance_valid(_network_status):
		_network_status.text = "الشبكة: توفير البيانات"
	if is_instance_valid(_replay_world):
		_replay_world.set_performance_profile(_performance_profile)

func _set_balanced_profile() -> void:
	_performance_profile = "balanced"
	_batch_limit = 30
	_poll_idle_seconds = 3.0
	_poll_timer.wait_time = _poll_idle_seconds
	if is_instance_valid(_network_status):
		_network_status.text = "الشبكة: متوازنة"
	if is_instance_valid(_replay_world):
		_replay_world.set_performance_profile(_performance_profile)

func _render_batch(batch: Dictionary) -> void:
	var seq := int(batch.get("sequence", -1))
	var captured := int(batch.get("captured_at", 0))
	_events.append_text("\n[b]#%d  |  %d[/b]\n" % [seq, captured])
	if batch.has("public_actors"):
		var public_actors: Variant = batch.get("public_actors", [])
		if public_actors is Array and is_instance_valid(_replay_world):
			_replay_world.apply_public_snapshot(public_actors)
			if is_instance_valid(_minimap):
				_minimap.set_public_points(_replay_world.get_public_map_points())
	var events: Variant = batch.get("events", [])
	if not events is Array:
		return
	for event: Variant in events:
		if not event is Dictionary:
			continue
		var safe_text := str(event.get("public_text", event.get("type", "حدث"))).substr(0, 180)
		_events.append_text("• %s\n" % safe_text)
	if _events.get_line_count() > MAX_VISIBLE_EVENTS:
		_events.clear()
		_events.append_text("[color=gray]تم اختصار السجل المرئي لتقليل استهلاك الذاكرة.[/color]\n")

func _toggle_playback() -> void:
	if not _is_replay or _batches.is_empty():
		_status.text = "حمّل إعادة مباراة مكتملة أولاً."
		return
	_playing = not _playing
	if _playing:
		_play_timer.start(0.5 / _playback_speed)
		_status.text = "تشغيل الإعادة بسرعة %.1fx" % _playback_speed
	else:
		_play_timer.stop()
		_status.text = "الإعادة متوقفة مؤقتاً."

func _set_speed(speed: float) -> void:
	_playback_speed = speed
	if _playing:
		_play_timer.start(0.5 / _playback_speed)

func _play_next_batch() -> void:
	if _replay_index >= _batches.size():
		_play_timer.stop()
		_playing = false
		_status.text = "انتهت إعادة المباراة."
		return
	_render_batch(_batches[_replay_index])
	_sequence_label.text = "Replay: %d / %d" % [_replay_index + 1, _batches.size()]
	_replay_index += 1

func _follow_next_actor() -> void:
	if not is_instance_valid(_replay_world):
		return
	var actor_id := _replay_world.follow_next_actor()
	_camera_status.text = "الكاميرا: متابعة %s" % (actor_id if not actor_id.is_empty() else "لا يوجد لاعب ظاهر")

func _enable_cinematic_camera() -> void:
	if not is_instance_valid(_replay_world):
		return
	_replay_world.set_camera_mode("cinematic")
	_camera_status.text = "الكاميرا: إخراج سينمائي تلقائي للمشاهد العامة"

func _toggle_camera_mode() -> void:
	if not is_instance_valid(_replay_world):
		return
	var next_mode := "free" if _replay_world.get_camera_mode() != "free" else "follow"
	_replay_world.set_camera_preset(next_mode)
	_camera_status.text = "الكاميرا: %s" % ("حرة — اسحب لتدوير المشهد" if next_mode == "free" else "متابعة اللاعب")

func _enable_overhead_camera() -> void:
	if is_instance_valid(_replay_world) and _replay_world.set_camera_preset("overhead"):
		_camera_status.text = "الكاميرا: جوية تكتيكية — اللاعبون الظاهرون فقط"

func _enable_broadcast_camera() -> void:
	if is_instance_valid(_replay_world) and _replay_world.set_camera_preset("broadcast"):
		_camera_status.text = "الكاميرا: زاوية بث واسعة"

func _adjust_camera_zoom(direction: float) -> void:
	if is_instance_valid(_replay_world):
		_replay_world.adjust_camera_zoom(direction)

func _on_world_view_input(event: InputEvent) -> void:
	if is_instance_valid(_replay_world):
		_replay_world.handle_viewport_input(event)
