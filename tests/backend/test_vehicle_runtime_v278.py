import pytest
from backend.combat.vehicle_damage import VehicleDamageService
from backend.combat.vehicle_operation import VehicleOperationModel
from backend.combat.vehicle_runtime import VehicleRuntimeController, VehicleRuntimeError


def profile(vehicle_id="car-01", component=None, damage=0, wheel=None):
    svc = VehicleDamageService()
    svc.register_vehicle(vehicle_id)
    if component:
        svc.apply_damage(event_id="damage-1", vehicle_id=vehicle_id, component=component,
                         damage=damage, wheel=wheel, server_confirmed=True,
                         server_physics_confirmed=True)
    return VehicleOperationModel.derive(svc.get_vehicle(vehicle_id))


def test_runtime_consumes_profile_and_caps_speed():
    runtime = VehicleRuntimeController("car-01")
    runtime.apply_profile(profile())
    state = runtime.step(sequence=1, throttle=1, brake=0, steering=.5, delta=.1)
    assert state["speed"] > 0
    assert state["steering"] == .5


def test_damaged_engine_reduces_acceleration():
    healthy, damaged = VehicleRuntimeController("car-01"), VehicleRuntimeController("car-01")
    healthy.apply_profile(profile())
    damaged.apply_profile(profile(component="engine", damage=200))
    a = healthy.step(sequence=1, throttle=1, brake=0, steering=0, delta=.1)
    b = damaged.step(sequence=1, throttle=1, brake=0, steering=0, delta=.1)
    assert b["speed"] < a["speed"]


def test_destroyed_vehicle_cannot_move():
    runtime = VehicleRuntimeController("car-01")
    runtime.apply_profile(profile(component="body", damage=1000))
    state = runtime.step(sequence=1, throttle=1, brake=0, steering=1, delta=.1)
    assert state["speed"] == 0 and state["steering"] == 0
    assert state["immobilized"] is True


def test_stale_profile_and_replayed_input_are_rejected():
    runtime = VehicleRuntimeController("car-01")
    runtime.apply_profile(profile())
    old = profile()
    old["source_revision"] = -1
    with pytest.raises(VehicleRuntimeError, match="invalid_profile_revision"):
        runtime.apply_profile(old)
    runtime.step(sequence=3, throttle=0, brake=0, steering=0, delta=.05)
    with pytest.raises(VehicleRuntimeError, match="replayed_vehicle_input"):
        runtime.step(sequence=3, throttle=1, brake=0, steering=0, delta=.05)


def test_invalid_delta_and_input_are_rejected():
    runtime = VehicleRuntimeController("car-01")
    runtime.apply_profile(profile())
    with pytest.raises(VehicleRuntimeError, match="vehicle_input_out_of_range"):
        runtime.step(sequence=1, throttle=1, brake=0, steering=0, delta=.5)
