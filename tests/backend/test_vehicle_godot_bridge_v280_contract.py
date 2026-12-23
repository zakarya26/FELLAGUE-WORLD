from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_vehicle_network_bridge_is_registered_as_autoload():
    project = (ROOT / "project.godot").read_text()
    assert 'VehicleReplication="*res://systems/network/vehicle_network_replication.gd"' in project


def test_vehicle_bridge_uses_server_owned_rpc_contract():
    source = (ROOT / "systems/network/vehicle_network_replication.gd").read_text()
    assert '@rpc("any_peer", "reliable", "call_remote")' in source
    assert '@rpc("any_peer", "unreliable_ordered", "call_remote")' in source
    assert '@rpc("authority", "unreliable_ordered", "call_remote")' in source
    assert "driver_authority_required" in source
    assert "replayed_vehicle_input" in source
    assert "_server_driver_input(multiplayer.get_remote_sender_id()" in source


def test_disconnect_releases_server_vehicle_occupancy():
    source = (ROOT / "systems/network/network_session.gd").read_text()
    assert "VehicleReplication.remove_peer(peer_id)" in source


def test_vehicle_physics_uses_collision_aware_godot_body_types():
    source = (ROOT / "systems/network/vehicle_network_replication.gd").read_text()
    assert "node is VehicleBody3D" in source
    assert "vehicle.engine_force" in source
    assert "vehicle.brake" in source
    assert "node is CharacterBody3D" in source
    assert "body.move_and_slide()" in source


def test_driver_input_watchdog_timestamp_is_updated_on_accepted_input():
    source = (ROOT / "systems/network/vehicle_network_replication.gd").read_text()
    assert 'data.last_input_ms = Time.get_ticks_msec()' in source
    assert "INPUT_WATCHDOG_MS := 250" in source


def test_authoritative_vehicle_damage_is_bounded_and_replicated():
    source = (ROOT / "systems/network/vehicle_network_replication.gd").read_text()
    assert "func apply_server_vehicle_damage" in source
    assert "damage > 500.0" in source
    assert '"health": float(data.health)' in source
    assert '"immobilized": bool(data.immobilized)' in source
