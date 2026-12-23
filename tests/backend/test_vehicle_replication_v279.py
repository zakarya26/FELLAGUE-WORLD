import pytest
from backend.combat.vehicle_runtime import VehicleRuntimeController
from backend.combat.vehicle_replication import VehicleReplicationService, VehicleReplicationError


def make_service():
    runtime = VehicleRuntimeController("car-01")
    runtime.apply_profile({"vehicle_id": "car-01", "source_revision": 0,
        "engine_power_factor": 1.0, "maximum_speed_factor": 1.0,
        "traction_factor": 1.0, "steering_factor": 1.0, "immobilized": False})
    service = VehicleReplicationService()
    service.register("car-01", runtime)
    return service


def test_driver_input_is_authoritative_and_replicated():
    service = make_service()
    service.enter(player_id="p1", vehicle_id="car-01", seat=0)
    snap = service.submit_driver_input(player_id="p1", vehicle_id="car-01", sequence=1,
        throttle=1, brake=0, steering=.5, delta=.1)
    assert snap["state"]["speed"] > 0
    assert snap["state"]["input_sequence"] == 1
    assert snap["occupants"][0] == "p1"
    assert snap["snapshot_id"] == 1


def test_passenger_cannot_control_and_seats_are_exclusive():
    service = make_service()
    service.enter(player_id="driver", vehicle_id="car-01", seat=0)
    service.enter(player_id="passenger", vehicle_id="car-01", seat=1)
    with pytest.raises(VehicleReplicationError, match="driver_authority_required"):
        service.submit_driver_input(player_id="passenger", vehicle_id="car-01", sequence=1,
            throttle=1, brake=0, steering=0, delta=.1)
    with pytest.raises(VehicleReplicationError, match="vehicle_seat_occupied"):
        service.enter(player_id="other", vehicle_id="car-01", seat=1)


def test_player_cannot_occupy_two_vehicles_and_can_leave():
    service = make_service()
    runtime = VehicleRuntimeController("car-02")
    runtime.apply_profile({"vehicle_id": "car-02", "source_revision": 0,
        "engine_power_factor": 1.0, "maximum_speed_factor": 1.0,
        "traction_factor": 1.0, "steering_factor": 1.0, "immobilized": False})
    service.register("car-02", runtime)
    service.enter(player_id="p1", vehicle_id="car-01", seat=0)
    with pytest.raises(VehicleReplicationError, match="player_already_in_vehicle"):
        service.enter(player_id="p1", vehicle_id="car-02", seat=0)
    service.leave(player_id="p1")
    assert service.snapshot("car-01")["occupants"][0] is None


def test_replayed_input_does_not_advance_replication_snapshot():
    service = make_service()
    service.enter(player_id="p1", vehicle_id="car-01", seat=0)
    service.submit_driver_input(player_id="p1", vehicle_id="car-01", sequence=2,
        throttle=.5, brake=0, steering=0, delta=.1)
    with pytest.raises(VehicleReplicationError, match="replayed_vehicle_input"):
        service.submit_driver_input(player_id="p1", vehicle_id="car-01", sequence=2,
            throttle=1, brake=0, steering=0, delta=.1)
    assert service.snapshot("car-01")["snapshot_id"] == 1
