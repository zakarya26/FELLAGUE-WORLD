from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "systems/network/vehicle_network_replication.gd"


def test_client_buffers_bounded_driver_input_history():
    source = RUNTIME.read_text()
    assert "const MAX_PREDICTED_INPUTS := 128" in source
    assert "_pending_driver_inputs" in source
    assert "while history.size() > MAX_PREDICTED_INPUTS" in source


def test_only_local_driver_gets_client_side_prediction():
    source = RUNTIME.read_text()
    predict = source.split("func _predict_local_driver_input", 1)[1].split("func _apply_predicted_vehicle_input", 1)[0]
    assert "int(seats[0]) != local_peer" in predict
    assert "node is VehicleBody3D" in predict


def test_authoritative_ack_prunes_history_and_replays_unacknowledged_inputs():
    source = RUNTIME.read_text()
    reconcile = source.split("func _reconcile_local_driver", 1)[1].split("func _valid_vehicle_snapshot", 1)[0]
    assert "int(input.sequence) > acknowledged_sequence" in reconcile
    assert "_pending_driver_inputs[vehicle_id] = remaining" in reconcile
    assert "_apply_predicted_vehicle_input(node" in reconcile


def test_server_remains_authoritative_and_remote_replicas_interpolate():
    source = RUNTIME.read_text()
    receive = source.split("func _rpc_receive_vehicle_snapshot", 1)[1].split("func _reconcile_local_driver", 1)[0]
    assert "if not is_local_driver" in receive
    assert "replica.target_transform = incoming_transform" in receive
    assert "_server_driver_input" in source
