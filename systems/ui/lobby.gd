extends Node3D

## Lobby: the fighter on the ice platform, play button and options.

const Settings = preload("res://systems/optimization/settings.gd")
const CHARACTER: PackedScene = preload("res://scenes/characters/player/fellague_character.tscn")
const CORE: PackedScene = preload("res://assets/environment/shelters/core.glb")
const HUT: PackedScene = preload("res://assets/environment/shelters/hut.glb")
const PEAKS: PackedScene = preload("res://assets/environment/terrain/polar_terrain.glb")
const GARAGE_PANEL: PackedScene = preload("res://scenes/main/vehicle_garage_panel.tscn")
const ART: Script = preload("res://systems/ui/art_direction.gd")

var _hero: Node3D
var _network_status: Label
var _play_button: Button
var _region_option: OptionButton
var _auth_api_address: LineEdit
var _username_input: LineEdit
var _password_input: LineEdit
var _connect_button: Button
var _selected_region_id: String = ""
var _garage_panel: Control

func _ready() -> void:
	get_tree().quit_on_go_back = false
	var quality := Settings.read("quality", 0)
	Settings.apply_performance(get_viewport(), quality)
	var holder := WorldEnvironment.new()
	holder.environment = Settings.environment(quality)
	add_child(holder)
	add_child(Settings.sun(quality))
	add_child(PEAKS.instantiate())
	_place(CORE, Vector3(7, 0, -12))
	_place(HUT, Vector3(-9, 0, -10))
	_hero = CHARACTER.instantiate() as Node3D
	_hero.position = Vector3(0.0, 0.0, 0.0)
	add_child(_hero)
	_hero.add_child(Settings.blob_shadow())
	var camera := Camera3D.new()
	camera.position = Vector3(0.55, 1.25, 3.1)
	camera.rotation = Vector3(-0.08, 0.0, 0.0)
	camera.fov = 45.0
	camera.current = true
	add_child(camera)
	_menu()

func _place(scene: PackedScene, at: Vector3) -> void:
	var node := scene.instantiate() as Node3D
	node.position = at
	add_child(node)

func _button(text: String, color: Color, height: float, font: int) -> Button:
	var button := Button.new()
	button.text = text
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(func() -> void: GameAudio.play_ui(hash(text)))
	button.custom_minimum_size = Vector2(340, height)
	button.add_theme_font_size_override("font_size", font)
	button.add_theme_color_override("font_color", Color.WHITE)
	var edge := color.darkened(0.38)
	var normal := ART.action_style(color, edge)
	var hover := ART.action_style(color.lightened(0.12), edge.lightened(0.08))
	var pressed := ART.action_style(color.darkened(0.10), edge)
	pressed.content_margin_top = 2
	button.add_theme_stylebox_override("normal", normal)
	button.add_theme_stylebox_override("hover", hover)
	button.add_theme_stylebox_override("pressed", pressed)
	return button

