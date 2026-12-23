import pytest
from backend.combat.vehicle_destruction import VehicleDestructionError, VehicleDestructionService


def create(**overrides):
    args = dict(event_id="wreck-1", vehicle_id="car-1", revision=7,
        occupants=[{"player_id":"p1", "seat":0, "safe_exit_position":[2,0,0]},
                   {"player_id":"p2", "seat":2}],
        blast_origin=[0,0,0], blast_radius=20, maximum_damage=100,
        server_confirmed=True, server_physics_confirmed=True)
    args.update(overrides)
    return args


def test_destruction_evacuation_and_pending_safe_exit():
    result = VehicleDestructionService().destroy(**create())
    assert result["destroyed"] is True
    assert [x["evacuation_status"] for x in result["occupants"]] == ["evacuated", "pending_safe_exit"]


def test_client_cannot_authorize_destruction():
    with pytest.raises(VehicleDestructionError, match="not_server_confirmed"):
        VehicleDestructionService().destroy(**create(server_confirmed=False))


def test_blast_damage_uses_server_confirmed_visibility_and_distance():
    service = VehicleDestructionService()
    service.destroy(**create(occupants=[]))
    result = service.resolve_blast_targets(event_id="wreck-1", server_physics_confirmed=True,
        targets=[{"player_id":"near", "position":[5,0,0], "line_of_sight_clear":True},
                 {"player_id":"blocked", "position":[1,0,0], "line_of_sight_clear":False},
                 {"player_id":"far", "position":[25,0,0], "line_of_sight_clear":True}])
    assert result[0]["damage"] == 75
    assert result[1]["damage"] == 0 and result[1]["blocked"]
    assert result[2]["damage"] == 0 and result[2]["blocked"]


def test_duplicate_destruction_event_is_idempotent():
    service = VehicleDestructionService()
    service.destroy(**create())
    duplicate = service.destroy(**create())
    assert duplicate["duplicate"] is True


def test_event_replay_cannot_target_another_vehicle():
    service = VehicleDestructionService()
    service.destroy(**create())
    with pytest.raises(VehicleDestructionError, match="reused"):
        service.destroy(**create(vehicle_id="car-2"))


def test_rejects_bad_exit_and_nonfinite_blast_data():
    with pytest.raises(VehicleDestructionError, match="safe_exit"):
        VehicleDestructionService().destroy(**create(occupants=[{"player_id":"p", "seat":1, "safe_exit_position":[float('nan'),0,0]}]))
    with pytest.raises(VehicleDestructionError, match="blast_radius"):
        VehicleDestructionService().destroy(**create(blast_radius=float('inf')))
