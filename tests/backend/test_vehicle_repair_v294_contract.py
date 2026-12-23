from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "systems/network/vehicle_repair_runtime.gd"
STRUCTURAL = ROOT / "systems/network/vehicle_structural_damage_runtime.gd"
PROJECT = ROOT / "project.godot"


def test_repair_runtime_is_registered_and_bounded():
    source = RUNTIME.read_text()
    assert "MAX_VEHICLES := 128" in source
    assert "MAX_PLAYERS := 256" in source
    assert "MAX_STATIONS := 64" in source
    assert 'VehicleRepairRuntime="*res://systems/network/vehicle_repair_runtime.gd"' in PROJECT.read_text()


def test_repair_is_server_authoritative_and_uses_server_inventory():
    source = RUNTIME.read_text()
    assert 'if not NetSession.is_server' in source
    assert "set_player_repair_kit_count" in source
    assert '_repair_kit_counts.get(player_id, 0)' in source
    assert "has_repair_kit" not in source


def test_field_and_station_repairs_have_distinct_limits():
    source = RUNTIME.read_text()
    assert "FIELD_REPAIR_CAP := 25.0" in source
    assert "MAX_REPAIR_PER_ACTION := 100.0" in source
    assert "STATION_REPAIR_RANGE := 8.0" in source
    assert "repair_kit_required" in source


def test_repairs_require_stationary_vehicle_and_player_proximity():
    source = RUNTIME.read_text()
    assert "MAX_REPAIR_SPEED := 0.75" in source
    assert "vehicle_must_be_stationary" in source
    assert "player_too_far" in source


def test_combat_lock_and_wreck_recovery_rules_exist():
    source = RUNTIME.read_text()
    assert "COMBAT_LOCK_MS := 12000" in source
    assert "vehicle_in_combat" in source
    assert "wreck_requires_recovery_station" in source


def test_structural_parts_repair_through_authoritative_damage_runtime():
    source = RUNTIME.read_text()
    structural = STRUCTURAL.read_text()
    assert "VehicleStructuralDamage.restore_structural_part" in source
    assert "func restore_structural_part" in structural
    assert "_rpc_sync_structural_part.rpc" in structural


def test_component_repairs_are_revisioned_and_replicated():
    source = RUNTIME.read_text()
    assert "_rpc_sync_component_repair.rpc" in source
    assert "global_revision <= _last_remote_revision" in source
    assert "vehicle_revision <= int(state.get(\"revision\", 0))" in source
