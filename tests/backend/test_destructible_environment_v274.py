import pytest

from backend.combat.destructible_environment import DestructibleEnvironment, ImpactError


def setup_env(material="wood"):
    env = DestructibleEnvironment()
    env.register_object("crate-01", material)
    return env


def test_only_server_confirmed_impacts_mutate_environment():
    env = setup_env()
    with pytest.raises(ImpactError, match="impact_not_server_confirmed"):
        env.apply_impact(event_id="shot-1", object_id="crate-01", weapon_damage=50, server_confirmed=False)
    assert env.get_object("crate-01")["durability"] == 180


def test_material_profiles_produce_different_damage():
    glass, concrete = setup_env("glass"), setup_env("concrete")
    g = glass.apply_impact(event_id="g1", object_id="crate-01", weapon_damage=40, penetration_power=10, server_confirmed=True)
    c = concrete.apply_impact(event_id="c1", object_id="crate-01", weapon_damage=40, penetration_power=10, server_confirmed=True)
    assert g["damage_applied"] > c["damage_applied"]


def test_duplicate_shot_event_is_idempotent():
    env = setup_env()
    first = env.apply_impact(event_id="shot-42", object_id="crate-01", weapon_damage=60, server_confirmed=True)
    second = env.apply_impact(event_id="shot-42", object_id="crate-01", weapon_damage=60, server_confirmed=True)
    assert first["damage_applied"] == second["damage_applied"]
    assert second["duplicate"] is True
    assert env.get_object("crate-01")["revision"] == 1


def test_stale_revision_is_rejected():
    env = setup_env()
    env.apply_impact(event_id="shot-1", object_id="crate-01", weapon_damage=10, server_confirmed=True)
    with pytest.raises(ImpactError, match="stale_object_revision"):
        env.apply_impact(event_id="shot-2", object_id="crate-01", weapon_damage=10, server_confirmed=True, expected_revision=0)


def test_destruction_occurs_at_zero_durability():
    env = setup_env("glass")
    result = env.apply_impact(event_id="shot-break", object_id="crate-01", weapon_damage=500, penetration_power=100, server_confirmed=True)
    assert result["destroyed"] is True
    assert result["durability_after"] == 0


def test_reinforced_concrete_is_indestructible():
    env = setup_env("reinforced_concrete")
    result = env.apply_impact(event_id="shot-wall", object_id="crate-01", weapon_damage=500, penetration_power=100, server_confirmed=True)
    assert result["damage_applied"] == 0
    assert result["destroyed"] is False


@pytest.mark.parametrize("damage", [0, -1, 501, float("nan"), float("inf")])
def test_invalid_damage_is_rejected(damage):
    env = setup_env()
    with pytest.raises(ImpactError, match="invalid_weapon_damage"):
        env.apply_impact(event_id="bad", object_id="crate-01", weapon_damage=damage, server_confirmed=True)


def test_snapshot_round_trip_preserves_state_and_idempotency():
    env = setup_env()
    env.apply_impact(event_id="shot-1", object_id="crate-01", weapon_damage=25, server_confirmed=True)
    restored = DestructibleEnvironment.from_snapshot(env.snapshot())
    duplicate = restored.apply_impact(event_id="shot-1", object_id="crate-01", weapon_damage=25, server_confirmed=True)
    assert duplicate["duplicate"] is True
    assert restored.get_object("crate-01") == env.get_object("crate-01")


def test_snapshot_rejects_inconsistent_or_unsupported_state():
    with pytest.raises(ImpactError, match="unsupported_snapshot"):
        DestructibleEnvironment.from_snapshot({"version": 99, "objects": [], "processed_events": []})
    with pytest.raises(ImpactError):
        DestructibleEnvironment.from_snapshot({"version": 1, "objects": [{"object_id": "x", "material": "wood", "durability": 0, "revision": 0, "destroyed": False}], "processed_events": []})


def test_surface_visual_presets_are_presentation_only():
    from pathlib import Path
    script = Path(__file__).resolve().parents[2] / "systems/combat/environment/surface_impact_visuals.gd"
    text = script.read_text(encoding="utf-8")
    for surface in ("glass", "wood", "ice", "metal", "concrete", "reinforced_concrete"):
        assert f'"{surface}"' in text
    assert "apply_damage" not in text.lower()
