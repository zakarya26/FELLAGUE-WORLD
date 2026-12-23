from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_passenger_fire_is_explicit_server_validated_intent():
    source = (ROOT / "systems/network/vehicle_network_replication.gd").read_text()
    assert "func request_passenger_fire" in source
    assert '@rpc("any_peer", "unreliable_ordered", "call_remote")' in source
    assert "func _server_passenger_fire" in source
    assert "passenger_fire_authorized.emit" in source


def test_driver_cannot_use_passenger_fire_path_and_seat_is_bounded():
    source = (ROOT / "systems/network/vehicle_network_replication.gd").read_text()
    handler = source.split("func _server_passenger_fire", 1)[1].split("func _valid_input", 1)[0]
    assert "if seat_index <= 0 or seat_index >= 4" in handler
    assert "passenger_seat_required" in handler


def test_passenger_fire_rejects_bad_aim_replay_and_spam():
    source = (ROOT / "systems/network/vehicle_network_replication.gd").read_text()
    handler = source.split("func _server_passenger_fire", 1)[1].split("func _valid_input", 1)[0]
    assert "invalid_passenger_aim" in handler
    assert "sequence <= last_sequence" in handler
    assert "now_ms - last_fire_ms < 60" in handler


def test_passenger_fire_does_not_apply_damage_or_client_authority():
    source = (ROOT / "systems/network/vehicle_network_replication.gd").read_text()
    handler = source.split("func _server_passenger_fire", 1)[1].split("func _valid_input", 1)[0]
    assert "passenger_fire_authorized.emit" in handler
    assert "apply_server_vehicle_damage" not in handler
    assert "NetSession.is_server" in handler
