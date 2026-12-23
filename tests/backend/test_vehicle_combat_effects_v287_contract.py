from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "systems/network/vehicle_combat_effects.gd"
PROJECT = ROOT / "project.godot"


def source() -> str:
    return SCRIPT.read_text(encoding="utf-8")


def test_effect_adapter_is_autoloaded_and_subscribes_to_authoritative_signals():
    assert 'VehicleCombatEffects="*res://systems/network/vehicle_combat_effects.gd"' in PROJECT.read_text(encoding="utf-8")
    text = source()
    assert 'VehicleReplication.vehicle_explosion_presented.connect(_on_explosion_presented)' in text
    assert 'VehicleReplication.vehicle_fuel_leak_changed.connect(_on_fuel_leak_changed)' in text


def test_explosion_particles_are_pooled_and_bounded_for_mobile_performance():
    text = source()
    assert 'const MAX_EXPLOSION_POOL := 8' in text
    assert 'const MAX_ACTIVE_FUEL_FIRES := 64' in text
    assert 'func _acquire_explosion_effect() -> Node3D:' in text
    assert 'CPUParticles3D.new()' in text


def test_fuel_leak_effects_follow_vehicle_and_stop_cleanly():
    text = source()
    assert 'func _start_fuel_fire(vehicle_id: String)' in text
    assert 'vehicle.add_child(fire)' in text
    assert 'func _stop_fuel_fire(vehicle_id: String)' in text
    assert 'fire.queue_free()' in text


def test_presentation_does_not_apply_authoritative_gameplay_damage():
    text = source()
    assert 'camera_shake_requested.emit(world_position' in text
    assert 'vehicle_fire_visual_changed.emit(vehicle_id, true)' in text
    assert 'apply_server_vehicle_damage' not in text
    assert 'apply_player_damage' not in text
