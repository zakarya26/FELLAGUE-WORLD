from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "systems/network/vehicle_network_replication.gd"


def test_server_authoritative_wreck_finalization_and_idempotency():
    source = SCRIPT.read_text()
    body = source.split("func finalize_vehicle_destruction", 1)[1].split("func _create_wreck_obstacle", 1)[0]
    assert "not NetSession.is_server" in body
    assert 'data.get("destroyed", false)' in body
    assert "_rpc_create_vehicle_wreck.rpc" in body
    assert "_publish_vehicle(vehicle_id)" in body


def test_wreck_replica_uses_static_collision_and_mesh_geometry():
    source = SCRIPT.read_text()
    body = source.split("func _create_wreck_obstacle", 1)[1].split("@rpc(\"authority\", \"reliable\", \"call_remote\")", 1)[0]
    assert "StaticBody3D.new()" in body
    assert "create_trimesh_shape()" in body
    assert "CollisionShape3D.new()" in body


def test_wheel_damage_is_indexed_and_replicated():
    source = SCRIPT.read_text()
    assert 'wheel_index: int = 0' in source
    assert 'wheel_index < 0 or wheel_index >= 4' in source
    assert '"wheel_integrity"' in source
    assert 'damaged_wheels += 1' in source
    assert '"destroyed": bool(data.get("destroyed", false))' in source
