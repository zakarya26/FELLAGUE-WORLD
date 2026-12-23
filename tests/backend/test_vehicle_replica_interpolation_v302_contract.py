from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "systems/network/vehicle_network_replication.gd"


def test_client_replica_uses_latest_authoritative_transform_as_interpolation_target():
    source = RUNTIME.read_text()
    receive = source.split("func _rpc_receive_vehicle_snapshot", 1)[1].split("func _valid_vehicle_snapshot", 1)[0]
    assert 'replica.target_transform = incoming_transform' in receive
    assert 'replica.has_replica_target = true' in receive
    assert 'incoming_sequence <= int(replica.get("last_network_sequence", 0))' in receive


def test_replica_interpolation_is_client_only_and_exponential_smoothing():
    source = RUNTIME.read_text()
    process = source.split("func _process", 1)[1].split("func _physics_process", 1)[0]
    assert 'if NetSession.is_server or delta <= 0.0' in process
    assert '1.0 - exp(-minf(delta, 0.1) * REPLICA_INTERPOLATION_RATE)' in process
    assert 'global_transform.interpolate_with(target, blend)' in process


def test_large_replica_discontinuities_snap_instead_of_smearing_across_map():
    source = RUNTIME.read_text()
    process = source.split("func _process", 1)[1].split("func _physics_process", 1)[0]
    assert 'distance_to(target.origin) >= REPLICA_TELEPORT_DISTANCE' in process
    assert 'node.global_transform = target' in process


def test_server_and_client_replica_records_initialize_interpolation_state():
    source = RUNTIME.read_text()
    assert source.count('"target_transform": vehicle_node.global_transform') >= 2
    assert source.count('"has_replica_target": false') >= 2
