from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "systems/network/vehicle_garage_runtime.gd"
PANEL = ROOT / "systems/ui/vehicle_garage_panel.gd"
PANEL_SCENE = ROOT / "scenes/main/vehicle_garage_panel.tscn"
LOBBY = ROOT / "systems/ui/lobby.gd"


def test_customization_persistence_is_server_owned_and_validated():
    source = RUNTIME.read_text()
    assert 'PROFILE_STORE_PATH := "user://vehicle_garage_profiles.cfg"' in source
    assert "func _persist_profile_customization" in source
    assert "if not NetSession.is_server" in source
    assert 'str(_vehicle_owners[vehicle_id]) != account_id' in source
    assert 'not PAINTS.has(paint_id)' in source
    assert '_persist_profile_customization(account_id, vehicle_id, customization)' in source


def test_saved_cosmetics_restore_only_after_trusted_owner_assignment():
    source = RUNTIME.read_text()
    assert "func set_vehicle_owner" in source
    assert "_load_profile_customization(account_id, vehicle_id)" in source
    assert "_apply_visuals(state, saved)" in source
    assert "func _profile_section" in source
    assert "account_id.sha256_text()" in source


def test_garage_panel_uses_inventory_ids_and_whitelisted_cosmetics():
    source = PANEL.read_text()
    assert "func set_owned_vehicles" in source
    assert "signal inventory_requested" in source
    assert "signal customization_submitted" in source
    assert "PAINT_IDS" in source and "RIM_IDS" in source and "DECAL_IDS" in source
    assert "_owned_vehicle_ids.has(vehicle_id)" in source
    assert PANEL_SCENE.exists()


def test_lobby_exposes_garage_without_faking_inventory_or_ownership():
    source = LOBBY.read_text()
    assert 'GARAGE_PANEL: PackedScene = preload("res://scenes/main/vehicle_garage_panel.tscn")' in source
    assert 'garage.pressed.connect' in source
    assert '_on_garage_inventory_requested' in source
    assert 'VehicleGarageAPI.request_inventory()' in source
    assert 'VehicleGarageRuntime.request_customization' in source
    assert 'VehicleGarageAPI.save_cosmetics' in source
