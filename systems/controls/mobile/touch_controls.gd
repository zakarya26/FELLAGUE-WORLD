extends Control

## The whole HUD, drawn in code: joystick, icon buttons, run lock, health, minimap.
## Desktop: WASD, Space, C, Z, R, Q, Shift (run lock), F (fire), H (heal).

const MapData = preload("res://systems/world/world_generation/map_data.gd")

signal pressed_button(id: String)

var move: Vector2 = Vector2.ZERO
var look: Vector2 = Vector2.ZERO
var held: Dictionary = {}
var active: Dictionary = {}          # buttons shown as switched on
var data: Dictionary = {}            # filled by the game every frame
var hit_time: float = 0.0
var hit_kill: bool = false
var hurt_time: float = 0.0

var _stick_finger: int = -1
var _stick_origin: Vector2 = Vector2.ZERO
var _look_finger: int = -1
var _fingers: Dictionary = {}

## id: [anchor (0..1 of the screen), offset in pixels, radius]
const BUTTONS := {
	"fire": [Vector2(1, 1), Vector2(-175, -200), 82.0],
	"aim": [Vector2(1, 1), Vector2(-85, -365), 52.0],
	"jump": [Vector2(1, 1), Vector2(-320, -100), 56.0],
	"crouch": [Vector2(1, 1), Vector2(-455, -85), 50.0],
	"prone": [Vector2(1, 1), Vector2(-575, -80), 46.0],
	"reload": [Vector2(1, 1), Vector2(-325, -245), 50.0],
	"fire_left": [Vector2(0, 1), Vector2(85, -440), 56.0],
	"run": [Vector2(0, 1), Vector2(190, -335), 48.0],
	"slot0": [Vector2(0.5, 1), Vector2(-130, -140), 40.0],
	"slot1": [Vector2(0.5, 1), Vector2(130, -140), 40.0],
	"use": [Vector2(1, 0.5), Vector2(-290, 30), 58.0],
	"swap": [Vector2(1, 1), Vector2(-455, -215), 44.0],
	"heal": [Vector2(0, 1), Vector2(345, -250), 52.0],
	"jump_plane": [Vector2(1, 0.5), Vector2(-200, 80), 78.0],
	"chute": [Vector2(1, 0.5), Vector2(-200, 80), 78.0],
}

func _ready() -> void:
	layout_direction = Control.LAYOUT_DIRECTION_LTR
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE

func _process(delta: float) -> void:
	hit_time = maxf(0.0, hit_time - delta)
	hurt_time = maxf(0.0, hurt_time - delta)
	queue_redraw()

func take_look() -> Vector2:
	var result := look
	look = Vector2.ZERO
	return result

const AIR_ONLY := ["jump_plane", "chute"]

func _shown(id: String) -> bool:
	var phase: String = data.get("phase", "ground")
	if id == "jump_plane":
		return phase == "plane"
	if id == "chute":
		return phase == "fall"
	if id == "use":
		return phase == "ground" and data.get("action", "") != ""
	if id.begins_with("slot"):
		return phase == "ground" and data.get("slots", ["", ""])[int(id.substr(4))] != ""
	if id == "heal":
		return phase == "ground" and int(data.get("medkits", 0)) > 0
	if id == "swap":
		return phase == "ground" and (data.get("slots", ["", ""])[0] != "" or data.get("slots", ["", ""])[1] != "") and (int(data.get("slot", -1)) < 0 or (data.get("slots", ["", ""])[0] != "" and data.get("slots", ["", ""])[1] != ""))
	return phase == "ground"

func _minimap_rect() -> Rect2:
	return Rect2(Vector2(18, 18), Vector2(180, 180))

func _center(id: String) -> Vector2:
	var anchor: Vector2 = BUTTONS[id][0]
	var shift: Vector2 = BUTTONS[id][1]
	return size * anchor + shift

func _again_rect() -> Rect2:
	return Rect2(size * 0.5 + Vector2(-190, 10), Vector2(380, 90))

func _lobby_rect() -> Rect2:
	return Rect2(size * 0.5 + Vector2(-190, 116), Vector2(380, 70))

