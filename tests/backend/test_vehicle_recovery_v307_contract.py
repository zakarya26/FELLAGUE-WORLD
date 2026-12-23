from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "systems/network/vehicle_network_replication.gd"


def test_recovery_is_requested_through_server_validated_rpc():
    source = RUNTIME.read_text()
    assert 'func request_vehicle_recovery()' in source
    assert '@rpc("any_peer", "reliable", "call_remote")\nfunc _rpc_request_vehicle_recovery' in source
    assert 'multiplayer.get_remote_sender_id()' in source
    assert 'func _server_recover_vehicle' in source


def test_only_current_driver_can_recover_its_registered_vehicle():
    source = RUNTIME.read_text()
    recovery = source.split('func _server_recover_vehicle', 1)[1].split('func _server_passenger_fire', 1)[0]
    assert 'not _player_vehicle.has(peer_id)' in recovery
    assert 'int(data.seats[0]) != peer_id' in recovery
    assert 'vehicle_recovery_driver_required' in recovery


def test_recovery_requires_flipped_slow_vehicle_and_has_cooldown():
    source = RUNTIME.read_text()
    recovery = source.split('func _server_recover_vehicle', 1)[1].split('func _server_passenger_fire', 1)[0]
    assert 'VEHICLE_RECOVERY_COOLDOWN_MS' in recovery
    assert 'VEHICLE_RECOVERY_MAX_SPEED' in recovery
    assert 'not flipped or speed > VEHICLE_RECOVERY_MAX_SPEED' in recovery
    assert 'destroyed' in recovery and 'immobilized' in recovery


def test_recovery_is_authoritative_upright_and_zeroes_velocity():
    source = RUNTIME.read_text()
    recovery = source.split('func _server_recover_vehicle', 1)[1].split('func _server_passenger_fire', 1)[0]
    assert 'node.global_transform = recovered_transform' in recovery
    assert 'body.linear_velocity = Vector3.ZERO' in recovery
    assert 'body.angular_velocity = Vector3.ZERO' in recovery
    assert 'rollover_sequence' in recovery


def test_recovery_confirmation_is_replicated_and_validated():
    source = RUNTIME.read_text()
    assert '"recovery_sequence": int(data.get("recovery_sequence", 0))' in source
    assert 'incoming_recovery_sequence > previous_recovery_sequence' in source
    assert 'vehicle_recovery_confirmed.emit' in source
    validation = source.split('func _valid_vehicle_snapshot', 1)[1]
    assert 'recovery_sequence' in validation
