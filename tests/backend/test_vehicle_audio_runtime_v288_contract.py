from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "systems/network/vehicle_audio_runtime.gd"
PROJECT = ROOT / "project.godot"


def test_audio_runtime_has_engine_skid_and_collision_channels():
    source = SCRIPT.read_text()
    assert '"VehicleEngineAudio"' in source
    assert '"VehicleTireSkidAudio"' in source
    assert "present_vehicle_collision" in source
    assert "AudioStreamPlayer3D" in source


def test_audio_runtime_is_bounded_and_distance_attenuated():
    source = SCRIPT.read_text()
    assert "MAX_COLLISION_VOICES := 12" in source
    assert "COLLISION_COOLDOWN" in source
    assert "audio_max_distance" in source


def test_audio_is_presentation_only_and_stops_on_wreck():
    source = SCRIPT.read_text()
    assert "_on_vehicle_wreck_created" in source
    assert "engine.stop()" in source
    assert "vehicle_audio_state_changed" in source


def test_audio_runtime_is_registered_as_autoload():
    project = PROJECT.read_text()
    assert 'VehicleAudioRuntime="*res://systems/network/vehicle_audio_runtime.gd"' in project