func _menu() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	_garage_panel = GARAGE_PANEL.instantiate() as Control
	layer.add_child(_garage_panel)
	_garage_panel.inventory_requested.connect(_on_garage_inventory_requested)
	_garage_panel.customization_submitted.connect(_on_garage_customization_submitted)
	VehicleGarageAPI.inventory_loaded.connect(_on_garage_inventory_loaded)
	VehicleGarageAPI.cosmetics_saved.connect(_on_garage_cosmetics_saved)
	var backdrop := TextureRect.new()
	var gradient := Gradient.new()
	gradient.set_color(0, Color(0.025, 0.055, 0.085, 0.14))
	gradient.set_color(1, Color(0.025, 0.055, 0.085, 0.72))
	gradient.add_point(0.62, Color(0.035, 0.105, 0.14, 0.32))
	var backdrop_texture := GradientTexture2D.new()
	backdrop_texture.gradient = gradient
	backdrop_texture.fill = GradientTexture2D.FILL_RADIAL
	backdrop_texture.fill_from = Vector2(0.62, 0.5)
	backdrop_texture.fill_to = Vector2(1.0, 0.5)
	backdrop_texture.width = 64
	backdrop_texture.height = 64
	backdrop.texture = backdrop_texture
	backdrop.stretch_mode = TextureRect.STRETCH_SCALE
	backdrop.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	backdrop.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(backdrop)
	var title := Label.new()
	title.text = "FELLAGUE WORLD"
	title.layout_direction = Control.LAYOUT_DIRECTION_LTR
	title.add_theme_font_size_override("font_size", 68)
	title.add_theme_color_override("font_color", ART.GOLD_BRIGHT)
	title.add_theme_constant_override("outline_size", 10)
	title.add_theme_color_override("font_outline_color", ART.INK)
	title.position = Vector2(38, 20)
	layer.add_child(title)
	var subtitle := Label.new()
	subtitle.text = "ARCTIC TACTICAL • GLOBAL BATTLE ROYALE"
	subtitle.layout_direction = Control.LAYOUT_DIRECTION_LTR
	subtitle.position = Vector2(42, 96)
	subtitle.add_theme_font_size_override("font_size", 16)
	subtitle.add_theme_constant_override("character_spacing", 3)
	subtitle.add_theme_color_override("font_color", ART.GLACIER_CYAN)
	layer.add_child(subtitle)
	var brand_bar := ColorRect.new()
	brand_bar.color = ART.GOLD
	brand_bar.position = Vector2(42, 122)
	brand_bar.size = Vector2(270, 3)
	brand_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(brand_bar)

	var screen := get_viewport().get_visible_rect().size
	var panel_width := clampf(screen.x * 0.34, 340.0, 430.0)
	var panel_height := clampf(screen.y - 40.0, 520.0, 680.0)
	if screen.x < 800.0:
		panel_width = clampf(screen.x - 24.0, 300.0, 430.0)
		panel_height = clampf(screen.y - 150.0, 420.0, 650.0)
	var panel := PanelContainer.new()
	panel.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	panel.offset_left = -panel_width - 24.0
	panel.offset_right = -24.0
	panel.offset_top = -panel_height - 24.0
	panel.offset_bottom = -24.0
	panel.add_theme_stylebox_override("panel", ART.panel_style())
	layer.add_child(panel)
	var scroll := ScrollContainer.new()
	scroll.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	panel.add_child(scroll)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 10)
	column.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(column)

	var quality := _button("", Color(0.08, 0.2, 0.4, 0.85), 60, 26)
	var sense := _button("", Color(0.08, 0.2, 0.4, 0.85), 60, 26)
	_region_option = OptionButton.new()
	_region_option.custom_minimum_size = Vector2(340, 54)
	_region_option.add_theme_font_size_override("font_size", 22)
	_region_option.add_theme_stylebox_override("normal", ART.field_style())
	_region_option.add_theme_stylebox_override("hover", ART.field_style(Color(0.035, 0.10, 0.14, 0.96)))
	_region_option.add_theme_stylebox_override("pressed", ART.field_style(Color(0.025, 0.07, 0.11, 0.96)))
	var default_region_index := -1
	var preferred_region_id := RegionDirectory.default_region_id()
	for region: Variant in RegionDirectory.all_regions():
		if not bool(region.get("enabled", true)):
			continue
		var region_index := _region_option.item_count
		_region_option.add_item(str(region.get("name", region.get("id", "Region"))))
		_region_option.set_item_metadata(region_index, str(region.get("id", "mena")))
		if str(region.get("id", "")) == preferred_region_id:
			default_region_index = region_index
	if _region_option.item_count > 0:
		if default_region_index < 0:
			default_region_index = 0
		_region_option.select(default_region_index)
		_selected_region_id = str(_region_option.get_item_metadata(default_region_index))
	else:
		_region_option.disabled = true
		_region_option.add_item("لا توجد مناطق منشورة حالياً")
	_auth_api_address = LineEdit.new()
	_auth_api_address.placeholder_text = "عنوان خدمة الحسابات HTTPS (API)"
	_auth_api_address.custom_minimum_size = Vector2(340, 48)
	_auth_api_address.add_theme_font_size_override("font_size", 18)
	_auth_api_address.alignment = HORIZONTAL_ALIGNMENT_CENTER
	_auth_api_address.add_theme_stylebox_override("normal", ART.field_style())
	_auth_api_address.add_theme_stylebox_override("focus", ART.field_style(Color(0.035, 0.10, 0.14, 0.96)))
	_username_input = LineEdit.new()
	_username_input.placeholder_text = "اسم المستخدم (3-24 حرفاً/رقماً)"
	_username_input.custom_minimum_size = Vector2(340, 48)
	_username_input.add_theme_font_size_override("font_size", 18)
	_username_input.alignment = HORIZONTAL_ALIGNMENT_CENTER
	_username_input.add_theme_stylebox_override("normal", ART.field_style())
	_username_input.add_theme_stylebox_override("focus", ART.field_style(Color(0.035, 0.10, 0.14, 0.96)))
	_password_input = LineEdit.new()
	_password_input.placeholder_text = "كلمة المرور (10 أحرف على الأقل)"
	_password_input.secret = true
	_password_input.custom_minimum_size = Vector2(340, 48)
	_password_input.add_theme_font_size_override("font_size", 18)
	_password_input.alignment = HORIZONTAL_ALIGNMENT_CENTER
	_password_input.add_theme_stylebox_override("normal", ART.field_style())
	_password_input.add_theme_stylebox_override("focus", ART.field_style(Color(0.035, 0.10, 0.14, 0.96)))
	var auth_buttons := HBoxContainer.new()
	var login_button := _button("تسجيل الدخول", Color(0.08, 0.35, 0.55), 54, 21)
	var register_button := _button("إنشاء حساب", Color(0.12, 0.42, 0.28), 54, 21)
	login_button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	register_button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	auth_buttons.add_child(login_button)
	auth_buttons.add_child(register_button)
	login_button.pressed.connect(func() -> void:
		var err := AuthClient.login_account(_auth_api_address.text, _selected_region_id, _username_input.text, _password_input.text)
		if err != OK:
			_network_status.text = "تعذر بدء تسجيل الدخول: %s" % error_string(err)
	)
	register_button.pressed.connect(func() -> void:
		var err := AuthClient.register_account(_auth_api_address.text, _selected_region_id, _username_input.text, _password_input.text)
		if err != OK:
			_network_status.text = "تعذر بدء إنشاء الحساب: %s" % error_string(err)
	)
	var connect_button := _button("ابدأ اللعب أونلاين", ART.SIGNAL_GREEN.darkened(0.28), 68, 28)
	_connect_button = connect_button
	_connect_button.disabled = _selected_region_id.is_empty()
	var garage := _button("مرآب المركبات والتخصيص", ART.INK_BLUE.lightened(0.12), 58, 23)
	garage.pressed.connect(func() -> void:
		_garage_panel.open_garage())
	var spectator := _button("مشاهدة المباريات والإعادات", Color("#263A55"), 58, 23)
	spectator.pressed.connect(func() -> void:
		get_tree().change_scene_to_file("res://scenes/spectator/spectator_viewer.tscn"))
	var play := _button("ابدأ تدريباً محلياً", ART.GOLD.darkened(0.12), 88, 42)
	_play_button = play
	_network_status = Label.new()
	_network_status.text = "سجّل الدخول ثم اضغط ابدأ اللعب أونلاين؛ سنختار المباراة والسيرفر تلقائياً."
	_network_status.custom_minimum_size = Vector2(340, 54)
	_network_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_network_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_network_status.add_theme_color_override("font_color", Color.WHITE)
	_network_status.add_theme_font_size_override("font_size", 18)
	_update_region_endpoint()
	quality.text = "الجودة: " + Settings.QUALITY_NAMES[Settings.read("quality", 0)]
	sense.text = "الحساسية: " + Settings.SENSITIVITY_NAMES[Settings.read("sensitivity", 1)]
	quality.pressed.connect(func() -> void:
		Settings.write("quality", (Settings.read("quality", 0) + 1) % 3)
		get_tree().reload_current_scene())
	sense.pressed.connect(func() -> void:
		var next := (Settings.read("sensitivity", 1) + 1) % 3
		Settings.write("sensitivity", next)
		sense.text = "الحساسية: " + Settings.SENSITIVITY_NAMES[next])
	connect_button.pressed.connect(func() -> void:
		if not AuthClient.is_authenticated_for(_selected_region_id):
			_network_status.text = "أنشئ حساباً أو سجّل الدخول إلى منطقة %s أولاً." % _selected_region_id.to_upper()
			return
		var region: Dictionary = RegionDirectory.get_region(_selected_region_id)
		var gateway := str(region.get("matchmaking_endpoint", "")).strip_edges()
		if gateway.is_empty():
			_network_status.text = "خدمة اللعب التلقائي غير منشورة لهذه المنطقة بعد. لا تحتاج إلى إدخال عنوان سيرفر؛ يرجى المحاولة لاحقاً."
			return
		var play_error := MatchmakingClient.play_now(gateway, _selected_region_id, AuthClient.access_token)
		if play_error != OK:
			_network_status.text = "تعذر بدء اللعب: %s" % error_string(play_error)
		else:
			_connect_button.disabled = true
			_connect_button.text = "جارٍ اختيار أفضل مباراة تلقائياً..."
	)
	play.pressed.connect(func() -> void:
		play.text = "جار التحميل..."
		await get_tree().process_frame
		await get_tree().process_frame
		get_tree().change_scene_to_file("res://scenes/world/arantika.tscn"))
	NetSession.status_changed.connect(_on_network_status)
	NetSession.match_allocated.connect(_on_match_allocated)
	NetSession.network_quality_changed.connect(_on_network_quality_changed)
	var control_width := clampf(panel_width - 36.0, 260.0, 394.0)
	for control: Control in [quality, sense, _region_option, _auth_api_address, _username_input, _password_input, auth_buttons, connect_button, garage, spectator, _network_status, play]:
		control.custom_minimum_size.x = control_width
		column.add_child(control)
	_region_option.item_selected.connect(_on_region_selected)
	AuthClient.authentication_finished.connect(_on_authentication_finished)
	MatchmakingClient.matchmaking_finished.connect(_on_matchmaking_finished)


