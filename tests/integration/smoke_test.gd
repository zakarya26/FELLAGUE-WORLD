extends SceneTree

## Loads every script, scene and model, then opens the three scenes and lets them run.
## godot --headless --path . -s res://tests/integration/smoke_test.gd
## Exit code 0 = passed. Engine errors (parse errors) are printed to the log;
## tests/run_godot_validation.sh also scans the log for them.

const SCENES := [
	"res://scenes/main/lobby.tscn",
	"res://scenes/characters/player/fellague_character.tscn",
	"res://scenes/world/arantika.tscn",
]
const RUN_FRAMES := [10, 10, 120]

var _failures: Array[String] = []
var _index: int = -1
var _frames: int = 0
var _current: Node

func _initialize() -> void:
	var count := 0
	for path in _collect("res://"):
		count += 1
		if ResourceLoader.load(path) == null:
			_failures.append("cannot load " + path)
	print("loaded %d resources" % count)
	_next_scene()

func _collect(dir_path: String) -> Array[String]:
	var found: Array[String] = []
	var dir := DirAccess.open(dir_path)
	if dir == null:
		return found
	for sub in dir.get_directories():
		if sub.begins_with(".") or sub in ["store", "tools", "tests", "documentation"]:
			continue
		found.append_array(_collect(dir_path.path_join(sub)))
	for file in dir.get_files():
		if file.get_extension() in ["gd", "tscn", "glb"]:
			found.append(dir_path.path_join(file))
	return found

func _next_scene() -> void:
	if _current != null:
		_current.queue_free()
		_current = null
	_index += 1
	_frames = 0
	if _index >= SCENES.size():
		return
	var packed := load(SCENES[_index]) as PackedScene
	if packed == null:
		_failures.append("cannot load scene " + SCENES[_index])
		return
	_current = packed.instantiate()
	root.add_child(_current)
	print("opened ", SCENES[_index])

func _process(_delta: float) -> bool:
	if _index >= SCENES.size():
		for failure in _failures:
			print("FAIL ", failure)
		print("smoke test: ", "PASSED" if _failures.is_empty() else "FAILED")
		quit(0 if _failures.is_empty() else 1)
		return true
	_frames += 1
	if _frames >= RUN_FRAMES[_index]:
		_next_scene()
	return false
