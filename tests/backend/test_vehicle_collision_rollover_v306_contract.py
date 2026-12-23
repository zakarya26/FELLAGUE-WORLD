from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "systems/network/vehicle_network_replication.gd"


def test_collision_detection_is_server_authoritative_and_contact_gated():
    source = RUNTIME.read_text()
    detector = source.split("func _detect_vehicle_collision_and_rollover", 1)[1].split("func _publish_vehicle", 1)[0]
    assert "if not NetSession.is_server" in detector
    assert "has_contact" in detector
    assert "MIN_REPLICATED_IMPACT_SPEED" in detector
    assert "VEHICLE_COLLISION_COOLDOWN_MS" in detector
    assert "data.collision_event_id" in detector


def test_rollover_changes_are_sequenced_on_authoritative_state_transitions():
    source = RUNTIME.read_text()
    detector = source.split("func _detect_vehicle_collision_and_rollover", 1)[1].split("func _publish_vehicle", 1)[0]
    assert "flipped != was_flipped" in detector
    assert "data.rollover_sequence" in detector
    assert '"is_flipped":' in source


def test_collision_and_rollover_metadata_is_replicated_and_validated():
    source = RUNTIME.read_text()
    publish = source.split("func _publish_vehicle", 1)[1].split("func finalize_vehicle_destruction", 1)[0]
    validation = source.split("func _valid_vehicle_snapshot", 1)[1].split('@rpc("authority", "reliable", "call_remote")', 1)[0]
    assert '"collision_event_id":' in publish
    assert '"impact_strength":' in publish
    assert '"impact_normal":' in publish
    assert '"rollover_sequence":' in publish
    for field in ("collision_event_id", "impact_strength", "impact_normal", "rollover_sequence"):
        assert field in validation


def test_clients_emit_each_new_collision_and_rollover_event_once_by_sequence():
    source = RUNTIME.read_text()
    receive = source.split("func _rpc_receive_vehicle_snapshot", 1)[1].split("func _reconcile_local_driver", 1)[0]
    assert "incoming_collision_id > previous_collision_id" in receive
    assert "incoming_rollover_sequence > previous_rollover_sequence" in receive
    assert "vehicle_collision_replicated.emit" in receive
    assert "vehicle_rollover_state_changed.emit" in receive


def test_collision_presentation_does_not_grant_client_damage_authority():
    source = RUNTIME.read_text()
    assert "Client replicas never infer collision damage" in source
    assert "func apply_server_vehicle_damage" in source
    damage = source.split("func apply_server_vehicle_damage", 1)[1].split("@rpc", 1)[0]
    assert "not NetSession.is_server" in damage
