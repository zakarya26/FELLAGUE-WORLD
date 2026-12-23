from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "systems/network/vehicle_network_replication.gd"


def test_every_vehicle_snapshot_gets_a_monotonic_per_vehicle_transport_sequence():
    source = RUNTIME.read_text()
    publish = source.split("func _publish_vehicle", 1)[1].split("func finalize_vehicle_destruction", 1)[0]
    assert 'data.last_network_sequence = int(data.get("last_network_sequence", 0)) + 1' in publish
    assert '"vehicle_sequence": int(data.last_network_sequence)' in publish


def test_client_rejects_stale_or_reordered_vehicle_snapshots_before_applying_state():
    source = RUNTIME.read_text()
    receive = source.split("func _rpc_receive_vehicle_snapshot", 1)[1].split("func _valid_vehicle_snapshot", 1)[0]
    assert 'incoming_sequence <= int(replica.get("last_network_sequence", 0))' in receive
    assert receive.index('incoming_sequence <=') < receive.index('replica_node.global_position = packet.position')


def test_client_validates_snapshot_vectors_motion_damage_fuel_wheels_and_occupants():
    source = RUNTIME.read_text()
    validator = source.split("func _valid_vehicle_snapshot", 1)[1].split("func _rpc_reject_vehicle_request", 1)[0]
    for contract in ["is_finite(position.x)", "is_finite(rotation.x)", '"speed", "health", "fuel_level", "fuel_leak_rate"', "MAX_SPEED * 1.5", "MAX_FUEL_LEAK_RATE", "wheels.size() != 4", "occupants.size() != 4"]:
        assert contract in validator


def test_each_vehicle_tracks_its_own_snapshot_sequence_on_server_and_replica():
    source = RUNTIME.read_text()
    assert source.count('"last_network_sequence": 0') >= 2
