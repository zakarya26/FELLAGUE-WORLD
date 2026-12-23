extends SceneTree

## Joystick and camera/fire fingers must work at the same time; heal appears when kits are carried.
## godot --headless --path . -s res://tests/controls/controls_test.gd

const Controls = preload("res://systems/controls/mobile/touch_controls.gd")

var _failures: Array[String] = []
var _hud: Control
var _pressed: Array[String] = []
var _frames: int = 0

func _check(name: String, condition: bool) -> void:
	if condition:
		print("ok   ", name)
	else:
		_failures.append(name)
		print("FAIL ", name)

func _touch(index: int, at: Vector2, down: bool) -> void:
	var event := InputEventScreenTouch.new()
	event.index = index
	event.position = at
	event.pressed = down
	_hud._input(event)

func _drag(index: int, at: Vector2, relative: Vector2) -> void:
	var event := InputEventScreenDrag.new()
	event.index = index
	event.position = at
	event.relative = relative
	_hud._input(event)

func _initialize() -> void:
	_hud = Controls.new()
	root.add_child(_hud)
	_hud.pressed_button.connect(func(id: String): _pressed.append(id))

func _process(_delta: float) -> bool:
	_frames += 1
	if _frames < 2:
		return false
	_hud.size = Vector2(1280, 720)
	_hud.data = {"phase": "ground", "slots": ["AK", "Pistol"], "slot": 0, "medkits": 2, "health": 40.0, "action": ""}
	# finger 0 drives the joystick, finger 1 holds fire and also looks around
	_touch(0, Vector2(200, 560), true)
	_touch(1, _hud._center("fire"), true)
	_drag(0, Vector2(260, 560), Vector2(60, 0))
	_drag(1, _hud._center("fire") + Vector2(0, -20), Vector2(0, -20))
	_check("joystick moves while fire is held", _hud.move.x > 0.5 and _hud.held.get("fire", false))
	_check("camera look works while fire is held", _hud.look.y < 0.0)
	# a third finger on the empty right side also looks
	_touch(2, Vector2(700, 300), true)
	_drag(2, Vector2(720, 300), Vector2(20, 0))
	_check("free finger controls the camera", _hud.look.x > 0.0)
	# jump while still moving and firing
	_touch(3, _hud._center("jump"), true)
	_check("jump pressed independently", _pressed.has("jump") and _hud.move.x > 0.5 and _hud.held.get("fire", false))
	_touch(3, _hud._center("jump"), false)
	_touch(1, _hud._center("fire"), false)
	_check("releasing fire keeps the joystick", not _hud.held.has("fire") and _hud.move.x > 0.5)
	_touch(0, Vector2(260, 560), false)
	_check("releasing the joystick stops movement", _hud.move == Vector2.ZERO)
	_touch(4, _hud._center("heal"), true)
	_check("heal button works when a kit is carried", _pressed.has("heal"))
	_touch(4, _hud._center("heal"), false)
	_hud.data["medkits"] = 0
	_check("heal button hidden without kits", not _hud._shown("heal"))
	for id in ["fire", "aim", "reload", "jump", "crouch", "prone", "swap", "use", "run"]:
		_check("button exists: " + id, _hud.BUTTONS.has(id))
	for failure in _failures:
		print("FAIL ", failure)
	print("controls test: ", "PASSED" if _failures.is_empty() else "FAILED")
	quit(0 if _failures.is_empty() else 1)
	return true
