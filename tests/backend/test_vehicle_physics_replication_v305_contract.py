from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "systems/network/vehicle_network_replication.gd"


def test_snapshots_include_authoritative_linear_and_angular_velocity():
    source = RUNTIME.read_text()
    publish = source.split("func _publish_vehicle", 1)[1].split("func finalize_vehicle_destruction", 1)[0]
    assert '"linear_velocity": linear_velocity' in publish
    assert '"angular_velocity": angular_velocity' in publish
    assert '"is_flipped":' in publish


def test_physics_state_is_emitted_as_confirmed_replica_data():
    source = RUNTIME.read_text()
    receive = source.split("func _rpc_receive_vehicle_snapshot", 1)[1].split("func _reconcile_local_driver", 1)[0]
    assert "replica.linear_velocity = packet.linear_velocity" in receive
    assert "replica.angular_velocity = packet.angular_velocity" in receive
    assert "vehicle_physics_state_received.emit" in receive


def test_untrusted_physics_vectors_are_bounded_and_finite():
    source = RUNTIME.read_text()
    validation = source.split("func _valid_vehicle_snapshot", 1)[1].split("@rpc(\"authority\", \"reliable\", \"call_remote\")", 1)[0]
    assert "_valid_replicated_velocity(packet.linear_velocity, MAX_REPLICATED_LINEAR_SPEED)" in validation
    assert "_valid_replicated_velocity(packet.angular_velocity, MAX_REPLICATED_ANGULAR_SPEED)" in validation
    assert "velocity.length() <= maximum" in source


def test_server_extracts_physics_without_giving_clients_authority():
    source = RUNTIME.read_text()
    assert "func _vehicle_linear_velocity" in source
    assert "func _vehicle_angular_velocity" in source
    assert "if not NetSession.is_server or not _vehicles.has(vehicle_id)" in source
