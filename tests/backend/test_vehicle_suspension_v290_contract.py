from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HANDLING = ROOT / "systems/network/vehicle_handling_runtime.gd"
REPLICATION = ROOT / "systems/network/vehicle_network_replication.gd"
PROJECT = ROOT / "project.godot"


def test_surface_profiles_define_suspension_response():
    source = HANDLING.read_text()
    for key in ('"stiffness"', '"compression"', '"relaxation"', '"travel"'):
        assert key in source
    for surface in ("asphalt", "snow", "ice", "mud"):
        assert f'"{surface}"' in source


def test_each_contact_wheel_gets_surface_specific_suspension():
    source = HANDLING.read_text()
    for property_name in (
        "suspension_stiffness",
        "damping_compression",
        "damping_relaxation",
        "suspension_travel",
        "suspension_max_force",
    ):
        assert f"wheel.{property_name}" in source
    assert "_surface_for_wheel(wheel)" in source


def test_wheel_damage_reduces_suspension_capacity_and_friction():
    source = HANDLING.read_text()
    assert "wheel.wheel_friction_slip" in source
    assert "DEFAULT_SUSPENSION_FORCE * lerpf(0.45, 1.0, condition)" in source
    assert "lerpf(0.65, 1.0, condition)" in source


def test_authoritative_replication_still_consumes_handling_result():
    source = REPLICATION.read_text()
    assert "VehicleHandlingRuntime.apply_vehicle_handling(vehicle, wheels)" in source
    assert "float(handling.acceleration)" in source
    assert "float(handling.steering)" in source


def test_handling_autoload_remains_registered():
    assert 'VehicleHandlingRuntime="*res://systems/network/vehicle_handling_runtime.gd"' in PROJECT.read_text()
