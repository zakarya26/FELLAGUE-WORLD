from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
API = ROOT / "systems/network/vehicle_garage_api.gd"
PROJECT = ROOT / "project.godot"
LOBBY = ROOT / "systems/ui/lobby.gd"


def test_authenticated_vehicle_inventory_api_client_is_autoloaded():
    source = API.read_text()
    assert '"/v1/vehicles"' in source
    assert '"Authorization: Bearer " + AuthClient.access_token' in source
    assert "signal inventory_loaded" in source
    assert "func request_inventory" in source
    assert 'VehicleGarageAPI="*res://systems/network/vehicle_garage_api.gd"' in PROJECT.read_text()


def test_cosmetics_are_saved_to_account_api_and_lobby_receives_results():
    source = API.read_text()
    lobby = LOBBY.read_text()
    assert '"/v1/vehicles/cosmetics"' in source
    assert "func save_cosmetics" in source
    assert "signal cosmetics_saved" in source
    assert "VehicleGarageAPI.request_inventory()" in lobby
    assert "VehicleGarageAPI.save_cosmetics(vehicle_id, paint_id, rim_id, decal_id)" in lobby
    assert "_on_garage_inventory_loaded" in lobby
    assert "_on_garage_cosmetics_saved" in lobby
