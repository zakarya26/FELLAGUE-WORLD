from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "systems/network/vehicle_garage_runtime.gd"


def test_late_joining_client_requests_vehicle_cosmetic_snapshot_after_visual_registration():
    source = RUNTIME.read_text()
    registration = source.split("func register_vehicle_visuals", 1)[1].split("func unregister_vehicle_visuals", 1)[0]
    assert "_request_vehicle_snapshot(vehicle_id)" in registration
    assert "_rpc_request_customization_snapshot.rpc_id(1, vehicle_id)" in source


def test_server_targets_snapshot_to_requesting_peer_and_sends_compact_versioned_state():
    source = RUNTIME.read_text()
    handler = source.split("func _rpc_request_customization_snapshot", 1)[1].split("func set_vehicle_owner", 1)[0]
    assert "multiplayer.get_remote_sender_id()" in handler
    assert "_rpc_sync_customization.rpc_id(peer_id" in handler
    assert '"revision"' in handler


def test_cosmetic_replication_uses_per_vehicle_revision_not_global_cross_vehicle_gate():
    source = RUNTIME.read_text()
    sync = source.split("func _rpc_sync_customization", 1)[1].split("func _reject", 1)[0]
    assert "vehicle_revision < int(state.get(\"revision\", 0))" in sync
    assert "global_revision <= _last_remote_revision" not in sync
    assert "_apply_visuals(state, clean)" in sync


def test_snapshot_requests_are_bounded_per_vehicle_to_avoid_repeated_join_spam():
    source = RUNTIME.read_text()
    assert "_snapshot_requests_ms" in source
    assert "< 1000" in source