func _on_region_selected(index: int) -> void:
	if index < 0 or index >= _region_option.item_count:
		return
	var previous_region := _selected_region_id
	_selected_region_id = str(_region_option.get_item_metadata(index))
	if previous_region != _selected_region_id and not AuthClient.access_token.is_empty():
		AuthClient.clear_session()
		if is_instance_valid(_connect_button):
			_connect_button.disabled = true
	_update_region_endpoint()

func _update_region_endpoint() -> void:
	var region := RegionDirectory.get_region(_selected_region_id)
	if region.is_empty():
		if is_instance_valid(_network_status):
			_network_status.text = "لا توجد منطقة لعب منشورة ومفعّلة حالياً."
		if is_instance_valid(_connect_button):
			_connect_button.disabled = true
		return
	var auth_endpoint := str(region.get("auth_endpoint", "")).strip_edges()
	if is_instance_valid(_auth_api_address):
		if not auth_endpoint.is_empty():
			_auth_api_address.text = auth_endpoint
		else:
			_auth_api_address.clear()
	if is_instance_valid(_network_status):
		_network_status.text = "حسابك مرتبط بالمنطقة %s؛ اختيار المباراة والسيرفر يتم تلقائياً." % str(region.get("name", _selected_region_id))

func _process(_delta: float) -> void:
	_hero.rotation.y = sin(Time.get_ticks_msec() * 0.0004) * 0.35

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST:
		get_tree().quit()

