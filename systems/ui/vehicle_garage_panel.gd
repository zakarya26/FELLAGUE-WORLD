extends Control

## Touch-friendly garage front end. Inventory is supplied by the authenticated
## account/garage service; this panel never invents ownership locally.

signal inventory_requested
signal customization_submitted(vehicle_id: String, paint_id: String, rim_id: String, decal_id: String, sequence: int)

const ART: Script = preload("res://systems/ui/art_direction.gd")

const PAINT_IDS := ["factory_white", "arctic_blue", "forest_green", "desert_tan", "signal_red", "graphite", "matte_black"]
const RIM_IDS := ["factory", "black", "bronze", "white"]
const DECAL_IDS := ["none", "unit_stripe", "arctic_rescue", "field_ops"]

var _vehicle_option: OptionButton
var _paint_option: OptionButton
var _rim_option: OptionButton
var _decal_option: OptionButton
var _status: Label
var _preview: FellagueVehicleGaragePreview3D
var _apply_button: Button
var _owned_vehicle_ids: Array[String] = []
var _vehicle_profiles: Dictionary = {}
var _request_sequence := 0

func _ready() -> void:
	_build_ui()
	visible = false

func open_garage() -> void:
	visible = true
	inventory_requested.emit()
	_status.text = "جارٍ تحميل مركبات الحساب من خدمة المرآب..."

func close_garage() -> void:
	visible = false

## Called only with vehicle IDs returned by the authenticated inventory service.
func set_owned_vehicles(vehicle_ids: Array) -> void:
	_owned_vehicle_ids.clear()
	_vehicle_option.clear()
	_vehicle_profiles.clear()
	for value: Variant in vehicle_ids:
		var vehicle_id := str(value.get("vehicle_id", "")) if value is Dictionary else str(value)
		vehicle_id = vehicle_id.strip_edges()
		if vehicle_id.is_empty() or vehicle_id.length() > 96 or _owned_vehicle_ids.has(vehicle_id):
			continue
		_owned_vehicle_ids.append(vehicle_id)
		var profile: Dictionary = value.duplicate(true) if value is Dictionary else {}
		_vehicle_profiles[vehicle_id] = profile
		_vehicle_option.add_item(vehicle_id)
		_vehicle_option.set_item_metadata(_vehicle_option.item_count - 1, profile)
	_apply_button.disabled = _owned_vehicle_ids.is_empty()
	if _owned_vehicle_ids.is_empty():
		_status.text = "لا توجد مركبات مرتبطة بهذا الحساب حالياً."
	else:
		_status.text = "تم تحميل %d مركبة من المخزون الموثّق." % _owned_vehicle_ids.size()
		_vehicle_option.select(0)
		_on_vehicle_selected(0)

func set_status(message: String) -> void:
	_status.text = message

