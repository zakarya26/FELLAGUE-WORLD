extends Node3D

## An ordinary door: no key, opens away from whoever uses it, from either side.

const MODEL: PackedScene = preload("res://assets/environment/props/door.glb")

var is_open: bool = false
var _busy: bool = false

func _ready() -> void:
	add_child(MODEL.instantiate())
	var body := AnimatableBody3D.new()
	body.sync_to_physics = false
	var shape := BoxShape3D.new()
	shape.size = Vector3(1.36, 2.28, 0.12)
	var collision := CollisionShape3D.new()
	collision.shape = shape
	collision.position = Vector3(0.68, 1.16, 0.0)
	body.add_child(collision)
	add_child(body)

func middle() -> Vector3:
	var parent := get_parent() as Node3D
	return parent.to_global(position + Vector3(0.68, 1.0, 0.0))

func toggle(user_position: Vector3) -> void:
	if _busy:
		return
	_busy = true
	is_open = not is_open
	var parent := get_parent() as Node3D
	var inside := parent.to_local(user_position).z < position.z
	var angle := 0.0
	if is_open:
		angle = deg_to_rad(-105.0 if inside else 105.0)
	var tween := create_tween()
	tween.tween_property(self, "rotation:y", angle, 0.45).set_trans(Tween.TRANS_SINE)
	tween.finished.connect(func() -> void: _busy = false)
	var sound := AudioStreamPlayer3D.new()
	sound.stream = _creak()
	add_child(sound)
	sound.finished.connect(sound.queue_free)
	sound.play()

func _creak() -> AudioStreamWAV:
	var samples := 8000
	var data := PackedByteArray()
	data.resize(samples * 2)
	var phase := 0.0
	for i in samples:
		phase += TAU * (90.0 + 60.0 * sin(i * 0.0021)) / 22050.0
		data.encode_s16(i * 2, int(signf(sin(phase)) * sin(PI * i / samples) * 3500.0))
	var wave := AudioStreamWAV.new()
	wave.format = AudioStreamWAV.FORMAT_16_BITS
	wave.mix_rate = 22050
	wave.data = data
	return wave