func _on_network_status(message: String) -> void:
	if is_instance_valid(_network_status):
		_network_status.text = message

func _on_network_quality_changed(rtt_ms: float, jitter_ms: float, packet_loss_percent: float) -> void:
	if not is_instance_valid(_network_status) or not NetSession.region_verified:
		return
	_network_status.text = "اتصال %s | Ping %.0f ms | تذبذب %.0f ms | فقدان %.1f%%" % [NetSession.connected_region_id.to_upper(), rtt_ms, jitter_ms, packet_loss_percent]

func _on_authentication_finished(success: bool, message: String, account_profile: Dictionary) -> void:
	if is_instance_valid(_network_status):
		if success:
			_network_status.text = "%s — ID: %s — المنطقة: %s" % [message, str(account_profile.get("account_id", "")), _selected_region_id.to_upper()]
		else:
			_network_status.text = message
	if is_instance_valid(_connect_button):
		_connect_button.disabled = not AuthClient.is_authenticated_for(_selected_region_id)


func _on_matchmaking_finished(success: bool, message: String, allocation: Dictionary) -> void:
	if is_instance_valid(_network_status):
		_network_status.text = message
	if not success:
		if is_instance_valid(_connect_button):
			_connect_button.disabled = false
			_connect_button.text = "ابدأ اللعب أونلاين"
		return
	var host := str(allocation.get("host", ""))
	var port := int(allocation.get("port", NetSession.DEFAULT_PORT))
	var region := str(allocation.get("region", ""))
	var err := NetSession.connect_to_matchmaking(host, port, region)
	if err != OK:
		if is_instance_valid(_network_status):
			_network_status.text = "تم تخصيص السيرفر لكن تعذر بدء الاتصال: %s" % error_string(err)
		if is_instance_valid(_connect_button):
			_connect_button.disabled = false
			_connect_button.text = "إعادة المحاولة"
		return
	if is_instance_valid(_connect_button):
		_connect_button.text = "جارٍ الاتصال بالمباراة..."
		_connect_button.disabled = true
	if is_instance_valid(_play_button):
		_play_button.disabled = true
		_play_button.text = "بانتظار دخول المباراة..."

