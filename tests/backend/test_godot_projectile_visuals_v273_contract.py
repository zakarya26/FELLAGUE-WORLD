from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "systems/combat/projectile_visuals/projectile_visuals.gd"


def test_visual_effect_api_and_client_only_contract():
    text = SCRIPT.read_text(encoding="utf-8")
    for token in (
        "class_name ProjectileVisuals",
        "func spawn_tracer(",
        "func spawn_muzzle_flash(",
        "func spawn_impact(",
        "func clear_effects(",
        "func active_effect_count(",
        "max_active_effects",
    ):
        assert token in text
    assert "apply_damage" not in text
    assert "set_ammo" not in text.lower()
    assert "apply_damage" not in text.lower()


def test_visual_effects_are_bounded_and_expire():
    text = SCRIPT.read_text(encoding="utf-8")
    assert "_effects.size() > max_active_effects" in text
    assert "entry[\"remaining\"] = float(entry[\"remaining\"]) - delta" in text
    assert "node.queue_free()" in text


def test_inputs_reject_invalid_vectors():
    text = SCRIPT.read_text(encoding="utf-8")
    assert "_valid_vector(start)" in text
    assert "_valid_vector(finish)" in text
    assert "_valid_vector(origin)" in text
    assert "_valid_vector(point)" in text
    assert "_valid_vector(normal)" in text