func _build_ui() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var shade := ColorRect.new()
	shade.color = Color(0.015, 0.025, 0.045, 0.92)
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(shade)
	var panel := PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_CENTER)
	panel.position = Vector2(-330, -330)
	panel.size = Vector2(660, 660)
	panel.custom_minimum_size = Vector2(560, 620)
	add_child(panel)
	panel.add_theme_stylebox_override("panel", ART.panel_style(Color(0.055, 0.09, 0.14, 0.98), ART.POLAR_BLUE))
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 14)
	panel.add_child(column)
	var header := HBoxContainer.new()
	var title := Label.new()
	title.text = "مرآب FELLAGUE WORLD"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.add_theme_font_size_override("font_size", 28)
	title.add_theme_color_override("font_color", Color(1.0, 0.82, 0.28))
	header.add_child(title)
	var close := Button.new()
	close.text = "إغلاق"
	close.custom_minimum_size = Vector2(100, 48)
	close.add_theme_stylebox_override("normal", ART.action_style(Color("#263A55"), Color("#172638")))
	close.add_theme_stylebox_override("hover", ART.action_style(Color("#36516A"), Color("#263A55")))
	close.add_theme_stylebox_override("pressed", ART.action_style(Color("#1E3448"), Color("#152736")))
	close.pressed.connect(close_garage)
	header.add_child(close)
	column.add_child(header)
	_preview = FellagueVehicleGaragePreview3D.new()
	_preview.custom_minimum_size = Vector2(0, 210)
	column.add_child(_preview)
	var preview_note := Label.new()
	preview_note.text = "معاينة ثلاثية الأبعاد مفاهيمية قابلة للتدوير؛ ستُستبدل بالمجسمات الرسمية عند اعتماد أصول المركبات."
	preview_note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	preview_note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	preview_note.add_theme_color_override("font_color", Color(0.72, 0.82, 0.9))
	column.add_child(preview_note)
	_vehicle_option = _add_option(column, "المركبة", [])
	_vehicle_option.item_selected.connect(_on_vehicle_selected)
	_paint_option = _add_option(column, "لون الهيكل", PAINT_IDS)
	_rim_option = _add_option(column, "تشطيب الجنوط", RIM_IDS)
	_decal_option = _add_option(column, "الملصق", DECAL_IDS)
	_paint_option.item_selected.connect(_on_appearance_changed)
	_rim_option.item_selected.connect(_on_appearance_changed)
	_decal_option.item_selected.connect(_on_appearance_changed)
	_status = Label.new()
	_status.text = "لم يتم تحميل المركبات بعد."
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_status.custom_minimum_size = Vector2(0, 48)
	_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(_status)
	_apply_button = Button.new()
	_apply_button.text = "حفظ التخصيص"
	_apply_button.custom_minimum_size = Vector2(0, 58)
	_apply_button.disabled = true
	_apply_button.add_theme_stylebox_override("normal", ART.action_style(ART.GOLD.darkened(0.12), ART.GOLD.darkened(0.38)))
	_apply_button.add_theme_stylebox_override("hover", ART.action_style(ART.GOLD_BRIGHT, ART.GOLD.darkened(0.32)))
	_apply_button.add_theme_stylebox_override("pressed", ART.action_style(ART.GOLD.darkened(0.20), ART.GOLD.darkened(0.42)))
	_apply_button.pressed.connect(_submit_customization)
	column.add_child(_apply_button)

func _add_option(parent: VBoxContainer, caption: String, ids: Array) -> OptionButton:
	var row := HBoxContainer.new()
	var label := Label.new()
	label.text = caption
	label.custom_minimum_size = Vector2(150, 48)
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	row.add_child(label)
	var option := OptionButton.new()
	option.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	option.custom_minimum_size = Vector2(0, 48)
	option.add_theme_stylebox_override("normal", ART.field_style())
	option.add_theme_stylebox_override("hover", ART.field_style(Color(0.035, 0.10, 0.14, 0.96)))
	for item: Variant in ids:
		option.add_item(str(item))
	row.add_child(option)
	parent.add_child(row)
	return option

func _on_vehicle_selected(index: int) -> void:
	if index < 0 or index >= _owned_vehicle_ids.size():
		return
	var vehicle_id := _owned_vehicle_ids[index]
	var profile: Dictionary = _vehicle_profiles.get(vehicle_id, {})
	_select_option_id(_paint_option, PAINT_IDS, str(profile.get("paint_id", "factory_white")))
	_select_option_id(_rim_option, RIM_IDS, str(profile.get("rim_finish_id", "factory")))
	_select_option_id(_decal_option, DECAL_IDS, str(profile.get("decal_id", "none")))
	_update_preview()

func _on_appearance_changed(_index: int) -> void:
	_update_preview()

func _update_preview() -> void:
	if not is_instance_valid(_preview) or _owned_vehicle_ids.is_empty() or _vehicle_option.selected < 0:
		return
	var vehicle_id := _owned_vehicle_ids[_vehicle_option.selected]
	_preview.set_vehicle_appearance(vehicle_id, PAINT_IDS[_paint_option.selected], RIM_IDS[_rim_option.selected], DECAL_IDS[_decal_option.selected])

func _select_option_id(option: OptionButton, ids: Array, selected_id: String) -> void:
	var index := ids.find(selected_id)
	option.select(index if index >= 0 else 0)

func _submit_customization() -> void:
	if _owned_vehicle_ids.is_empty() or _vehicle_option.selected < 0:
		_status.text = "اختر مركبة مملوكة للحساب أولاً."
		return
	_request_sequence += 1
	var vehicle_id := _owned_vehicle_ids[_vehicle_option.selected]
	customization_submitted.emit(vehicle_id, PAINT_IDS[_paint_option.selected], RIM_IDS[_rim_option.selected], DECAL_IDS[_decal_option.selected], _request_sequence)
	_status.text = "تم إرسال الطلب؛ اعتماد التغيير والحفظ النهائي من السيرفر."
