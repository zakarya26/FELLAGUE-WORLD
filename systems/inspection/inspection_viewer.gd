class_name InspectionViewer
extends Control

## Lightweight viewer shell. It is intentionally independent of the main HUD.
signal closed

var _title: Label
var _body: RichTextLabel
var _preview_root: SubViewportContainer
var _audio_player: AudioStreamPlayer
var _current_preview: Node
var _preview_pivot: Node3D
var _preview_camera: Camera3D
var _preview_distance: float = 3.2
var _dragging_preview: bool = false
var _last_pointer: Vector2 = Vector2.ZERO

func _ready() -> void:
	visible = false
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_build_ui()

func _build_ui() -> void:
	var panel := PanelContainer.new()
	panel.name = "InspectionPanel"
	panel.set_anchors_preset(Control.PRESET_CENTER)
	panel.position = Vector2(-360, -250)
	panel.size = Vector2(720, 500)
	add_child(panel)
	var layout := VBoxContainer.new()
	panel.add_child(layout)
	var header := HBoxContainer.new()
	layout.add_child(header)
	_title = Label.new()
	_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(_title)
	var close_button := Button.new()
	close_button.text = "Close"
	close_button.pressed.connect(close_viewer)
	header.add_child(close_button)
	_body = RichTextLabel.new()
	_body.bbcode_enabled = true
	_body.fit_content = true
	_body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	layout.add_child(_body)
	_preview_root = SubViewportContainer.new()
	_preview_root.custom_minimum_size = Vector2(0, 220)
	_preview_root.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_preview_root.stretch = true
	_preview_root.mouse_filter = Control.MOUSE_FILTER_STOP
	_preview_root.gui_input.connect(_on_preview_gui_input)
	layout.add_child(_preview_root)
	var preview_controls := HBoxContainer.new()
	preview_controls.alignment = BoxContainer.ALIGNMENT_END
	layout.add_child(preview_controls)
	var zoom_out := Button.new()
	zoom_out.text = "−"
	zoom_out.tooltip_text = "Zoom out"
	zoom_out.pressed.connect(func() -> void: _set_preview_distance(_preview_distance + 0.4))
	preview_controls.add_child(zoom_out)
	var zoom_in := Button.new()
	zoom_in.text = "+"
	zoom_in.tooltip_text = "Zoom in"
	zoom_in.pressed.connect(func() -> void: _set_preview_distance(_preview_distance - 0.4))
	preview_controls.add_child(zoom_in)
	var reset_view := Button.new()
	reset_view.text = "Reset view"
	reset_view.pressed.connect(_reset_preview_view)
	preview_controls.add_child(reset_view)
	_audio_player = AudioStreamPlayer.new()
	add_child(_audio_player)

func present_entry(entry: InspectionEntry) -> void:
	if entry == null or not entry.is_valid_entry():
		return
	_title.text = entry.title
	_body.clear()
	_clear_preview()
	_audio_player.stop()
	match entry.entry_type:
		InspectionEntry.EntryType.DOCUMENT:
			_body.text = entry.description + "\n\n" + entry.document_text
		InspectionEntry.EntryType.MODEL_3D:
			_body.text = entry.description
			_show_model(entry.preview_scene)
		InspectionEntry.EntryType.AUDIO:
			_body.text = entry.description + "\n\nAudio recording available."
			if entry.audio_stream != null:
				_audio_player.stream = entry.audio_stream
				_audio_player.play()
		InspectionEntry.EntryType.CINEMATIC:
			_body.text = entry.description + "\n\nCinematic playback adapter is not connected yet."
	visible = true

func _show_model(scene: PackedScene) -> void:
	if scene == null:
		_body.text += "\n\nNo preview scene assigned."
		return
	var viewport := SubViewport.new()
	viewport.size = Vector2i(640, 360)
	viewport.transparent_bg = false
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_preview_root.add_child(viewport)
	var stage := Node3D.new()
	viewport.add_child(stage)
	_preview_pivot = Node3D.new()
	_preview_pivot.name = "OrbitPivot"
	stage.add_child(_preview_pivot)
	var instance := scene.instantiate()
	_preview_pivot.add_child(instance)
	_current_preview = instance
	_preview_camera = Camera3D.new()
	_preview_camera.position = Vector3(0, 1.2, _preview_distance)
	_preview_camera.look_at(Vector3.ZERO)
	_preview_pivot.add_child(_preview_camera)
	_preview_camera.current = true
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-35, -25, 0)
	stage.add_child(light)

func _clear_preview() -> void:
	for child in _preview_root.get_children():
		child.queue_free()
	_current_preview = null
	_preview_pivot = null
	_preview_camera = null
	_preview_distance = 3.2

func _set_preview_distance(value: float) -> void:
	_preview_distance = clampf(value, 1.0, 8.0)
	if is_instance_valid(_preview_camera):
		_preview_camera.position = Vector3(0, 1.2, _preview_distance)
		_preview_camera.look_at(Vector3.ZERO)

func _reset_preview_view() -> void:
	_preview_distance = 3.2
	if is_instance_valid(_preview_pivot):
		_preview_pivot.rotation = Vector3.ZERO
	_set_preview_distance(_preview_distance)

func _on_preview_gui_input(event: InputEvent) -> void:
	if not is_instance_valid(_preview_pivot):
		return
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			_dragging_preview = event.pressed
			_last_pointer = event.position
		elif event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_UP:
			_set_preview_distance(_preview_distance - 0.3)
		elif event.pressed and event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_set_preview_distance(_preview_distance + 0.3)
	elif event is InputEventMouseMotion and _dragging_preview:
		_orbit_preview(event.position - _last_pointer)
		_last_pointer = event.position
	elif event is InputEventScreenTouch:
		_dragging_preview = event.pressed
		_last_pointer = event.position
	elif event is InputEventScreenDrag and _dragging_preview:
		_orbit_preview(event.position - _last_pointer)
		_last_pointer = event.position

func _orbit_preview(delta: Vector2) -> void:
	if not is_instance_valid(_preview_pivot):
		return
	_preview_pivot.rotation.y -= delta.x * 0.008
	_preview_pivot.rotation.x = clampf(_preview_pivot.rotation.x - delta.y * 0.008, -1.35, 1.35)

func close_viewer() -> void:
	_audio_player.stop()
	visible = false
	closed.emit()
