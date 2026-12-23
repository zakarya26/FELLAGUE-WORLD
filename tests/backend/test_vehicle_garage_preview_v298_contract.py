from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PREVIEW = ROOT / "systems/ui/vehicle_garage_preview_3d.gd"
PANEL = ROOT / "systems/ui/vehicle_garage_panel.gd"


def test_garage_has_a_real_3d_viewport_and_procedural_concept_model():
    source = PREVIEW.read_text()
    assert "extends SubViewportContainer" in source
    assert "SubViewport.new()" in source
    assert "Camera3D.new()" in source
    assert "DirectionalLight3D.new()" in source
    assert "func _create_concept_vehicle()" in source
    assert "func _add_wheel" in source


def test_preview_supports_touch_rotation_and_account_cosmetics():
    source = PREVIEW.read_text()
    assert "InputEventScreenDrag" in source
    assert "InputEventMouseMotion" in source
    assert "func set_vehicle_appearance" in source
    assert "PAINT_COLORS" in source
    assert "RIM_COLORS" in source
    assert "decal_id" in source


def test_garage_panel_updates_preview_from_selected_owned_vehicle():
    source = PANEL.read_text()
    assert "FellagueVehicleGaragePreview3D.new()" in source
    assert "_preview.set_vehicle_appearance" in source
    assert "_on_appearance_changed" in source
    assert "المجسمات الرسمية" in source