func _on_match_allocated(humans: int, bots: int, _peer_ids: Array) -> void:
	if is_instance_valid(_network_status):
		_network_status.text = "المباراة جاهزة: %d لاعباً حقيقياً + %d بوت. جارٍ تحميل العالم..." % [humans, bots]
	if is_instance_valid(_play_button):
		_play_button.text = "جارٍ دخول المباراة..."
		_play_button.disabled = true
	get_tree().call_deferred("change_scene_to_file", "res://scenes/world/arantika.tscn")


func _on_garage_inventory_requested() -> void:
	if not AuthClient.is_authenticated_for(_selected_region_id):
		_garage_panel.set_status("سجّل الدخول أولاً لعرض المركبات المرتبطة بحسابك.")
		return
	var err := VehicleGarageAPI.request_inventory()
	if err != OK:
		_garage_panel.set_status("تعذر طلب المخزون: %s" % error_string(err))

func _on_garage_customization_submitted(vehicle_id: String, paint_id: String, rim_id: String, decal_id: String, sequence: int) -> void:
	var accepted_for_transport := VehicleGarageRuntime.request_customization(vehicle_id, paint_id, rim_id, decal_id, sequence)
	if not accepted_for_transport:
		_garage_panel.set_status("تعذر إرسال تحديث المظهر إلى جلسة اللعب؛ سنحاول حفظه في الحساب أيضاً.")
	var api_error := VehicleGarageAPI.save_cosmetics(vehicle_id, paint_id, rim_id, decal_id)
	if api_error != OK:
		_garage_panel.set_status("تعذر بدء الحفظ في الحساب: %s" % error_string(api_error))

func _on_garage_inventory_loaded(success: bool, vehicles: Array, message: String) -> void:
	if not is_instance_valid(_garage_panel):
		return
	if success:
		_garage_panel.set_owned_vehicles(vehicles)
	else:
		_garage_panel.set_status(message)

func _on_garage_cosmetics_saved(success: bool, _vehicle_id: String, message: String) -> void:
	if is_instance_valid(_garage_panel):
		_garage_panel.set_status(message if success else "فشل الحفظ: %s" % message)
