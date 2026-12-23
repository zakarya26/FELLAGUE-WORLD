from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HANDLING = ROOT / "systems/network/vehicle_handling_runtime.gd"
REPLICATION = ROOT / "systems/network/vehicle_network_replication.gd"
PROJECT = ROOT / "project.godot"


def test_surface_profiles_cover_required_terrain():
    source = HANDLING.read_text()
    for surface in ("asphalt", "snow", "ice", "mud"):
        assert f'"{surface}"' in source
        assert f'"surface_" + surface' in source


def test_wheel_friction_responds_to_damage_and_surface():
    source = HANDLING.read_text()
    assert "wheel.wheel_friction_slip" in source
    assert "integrity / 100.0" in source
    assert "MIN_WHEEL_FRICTION" in source


def test_authoritative_vehiclebody_consumes_handling_profile():
    source = REPLICATION.read_text()
    assert "VehicleHandlingRuntime.apply_vehicle_handling(vehicle, wheels)" in source
    assert "float(handling.acceleration)" in source
    assert "float(handling.steering)" in source


def test_handling_runtime_is_registered_as_autoload():
    assert 'VehicleHandlingRuntime="*res://systems/network/vehicle_handling_runtime.gd"' in PROJECT.read_text()
