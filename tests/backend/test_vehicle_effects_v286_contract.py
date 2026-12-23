from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "systems/network/vehicle_network_replication.gd"


def source() -> str:
    return SCRIPT.read_text(encoding="utf-8")


def test_explosion_presentation_is_server_originated_and_reliable() -> None:
    text = source()
    assert 'func _create_explosion_event(vehicle_id: String, world_position: Vector3)' in text
    assert '_rpc_vehicle_explosion.rpc(event)' in text
    assert '@rpc("authority", "reliable", "call_remote")\nfunc _rpc_vehicle_explosion' in text
    assert 'vehicle_explosion_presented.emit(event_id, vehicle_id, position, radius, intensity)' in text


def test_explosion_events_are_validated_and_deduplicated() -> None:
    text = source()
    assert 'if _processed_explosion_events.has(event_id):' in text
    assert 'radius > MAX_EXPLOSION_RADIUS' in text
    assert 'intensity > 1.0' in text
    assert '_processed_explosion_events.size() > 2048' in text


def test_fuel_damage_causes_authoritative_leak_and_consumption() -> None:
    text = source()
    assert 'data.fuel_tank_integrity = maxf(0.0' in text
    assert 'data.fuel_leak_rate = minf(MAX_FUEL_LEAK_RATE' in text
    assert 'func _tick_vehicle_fuel(vehicle_id: String, delta: float)' in text
    assert 'previous_fuel - (consumption + leak_rate * delta)' in text
    assert 'data.immobilized = true' in text


def test_fuel_state_is_in_vehicle_replication_packet() -> None:
    text = source()
    assert '"fuel_level": float(data.get("fuel_level", DEFAULT_FUEL_CAPACITY))' in text
    assert '"fuel_leak_rate": float(data.get("fuel_leak_rate", 0.0))' in text
    assert 'replica.fuel_level = clampf' in text
    assert 'replica.fuel_leak_rate = clampf' in text


def test_explosion_event_is_tied_to_server_confirmed_wreck_finalization() -> None:
    text = source()
    assert 'func finalize_vehicle_destruction(vehicle_id: String) -> bool:' in text
    assert '_create_explosion_event(vehicle_id, source.global_position)' in text
