from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "systems/network/vehicle_terrain_effects_runtime.gd"
PROJECT = ROOT / "project.godot"


def test_server_authority_and_bounded_track_pool():
    source = RUNTIME.read_text()
    assert "if not NetSession.is_server" in source
    assert "MAX_TRACK_SEGMENTS := 256" in source
    assert "while _track_nodes.size()" not in source  # bounded by oldest-node eviction
    assert "_track_nodes.pop_front()" in source


def test_tracks_only_render_on_soft_surfaces_and_validate_segments():
    source = RUNTIME.read_text()
    assert 'surface not in ["snow", "mud"]' in source
    assert "_valid_track_segment(from_position, to_position)" in source
    assert "TRACK_MAX_DISTANCE := 4.0" in source


def test_rut_metadata_is_bounded_and_surface_specific():
    source = RUNTIME.read_text()
    assert "MAX_RUT_CELLS := 512" in source
    assert "depth_cap := 0.055 if surface == \"snow\" else 0.035" in source
    assert "get_rut_metadata_near" in source


def test_rollover_landing_and_safe_recovery_hooks_exist():
    source = RUNTIME.read_text()
    assert "vehicle_landing_impact" in source
    assert "vehicle_rollover_changed" in source
    assert "RECOVERY_MAX_SPEED := 1.5" in source
    assert "vehicle.angular_velocity = Vector3.ZERO" in source


def test_runtime_is_registered_as_autoload():
    assert 'VehicleTerrainEffects="*res://systems/network/vehicle_terrain_effects_runtime.gd"' in PROJECT.read_text()
