from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_client_replica_registration_does_not_grant_authority():
    source = (ROOT / "systems/network/vehicle_network_replication.gd").read_text()
    assert "func register_replica_vehicle" in source
    assert "if NetSession.is_server or not _valid_id(vehicle_id)" in source


def test_peer_character_registration_and_four_seat_anchors_exist():
    source = (ROOT / "systems/network/vehicle_network_replication.gd").read_text()
    assert "func register_peer_character" in source
    assert 'vehicle.get_node_or_null("Seats/Seat_%d" % seat_index)' in source
    assert "func _fallback_seat_offset" in source
    assert "range(4)" in source


def test_server_occupancy_attaches_and_leave_detaches_character():
    source = (ROOT / "systems/network/vehicle_network_replication.gd").read_text()
    enter = source.split("func _server_enter", 1)[1].split("func _server_leave", 1)[0]
    leave = source.split("func _server_leave", 1)[1].split("func _server_driver_input", 1)[0]
    assert "_attach_occupant(vehicle_id, peer_id)" in enter
    assert "_detach_occupant(vehicle_id, peer_id)" in leave


def test_client_snapshots_update_replica_and_apply_occupants():
    source = (ROOT / "systems/network/vehicle_network_replication.gd").read_text()
    assert "replica_node.global_position = packet.position" in source
    assert "replica_node.global_rotation = packet.rotation" in source
    assert "_apply_remote_occupants(vehicle_id, packet.get(\"occupants\", []))" in source
