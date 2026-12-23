from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "systems/network/vehicle_structural_damage_runtime.gd"
PROJECT = ROOT / "project.godot"


def test_structural_runtime_is_bounded_and_server_authoritative():
    source = RUNTIME.read_text()
    assert "MAX_REGISTERED_VEHICLES := 128" in source
    assert "MAX_PARTS_PER_VEHICLE := 24" in source
    assert "if not NetSession.is_server" in source
    assert "apply_structural_damage" in source


def test_supported_parts_and_damage_validation_exist():
    source = RUNTIME.read_text()
    for part in ["hood", "door_fl", "door_fr", "door_rl", "door_rr", "trunk", "windshield", "headlight_fl", "headlight_fr"]:
        assert f'"{part}"' in source
    assert "MAX_DAMAGE_PER_HIT := 60.0" in source
    assert "not is_finite(damage)" in source


def test_visual_deformation_and_glass_break_hooks_exist():
    source = RUNTIME.read_text()
    assert "base_transform.basis.scaled" in source
    assert 'part_id.begins_with("door_")' in source
    assert "GLASS_BREAK_THRESHOLD := 35.0" in source
    assert 'var broken_id := part_id + "_broken"' in source


def test_client_replication_is_sequenced_and_validated():
    source = RUNTIME.read_text()
    assert '_rpc_sync_structural_part.rpc(vehicle_id, part_id, next_health, _event_sequence)' in source
    assert "sequence <= _last_remote_sequence" in source
    assert "health < MIN_HEALTH or health > MAX_HEALTH" in source


def test_structural_damage_autoload_registered():
    assert 'VehicleStructuralDamage="*res://systems/network/vehicle_structural_damage_runtime.gd"' in PROJECT.read_text()
