extends Node

## Lightweight procedural mobile audio. No large WAV/MP3 assets are required;
## short generated sound cues cover combat, movement, UI and storm feedback.

const POOL_SIZE := 8
var _pool: Array[AudioStreamPlayer] = []
var _cursor: int = 0

func _ready() -> void:
	for index in POOL_SIZE:
		var player := AudioStreamPlayer.new()
		player.name = "ProceduralCue_%d" % index
		player.bus = "Master"
		player.volume_db = -8.0
		add_child(player)
		_pool.append(player)

func _player() -> AudioStreamPlayer:
	var player := _pool[_cursor]
	_cursor = (_cursor + 1) % POOL_SIZE
	if player.playing:
		player.stop()
	return player

func _wav(samples: PackedByteArray, mix_rate: int = 22050) -> AudioStreamWAV:
	var stream := AudioStreamWAV.new()
	stream.format = AudioStreamWAV.FORMAT_16_BITS
	stream.mix_rate = mix_rate
	stream.stereo = false
	stream.data = samples
	return stream

func _tone(duration: float, seed_value: int, kind: String) -> AudioStreamWAV:
	var mix_rate := 22050
	var sample_count := maxi(1, int(duration * mix_rate))
	var bytes := PackedByteArray()
	bytes.resize(sample_count * 2)
	for i in sample_count:
		var time := float(i) / float(mix_rate)
		var envelope := (1.0 - time / duration)
		var noise := sin(float(hash([seed_value, i, kind])) * 12.9898) * 0.5
		var signal := 0.0
		match kind:
			"weapon":
				signal = sin(TAU * (95.0 - time * 40.0) * time) * 0.58 + noise * 0.34
				envelope = exp(-time * 18.0)
			"footstep":
				signal = noise * 0.30 + sin(TAU * 65.0 * time) * 0.12
				envelope = exp(-time * 13.0)
			"zone":
				signal = sin(TAU * (520.0 + sin(time * 8.0) * 28.0) * time) * 0.26
				envelope = sin(PI * minf(time / duration, 1.0))
			"ui":
				signal = sin(TAU * (680.0 + time * 180.0) * time) * 0.22
				envelope = exp(-time * 10.0)
		var sample := clampi(int(clampf(signal * envelope, -1.0, 1.0) * 28000.0), -32768, 32767)
		var low := sample & 0xff
		var high := (sample >> 8) & 0xff
		bytes[i * 2] = low
		bytes[i * 2 + 1] = high
	return _wav(bytes, mix_rate)

func play_weapon(seed_value: int = 1) -> void:
	var player := _player()
	player.volume_db = -7.0
	player.stream = _tone(0.16, seed_value, "weapon")
	player.play()

func play_footstep(seed_value: int = 1) -> void:
	var player := _player()
	player.volume_db = -14.0
	player.stream = _tone(0.10, seed_value, "footstep")
	player.play()

func play_zone(seed_value: int = 1) -> void:
	var player := _player()
	player.volume_db = -10.0
	player.stream = _tone(0.55, seed_value, "zone")
	player.play()

func play_ui(seed_value: int = 1) -> void:
	var player := _player()
	player.volume_db = -12.0
	player.stream = _tone(0.08, seed_value, "ui")
	player.play()
