from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "systems/network/vehicle_crash_physics_runtime.gd"
PROJECT = ROOT / "project.godot"


def test_crash_runtime_is_server_authoritative_and_bounded():
    source = RUNTIME.read_text()
    assert "if not NetSession.is_server" in source
    assert "MAX_REGISTERED_VEHICLES := 128" in source
    assert "vehicle.contact_monitor = true" in source
    assert "vehicle.get_contact_count() > 0" in source


def test_impact_threshold_cooldown_and_damage_are_bounded():
    source = RUNTIME.read_text()
    assert "MIN_IMPACT_SPEED := 5.5" in source
    assert "IMPACT_COOLDOWN_MS := 180" in source
    assert "MAX_DAMAGE_PER_IMPACT := 45.0" in source
    assert "clampf((impact_speed - MIN_IMPACT_SPEED) * 1.65, 1.0, MAX_DAMAGE_PER_IMPACT)" in source


def test_component_damage_and_vehicle_disable_hooks_exist():
    source = RUNTIME.read_text()
    for component in ["chassis", "engine", "suspension", "wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr"]:
        assert component in source
    assert "vehicle_disabled_by_crash.emit(vehicle_id)" in source
    assert "vehicle.engine_force = 0.0" in source


def test_remote_crash_presentation_is_validated_and_sequenced():
    source = RUNTIME.read_text()
    assert '_rpc_present_crash.rpc(vehicle_id, impact_speed, severity, component, contact_position, _event_sequence)' in source
    assert "sequence <= _last_remote_sequence" in source
    assert "world_position.is_finite()" in source


def test_runtime_autoload_registered():
    assert 'VehicleCrashPhysics="*res://systems/network/vehicle_crash_physics_runtime.gd"' in PROJECT.read_text()
