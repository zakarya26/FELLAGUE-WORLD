from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "systems/network/vehicle_garage_runtime.gd"
PROJECT = ROOT / "project.godot"


def test_garage_runtime_is_bounded_and_server_authoritative():
    source = RUNTIME.read_text()
    assert "MAX_VEHICLES := 128" in source
    assert "MAX_PEER_BINDINGS := 256" in source
    assert "if not NetSession.is_server" in source
    assert "register_authenticated_peer" in source
    assert "set_vehicle_owner" in source


def test_cosmetics_are_whitelisted_and_have_no_gameplay_stat_fields():
    source = RUNTIME.read_text()
    for cosmetic in ["factory_white", "arctic_blue", "forest_green", "desert_tan", "graphite", "matte_black"]:
        assert f'"{cosmetic}"' in source
    for rim in ["factory", "black", "bronze", "white"]:
        assert f'"{rim}"' in source
    for decal in ["unit_stripe", "arctic_rescue", "field_ops"]:
        assert f'"{decal}"' in source
    assert '"speed"' not in source
    assert '"damage"' not in source
    assert '"armor"' not in source


def test_client_requests_are_bound_to_authenticated_owner_and_replay_guarded():
    source = RUNTIME.read_text()
    assert 'multiplayer.get_remote_sender_id()' in source
    assert 'str(_vehicle_owners.get(vehicle_id, "")) != account_id' in source
    assert 'request_sequence <= int(_last_request_sequence.get(peer_id, 0))' in source
    assert 'REQUEST_COOLDOWN_MS := 250' in source
    assert '"not_vehicle_owner"' in source
    assert '"stale_request"' in source


def test_visual_customization_duplicates_materials_and_replication_is_revisioned():
    source = RUNTIME.read_text()
    assert '"body": body_mesh' in source
    assert '"wheels": wheels' in source
    assert '"decals": decals' in source
    assert '(source_material as StandardMaterial3D).duplicate()' in source
    assert '_rpc_sync_customization.rpc(vehicle_id, customization, int(state.revision), _revision)' in source
    sync = source.split('func _rpc_sync_customization', 1)[1].split('func _reject', 1)[0]
    assert 'vehicle_revision < int(state.get("revision", 0))' in sync
    assert 'global_revision <= _last_remote_revision' not in sync
    assert 'vehicle_revision == int(state.get("revision", 0)) and int(state.get("revision", 0)) > 0' in sync


def test_garage_runtime_autoload_registered():
    assert 'VehicleGarageRuntime="*res://systems/network/vehicle_garage_runtime.gd"' in PROJECT.read_text()
