from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "systems/network/vehicle_network_replication.gd"


def test_server_snapshot_includes_authoritative_driver_and_ack():
    source = RUNTIME.read_text()
    publish = source.split("func _publish_vehicle", 1)[1].split("func finalize_vehicle_destruction", 1)[0]
    assert '"driver_peer_id": int(data.seats[0])' in publish
    assert '"driver_input_ack": int(data.last_input_sequence.get(int(data.seats[0]), -1))' in publish


def test_client_emits_ack_only_for_its_own_driver_peer():
    source = RUNTIME.read_text()
    receive = source.split("func _rpc_receive_vehicle_snapshot", 1)[1].split("func _valid_vehicle_snapshot", 1)[0]
    assert 'driver_peer_id == multiplayer.get_unique_id()' in receive
    assert 'vehicle_input_acknowledged.emit(vehicle_id, acknowledged_sequence)' in receive


def test_snapshot_rejects_missing_or_invalid_ack_metadata():
    source = RUNTIME.read_text()
    validate = source.split("func _valid_vehicle_snapshot", 1)[1].split("@rpc(\"authority\", \"reliable\", \"call_remote\")", 1)[0]
    assert 'not packet.has("driver_peer_id")' in validate
    assert 'int(packet.driver_input_ack) < -1' in validate


def test_acknowledgement_signal_is_public_contract():
    source = RUNTIME.read_text()
    assert 'signal vehicle_input_acknowledged(vehicle_id: String, acknowledged_sequence: int)' in source