func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		var at: Vector2 = make_input_local(event).position
		if event.pressed:
			if data.get("over", "") != "":
				if _again_rect().has_point(at):
					pressed_button.emit("again")
				elif _lobby_rect().has_point(at):
					pressed_button.emit("lobby")
				return
			if data.get("map_open", false) or _minimap_rect().has_point(at):
				pressed_button.emit("map")
				return
			var best := ""
			var best_gap := 14.0   # fingers are bigger than the drawn circle
			for id: String in BUTTONS:
				if not _shown(id):
					continue
				var gap := at.distance_to(_center(id)) - float(BUTTONS[id][2])
				if gap <= best_gap:
					best = id
					best_gap = gap
			if best != "":
				_fingers[event.index] = best
				held[best] = true
				pressed_button.emit(best)
				return
			if at.x < size.x * 0.4 and at.y > size.y * 0.3:
				_stick_finger = event.index
				_stick_origin = at
			else:
				_look_finger = event.index
		else:
			if _fingers.has(event.index):
				held.erase(_fingers[event.index])
				_fingers.erase(event.index)
			if event.index == _stick_finger:
				_stick_finger = -1
				move = Vector2.ZERO
			if event.index == _look_finger:
				_look_finger = -1
	elif event is InputEventScreenDrag:
		if event.index == _stick_finger:
			move = ((make_input_local(event).position - _stick_origin) / 90.0).limit_length(1.0)
		elif event.index == _look_finger or str(_fingers.get(event.index, "")).begins_with("fire"):
			look += event.relative
	elif event is InputEventKey and event.pressed and not event.echo:
		var keys := {KEY_SPACE: "jump", KEY_C: "crouch", KEY_Z: "prone", KEY_R: "reload", KEY_Q: "aim", KEY_SHIFT: "run", KEY_E: "use", KEY_X: "swap", KEY_H: "heal", KEY_M: "map", KEY_G: "jump_plane"}
		if keys.has(event.physical_keycode):
			pressed_button.emit(keys[event.physical_keycode])

# ---------------------------------------------------------------- drawing
func _text(at: Vector2, text: String, px: int, color: Color = Color.WHITE, width: float = 400.0) -> void:
	var font := get_theme_default_font()
	var start := at - Vector2(width * 0.5, 0)
	draw_string_outline(font, start, text, HORIZONTAL_ALIGNMENT_CENTER, width, px, 6, Color(0, 0, 0, 0.7))
	draw_string(font, start, text, HORIZONTAL_ALIGNMENT_CENTER, width, px, color)

func _line(c: Vector2, r: float, points: Array) -> void:
	var out := PackedVector2Array()
	for p: Vector2 in points:
		out.append(c + p * r)
	draw_polyline(out, Color.WHITE, maxf(3.0, r * 0.11), true)

func _icon(id: String, c: Vector2, r: float) -> void:
	match id:
		"fire", "fire_left":
			for x: float in [-0.36, 0.0, 0.36]:
				draw_colored_polygon(PackedVector2Array([c + Vector2(x - 0.11, 0.45) * r, c + Vector2(x - 0.11, -0.2) * r,
					c + Vector2(x, -0.5) * r, c + Vector2(x + 0.11, -0.2) * r, c + Vector2(x + 0.11, 0.45) * r]), Color.WHITE)
		"aim":
			draw_arc(c, r * 0.45, 0, TAU, 32, Color.WHITE, 3.0, true)
			for d: Vector2 in [Vector2.UP, Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT]:
				draw_line(c + d * r * 0.2, c + d * r * 0.68, Color.WHITE, 3.0, true)
		"reload":
			draw_arc(c, r * 0.42, -0.3, TAU - 1.3, 32, Color.WHITE, 5.0, true)
			draw_colored_polygon(PackedVector2Array([c + Vector2(0.18, -0.62) * r, c + Vector2(0.58, -0.38) * r, c + Vector2(0.18, -0.16) * r]), Color.WHITE)
		"jump":
			_line(c, r, [Vector2(-0.4, -0.05), Vector2(0, -0.5), Vector2(0.4, -0.05)])
			_line(c, r, [Vector2(-0.4, 0.45), Vector2(0, 0), Vector2(0.4, 0.45)])
		"run":
			draw_circle(c + Vector2(0.18, -0.45) * r, r * 0.14, Color.WHITE)
			_line(c, r, [Vector2(0.1, -0.26), Vector2(-0.08, 0.14), Vector2(0.24, 0.3), Vector2(0.14, 0.62)])
			_line(c, r, [Vector2(-0.08, 0.14), Vector2(-0.28, 0.42), Vector2(-0.56, 0.44)])
			_line(c, r, [Vector2(-0.4, -0.02), Vector2(-0.14, -0.18), Vector2(0.08, -0.22), Vector2(0.24, 0.02), Vector2(0.5, -0.02)])
		"crouch":
			draw_circle(c + Vector2(0.14, -0.4) * r, r * 0.15, Color.WHITE)
			_line(c, r, [Vector2(0.05, -0.2), Vector2(-0.24, 0.16), Vector2(0.22, 0.14), Vector2(0.18, 0.55)])
			_line(c, r, [Vector2(-0.24, 0.16), Vector2(-0.06, 0.52), Vector2(-0.44, 0.55)])
		"heal":
			var cross := Color(1, 1, 1) if float(data.get("health", 100.0)) < 100.0 else Color(1, 1, 1, 0.35)
			draw_rect(Rect2(c + Vector2(-0.14, -0.5) * r, Vector2(0.28, 1.0) * r), cross)
			draw_rect(Rect2(c + Vector2(-0.5, -0.14) * r, Vector2(1.0, 0.28) * r), cross)
		"prone":
			draw_circle(c + Vector2(0.48, -0.02) * r, r * 0.14, Color.WHITE)
			_line(c, r, [Vector2(0.32, 0.14), Vector2(-0.1, 0.24), Vector2(-0.6, 0.3)])
			_line(c, r, [Vector2(0.28, 0.16), Vector2(0.4, 0.36), Vector2(0.64, 0.36)])

