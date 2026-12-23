import pytest

from backend.combat.destructible_environment import DestructibleEnvironment
from backend.combat.environment_explosions import EnvironmentExplosionService, ExplosionError


def make_service():
    env = DestructibleEnvironment()
    env.register_object("crate-near", "wood")
    env.register_object("window", "glass")
    env.register_object("wall", "concrete")
    return env, EnvironmentExplosionService(env)


def blast(service, **overrides):
    args = dict(
        explosion_id="grenade-01", base_damage=400, radius=20,
        targets=[
            {"object_id": "crate-near", "distance": 2, "cover_factor": 1.0},
            {"object_id": "window", "distance": 5, "cover_factor": 1.0},
            {"object_id": "wall", "distance": 10, "cover_factor": 0.5},
        ], server_confirmed=True, server_physics_confirmed=True,
    )
    args.update(overrides)
    return service.apply_explosion(**args)


def test_blast_uses_distance_falloff_and_material_resistance():
    env, service = make_service()
    result = blast(service)
    amounts = {row["object_id"]: row["damage_applied"] for row in result["impacts"]}
    assert amounts["crate-near"] > amounts["wall"]
    assert amounts["crate-near"] > amounts["window"]
    assert env.get_object("crate-near")["durability"] < 180


def test_cover_blocks_environment_blast_damage():
    env, service = make_service()
    result = blast(service, targets=[{"object_id": "crate-near", "distance": 1, "cover_factor": 0}])
    assert result["impacts"][0]["damage_applied"] == 0
    assert env.get_object("crate-near")["durability"] == 180


def test_outside_radius_is_not_damaged():
    env, service = make_service()
    result = blast(service, targets=[{"object_id": "crate-near", "distance": 20}])
    assert result["impacts"][0]["out_of_effect"] is True
    assert env.get_object("crate-near")["durability"] == 180


def test_explosion_requires_server_and_physics_confirmation():
    _, service = make_service()
    with pytest.raises(ExplosionError, match="explosion_not_server_confirmed"):
        blast(service, server_confirmed=False)
    with pytest.raises(ExplosionError, match="explosion_not_server_confirmed"):
        blast(service, server_physics_confirmed=False)


def test_explosion_idempotency_prevents_double_damage():
    env, service = make_service()
    first = blast(service)
    before = env.get_object("crate-near")
    second = blast(service)
    assert second["duplicate"] is True
    assert second["impacts"] == first["impacts"]
    assert env.get_object("crate-near") == before


def test_invalid_targets_rejected_before_any_mutation():
    env, service = make_service()
    with pytest.raises(ExplosionError, match="invalid_target_distance"):
        blast(service, targets=[
            {"object_id": "crate-near", "distance": 1},
            {"object_id": "window", "distance": float("nan")},
        ])
    assert env.get_object("crate-near")["durability"] == 180


@pytest.mark.parametrize("radius", [0, -1, 251, float("inf"), float("nan")])
def test_invalid_radius_rejected(radius):
    _, service = make_service()
    with pytest.raises(ExplosionError, match="invalid_radius"):
        blast(service, radius=radius)


def test_duplicate_target_rejected():
    _, service = make_service()
    with pytest.raises(ExplosionError, match="invalid_or_duplicate_target"):
        blast(service, targets=[
            {"object_id": "crate-near", "distance": 1},
            {"object_id": "crate-near", "distance": 2},
        ])
