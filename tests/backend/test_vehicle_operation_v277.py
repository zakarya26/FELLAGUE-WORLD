import pytest

from backend.combat.vehicle_damage import VehicleDamageService
from backend.combat.vehicle_operation import VehicleOperationError, VehicleOperationModel


def state():
    service = VehicleDamageService()
    return service.register_vehicle("car-01")


def damage(current, component, amount, wheel=None):
    service = VehicleDamageService()
    service.register_vehicle("car-01")
    service.apply_damage(event_id="evt", vehicle_id="car-01", component=component,
                         damage=amount, wheel=wheel, server_confirmed=True,
                         server_physics_confirmed=True)
    return service.get_vehicle("car-01")


def test_healthy_vehicle_has_full_operational_factors():
    profile = VehicleOperationModel.derive(state())
    assert profile["engine_power_factor"] == 1
    assert profile["maximum_speed_factor"] == 1
    assert profile["traction_factor"] == 1
    assert profile["steering_factor"] == 1
    assert profile["fire_risk"] == "low"
    assert profile["immobilized"] is False


def test_engine_damage_reduces_power_and_speed():
    profile = VehicleOperationModel.derive(damage(None, "engine", 100))
    assert profile["engine_power_factor"] < 1
    assert profile["maximum_speed_factor"] < 1


def test_single_wheel_damage_reduces_grip_and_steering():
    profile = VehicleOperationModel.derive(damage(None, "wheel", 50, "front_left"))
    assert profile["traction_factor"] < 1
    assert profile["steering_factor"] < 1
    assert profile["front_axle_grip"] < profile["rear_axle_grip"]


def test_fuel_tank_damage_increases_leak_and_fire_risk():
    profile = VehicleOperationModel.derive(damage(None, "fuel_tank", 150))
    assert profile["fuel_leak_severity"] > 0
    assert profile["fire_risk"] == "critical"


def test_destroyed_vehicle_is_immobilized():
    profile = VehicleOperationModel.derive(damage(None, "body", 1000))
    assert profile["immobilized"] is True
    assert profile["engine_power_factor"] == 0
    assert profile["maximum_speed_factor"] == 0


def test_invalid_health_is_rejected():
    invalid = state()
    invalid["engine_health"] = float("nan")
    with pytest.raises(VehicleOperationError, match="invalid_vehicle_health"):
        VehicleOperationModel.derive(invalid)


def test_destroyed_flag_must_match_authoritative_health():
    invalid = state()
    invalid["destroyed"] = True
    with pytest.raises(VehicleOperationError, match="inconsistent_destroyed_state"):
        VehicleOperationModel.derive(invalid)