func _draw() -> void:
	if data.is_empty():
		return
	var middle := size * 0.5
	if hurt_time > 0.0:
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.8, 0, 0, hurt_time * 0.35))
	# name tags and health bars over enemies
	for tag: Array in data["tags"]:
		var at: Vector2 = tag[0]
		draw_rect(Rect2(at + Vector2(-32, -5), Vector2(64, 8)), Color(0, 0, 0, 0.6))
		draw_rect(Rect2(at + Vector2(-31, -4), Vector2(62.0 * tag[1], 6)), Color(0.95, 0.2, 0.15))
	# Transparent circular aim reticle; the yellow centre dot marks the exact shot ray.
	# Its radius expands with weapon spread while remaining visually lightweight.
	var spread_radius := clampf(tan(deg_to_rad(float(data["spread"]))) / tan(deg_to_rad(float(data["fov"]) * 0.5)) * size.y * 0.5, 10.0, 34.0)
	if data["phase"] == "ground":
		draw_circle(middle, spread_radius, Color(0.72, 0.84, 0.92, 0.075))
		var ring_color := Color(1.0, 0.72, 0.18, 0.9) if data["target"] else Color(0.88, 0.94, 1.0, 0.72)
		draw_arc(middle, spread_radius, 0.0, TAU, 64, ring_color, 2.0, true)
		draw_circle(middle, 3.5, Color(1.0, 0.82, 0.08, 1.0))
	if data["scope"]:
		draw_arc(middle, size.y * 0.42 + size.x, 0, TAU, 96, Color(0, 0, 0, 0.96), size.x * 2.0)
		draw_line(middle - Vector2(size.y * 0.42, 0), middle + Vector2(size.y * 0.42, 0), Color(0, 0, 0, 0.8), 2.0)
		draw_line(middle - Vector2(0, size.y * 0.42), middle + Vector2(0, size.y * 0.42), Color(0, 0, 0, 0.8), 2.0)
	if hit_time > 0.0:
		var mark := Color(1, 0.25, 0.2) if hit_kill else Color(1, 0.9, 0.3)
		for d: Vector2 in [Vector2(1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(-1, -1)]:
			draw_line(middle + d * 9.0, middle + d * 24.0, mark, 4.0)
		if hit_kill:
			_text(middle + Vector2(0, -60), "أقصيت الخصم!", 34, mark)

	var base := _stick_origin if _stick_finger >= 0 else Vector2(170, size.y - 160)
	draw_circle(base, 90.0, Color(0, 0, 0, 0.22))
	draw_arc(base, 90.0, 0, TAU, 48, Color(1, 1, 1, 0.45), 3.0, true)
	draw_circle(base + move * 90.0, 36.0, Color(1, 1, 1, 0.55))
	for id: String in BUTTONS:
		if not _shown(id):
			continue
		var centre := _center(id)
		var radius: float = BUTTONS[id][2]
		var lit := held.has(id) or active.has(id)
		draw_circle(centre, radius, Color(0.95, 0.6, 0.1, 0.75) if lit else Color(0.04, 0.05, 0.07, 0.45))
		draw_arc(centre, radius, 0, TAU, 40, Color(1, 1, 1, 0.55), 2.5, true)
		_icon(id, centre, radius)
		if id == "use":
			_text(centre + Vector2(0, 8), data["action"], 22)
		elif id == "jump_plane" or id == "chute":
			_text(centre + Vector2(0, 10), "اقفز" if id == "jump_plane" else "المظلة", 30)
		elif id == "swap":
			draw_arc(centre, radius * 0.4, 0.4, PI - 0.4, 16, Color.WHITE, 4.0, true)
			draw_arc(centre, radius * 0.4, PI + 0.4, TAU - 0.4, 16, Color.WHITE, 4.0, true)
			var current := int(data.get("slot", -1))
			var next_name: String = data["slots"][1 - current] if current >= 0 else "تبديل"
			_text(centre + Vector2(0, radius + 22), next_name, 18, Color.WHITE, 110.0)
		elif id.begins_with("slot"):
			_text(centre + Vector2(0, 8), data["slots"][int(id.substr(4))], 20, Color.WHITE, 90.0)
		elif id == "heal":
			var low: bool = float(data["health"]) < 35.0
			if low:
				var pulse := 0.5 + 0.5 * sin(Time.get_ticks_msec() / 160.0)
				draw_arc(centre, radius + 6.0, 0, TAU, 40, Color(0.9, 0.2, 0.15, 0.4 + 0.5 * pulse), 4.0, true)
			if float(data.get("heal_cd", 0.0)) > 0.0:
				draw_arc(centre, radius * 0.8, -PI * 0.5, -PI * 0.5 + TAU * float(data["heal_cd"]), 32, Color(1, 0.85, 0.3), 5.0, true)
			_text(centre + Vector2(radius * 0.7, -radius * 0.55), "x%d" % int(data["medkits"]), 24, Color(1, 0.9, 0.5), 60.0)

	# health bar and ammunition
	var bar := Rect2(Vector2(middle.x - 210, size.y - 46), Vector2(420, 20))
	var health: float = data["health"]
	draw_rect(bar.grow(3), Color(0, 0, 0, 0.55))
	draw_rect(Rect2(bar.position, Vector2(bar.size.x * health / 100.0, bar.size.y)), Color(0.9, 0.25, 0.2) if health < 35 else Color(0.95, 0.95, 0.95))
	if health < 35.0 and health > 0.0:
		var hint := "صحتك منخفضة - اضغط زر العلاج" if int(data.get("medkits", 0)) > 0 else "صحتك منخفضة - ابحث عن علاج"
		_text(Vector2(middle.x, size.y - 124), hint, 24, Color(1, 0.4, 0.35), 600.0)
	_text(Vector2(middle.x, size.y - 56), data["weapon"], 28)
	var warm: float = data["warmth"]
	draw_rect(Rect2(middle.x - 213, size.y - 20, 426, 11), Color(0, 0, 0, 0.55))
	draw_rect(Rect2(middle.x - 210, size.y - 18, 420.0 * warm / 100.0, 7), Color(0.3, 0.7, 1.0))
	if data["sheltered"]:
		_text(Vector2(middle.x, size.y - 92), "دفء الملجأ", 22, Color(1, 0.75, 0.35))
	elif warm < 25.0:
		_text(Vector2(middle.x, size.y - 92), "تتجمد! ابحث عن ملجأ", 26, Color(0.5, 0.8, 1.0))
	_text(Vector2(size.x - 130, 46), "الخصوم: %d" % data["enemies"], 30)
	_text(Vector2(size.x - 130, 84), "المنطقة: %d م" % data["radius"], 22, Color(0.6, 0.8, 1.0))
	var zone_seconds := int(data.get("zone_timer", 0))
	var zone_clock := "%02d:%02d" % [floori(float(zone_seconds) / 60.0), zone_seconds % 60]
	var zone_label := "الزون النهائية" if data.get("zone_status", "") == "final" else ("الزون تتحرك: " if data.get("zone_status", "") == "moving" else "تبدأ حركة الزون بعد: ") + zone_clock
	_text(Vector2(size.x - 130, 120), zone_label, 21, Color(0.55, 0.82, 1.0), 420.0)

	_draw_map(_minimap_rect(), false)
	if data["phase"] != "ground":
		var line := "الارتفاع: %d م" % data["altitude"] if data["phase"] != "plane" else "الطائرة تحلّق - اقفز في الوقت المناسب"
		_text(Vector2(middle.x, 70), line, 30)
	if data["banner_alpha"] > 0.01:
		_text(Vector2(middle.x, 140), data["banner"], 46, Color(1, 0.92, 0.5, data["banner_alpha"]), 900.0)
	if data["map_open"]:
		draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, 0.6))
		var side := minf(size.y * 0.86, size.x * 0.9)
		var big := Rect2(middle - Vector2(side, side) * 0.5, Vector2(side, side))
		_draw_map(big, true)

	if data["over"] != "":
		draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, 0.45))
		_text(middle + Vector2(0, -60), data["over"], 56, Color(1, 0.85, 0.3), 900.0)
		draw_rect(_again_rect(), Color(0.95, 0.6, 0.1))
		_text(_again_rect().get_center() + Vector2(0, 12), "العب مرة أخرى", 36)
		draw_rect(_lobby_rect(), Color(0.08, 0.2, 0.4, 0.95))
		_text(_lobby_rect().get_center() + Vector2(0, 11), "الرجوع إلى اللوبي", 30)

