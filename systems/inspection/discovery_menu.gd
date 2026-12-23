class_name DiscoveryMenu
extends Control

## Read-only journal view over an InspectionRegistry.
var registry: InspectionRegistry
var _list: VBoxContainer
var _scroll: ScrollContainer

func _ready() -> void:
	_build_ui()
	visible = false

func _build_ui() -> void:
	var panel := PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_CENTER)
	panel.position = Vector2(-260, -220)
	panel.size = Vector2(520, 440)
	add_child(panel)
	var layout := VBoxContainer.new()
	panel.add_child(layout)
	var header := HBoxContainer.new()
	layout.add_child(header)
	var title := Label.new()
	title.text = "Discovery Journal"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(title)
	var close_button := Button.new()
	close_button.text = "Close"
	close_button.pressed.connect(func() -> void: visible = false)
	header.add_child(close_button)
	_scroll = ScrollContainer.new()
	_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	layout.add_child(_scroll)
	_list = VBoxContainer.new()
	_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_scroll.add_child(_list)

func refresh() -> void:
	if _list == null:
		return
	for child in _list.get_children():
		child.queue_free()
	if registry == null:
		return
	for entry_id in registry.discovered_ids():
		var entry := registry.get_entry(entry_id)
		if entry == null:
			continue
		var row := HBoxContainer.new()
		row.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_list.add_child(row)
		var label := Label.new()
		label.text = entry.title
		label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(label)
		var type_label := Label.new()
		type_label.text = _type_name(entry.entry_type)
		row.add_child(type_label)

func open_journal() -> void:
	refresh()
	visible = true

func _type_name(entry_type: int) -> String:
	match entry_type:
		InspectionEntry.EntryType.DOCUMENT:
			return "Document"
		InspectionEntry.EntryType.MODEL_3D:
			return "3D Model"
		InspectionEntry.EntryType.AUDIO:
			return "Audio"
		InspectionEntry.EntryType.CINEMATIC:
			return "Cinematic"
	return "Unknown"
