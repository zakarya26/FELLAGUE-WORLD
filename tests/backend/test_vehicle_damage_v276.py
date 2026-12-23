import pytest

from backend.combat.vehicle_damage import VehicleDamageError, VehicleDamageService


def setup_service():
    service = VehicleDamageService()
    service.register_vehicle("jeep-01")
    return service


def hit(service, **overrides):
    args = dict(event_id="hit-01", vehicle_id="jeep-01", component="body", damage=100,
                server_confirmed=True, server_physics_confirmed=True)
    args.update(overrides)
    return service.apply_damage(**args)


def test_component_damage_scales_and_revision_increments():
    service = setup_service()
    result = hit(service, component="engine", damage=100)
    assert result["damage_applied"] == 135
    assert service.get_vehicle("jeep-01")["engine_health"] == 265
    assert result["revision"] == 1


def test_wheel_damage_is_isolated_to_selected_wheel():
    service = setup_service()
    hit(service, component="wheel", wheel="front_left", damage=50)
    state = service.get_vehicle("jeep-01")
    assert state["wheel_health"]["front_left"] == 90
    assert state["wheel_health"]["front_right"] == 180


def test_fuel_tank_damage_does_not_directly_destroy_vehicle():
    service = setup_service()
    result = hit(service, component="fuel_tank", damage=200)
    assert result["component_health_after"] == 0
    assert result["destroyed"] is False


def test_body_or_engine_depletion_marks_vehicle_destroyed():
    service = setup_service()
    result = hit(service, damage=1000)
    assert result["destroyed"] is True
    assert service.get_vehicle("jeep-01")["destroyed"] is True


def test_destroyed_vehicle_does_not_take_more_component_damage():
    service = setup_service()
    hit(service, damage=1000)
    result = hit(service, event_id="after-wreck", component="wheel", wheel="rear_left", damage=100)
    assert result["damage_applied"] == 0


def test_authority_and_physics_confirmation_are_required():
    service = setup_service()
    with pytest.raises(VehicleDamageError, match="vehicle_damage_not_server_confirmed"):
        hit(service, server_confirmed=False)
    with pytest.raises(VehicleDamageError, match="vehicle_damage_not_server_confirmed"):
        hit(service, server_physics_confirmed=False)


def test_duplicate_event_does_not_apply_damage_twice():
    service = setup_service()
    first = hit(service)
    before = service.get_vehicle("jeep-01")
    duplicate = hit(service)
    assert duplicate["duplicate"] is True
    assert duplicate["damage_applied"] == first["damage_applied"]
    assert service.get_vehicle("jeep-01") == before


def test_event_id_cannot_be_reused_for_another_vehicle():
    service = setup_service()
    service.register_vehicle("jeep-02")
    hit(service)
    with pytest.raises(VehicleDamageError, match="event_id_reused_for_different_vehicle"):
        hit(service, vehicle_id="jeep-02")


def test_stale_revision_is_rejected():
    service = setup_service()
    hit(service)
    with pytest.raises(VehicleDamageError, match="stale_vehicle_revision"):
        hit(service, event_id="hit-02", expected_revision=0)


@pytest.mark.parametrize("component,wheel", [("tyre", None), ("wheel", None), ("body", "front_left")])
def test_invalid_component_or_wheel_rejected(component, wheel):
    service = setup_service()
    with pytest.raises(VehicleDamageError):
        hit(service, component=component, wheel=wheel)


@pytest.mark.parametrize("damage", [0, -1, 1001, float("inf"), float("nan"), True])
def test_invalid_damage_rejected(damage):
    service = setup_service()
    with pytest.raises(VehicleDamageError, match="invalid_damage"):
        hit(service, damage=damage)


def test_snapshot_round_trip_preserves_state_and_idempotency():
    service = setup_service()
    hit(service, component="wheel", wheel="rear_right", damage=40)
    restored = VehicleDamageService.from_snapshot(service.snapshot())
    assert restored.get_vehicle("jeep-01") == service.get_vehicle("jeep-01")
    duplicate = hit(restored, component="wheel", wheel="rear_right", damage=40)
    assert duplicate["duplicate"] is True


def test_invalid_snapshot_is_rejected():
    service = setup_service()
    payload = service.snapshot()
    payload["vehicles"][0]["wheel_health"]["front_left"] = -1
    with pytest.raises(VehicleDamageError, match="invalid_snapshot_wheels"):
        VehicleDamageService.from_snapshot(payload)


def test_unknown_vehicle_rejected():
    service = setup_service()
    with pytest.raises(VehicleDamageError, match="unknown_vehicle"):
        hit(service, vehicle_id="missing")