## Map of all 25 zones (12000 x 12000 m). North is up.
func _draw_map(box: Rect2, names: bool) -> void:
	var scale_map := box.size.x / (MapData.COLS * MapData.ZONE)
	draw_rect(box, Color(0.08, 0.12, 0.2, 0.75))
	for row in MapData.ROWS:
		for col in MapData.COLS:
			var id: int = MapData.GRID[row][col]
			var tint: Color = MapData.INFO[id]["tint"]
			var region_art: Dictionary = MapData.region_art(id)
			var identity_accent: Color = Color(region_art["accent"])
			var rect := Rect2(box.position + Vector2(col, row) * MapData.ZONE * scale_map, Vector2(MapData.ZONE, MapData.ZONE) * scale_map)
			draw_rect(rect.grow(-1.0), identity_accent.darkened(0.42) if id != data["zone_id"] else identity_accent)
			# Clear cell borders make the 5 x 5 regional layout readable at a glance.
			draw_rect(rect.grow(-1.0), Color(0.88, 0.96, 1.0, 0.72), false, 1.5 if names else 0.8)
			if names:
				# Show the real place name on two centred lines, never the internal ID.
				var label_box := Rect2(rect.position + Vector2(3.0, rect.size.y * 0.5 - rect.size.y * 0.23), Vector2(rect.size.x - 6.0, rect.size.y * 0.46))
				draw_rect(label_box, Color(0.035, 0.09, 0.16, 0.78))
				var words := str(MapData.INFO[id]["name"]).split(" ", false)
				var label_font_size := clampi(int(rect.size.x * 0.17), 11, 18)
				var first_line := " ".join(words.slice(0, mini(1, words.size())))
				var second_line := " ".join(words.slice(1, words.size()))
				if second_line.is_empty():
					_text(label_box.get_center() + Vector2(0, label_font_size * 0.35), first_line, label_font_size, Color(0.96, 0.99, 1.0), label_box.size.x - 4.0)
				else:
					_text(label_box.get_center() + Vector2(0, -1.0), first_line, label_font_size, Color(0.96, 0.99, 1.0), label_box.size.x - 4.0)
					_text(label_box.get_center() + Vector2(0, label_font_size + 1.0), second_line, label_font_size, Color(0.96, 0.99, 1.0), label_box.size.x - 4.0)
	var to_map := func(world: Vector2) -> Vector2: return box.position + (world - MapData.ORIGIN) * scale_map
	# safe zone (blue) and the next one (white)
	for ring: Array in [[data["zone_c"], data["zone_r"], Color(0.3, 0.65, 1.0)], [data["next_c"], data["next_r"], Color(1, 1, 1)]]:
		var previous := Vector2.ZERO
		for k in 65:
			var angle := TAU * k / 64.0
			var point: Vector2 = to_map.call(ring[0] + Vector2(cos(angle), sin(angle)) * float(ring[1]))
			if k > 0 and box.has_point(point) and box.has_point(previous):
				draw_line(previous, point, ring[2], 2.5 if names else 1.5)
			previous = point
	if data["phase"] == "plane" or data["phase"] == "fall":
		draw_line(to_map.call(data["plane_a"]), to_map.call(data["plane_b"]), Color(1, 0.6, 0.1), 2.0)
		draw_circle(to_map.call(data["plane_now"]), 5.0 if names else 3.0, Color(1, 0.6, 0.1))
	var me: Vector2 = to_map.call(data["me"])
	var ahead := Vector2(0, -1).rotated(-float(data["yaw"]))
	var big_size := 14.0 if names else 8.0
	draw_colored_polygon(PackedVector2Array([me + ahead * big_size, me + ahead.rotated(2.5) * big_size * 0.7, me + ahead.rotated(-2.5) * big_size * 0.7]), Color(1, 0.85, 0.2))
	draw_rect(box, Color(1, 1, 1, 0.55), false, 2.0)
