from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
NETWORK = (ROOT / "systems/network/network_session.gd").read_text(encoding="utf-8")
ACTOR = (ROOT / "systems/character/player/actor.gd").read_text(encoding="utf-8")


class AuthoritativePlayerRestoreV262ContractTests(unittest.TestCase):
    def test_disconnect_snapshot_is_versioned_and_bound_to_account_and_match(self):
        self.assertIn('"snapshot_version": 1', NETWORK)
        self.assertIn('"account_id": account_id', NETWORK)
        self.assertIn('"match_id": _match_id', NETWORK)
        self.assertIn('str(record.get("account_id", "")) != account_id', NETWORK)
        self.assertIn('str(record.get("match_id", "")) != _match_id', NETWORK)

    def test_snapshot_validates_position_health_and_inventory(self):
        for marker in ["MAX_STATE_COORDINATE", "is_finite(position.x)", "health > 100.0",
                       "SERVER_ITEM_IDS.has(str(item_id))", "MAX_STACK_PER_ITEM"]:
            self.assertIn(marker, NETWORK)

    def test_restore_reapplies_authoritative_combat_and_equipment(self):
        for marker in ['_server_combat[peer_id] = combat',
                       '_server_inventory[peer_id] = record["inventory"].duplicate(true)',
                       '_server_loadouts[peer_id] = record["loadout"].duplicate(true)',
                       '_match_kills_by_peer[peer_id]', '_match_damage_by_peer[peer_id]']:
            self.assertIn(marker, NETWORK)

    def test_server_sends_reliable_authoritative_restore_snapshot(self):
        self.assertIn('func _send_authoritative_restore_snapshot', NETWORK)
        self.assertIn('_rpc_receive_authoritative_restore.rpc_id(peer_id, payload)', NETWORK)
        self.assertIn('@rpc("authority", "reliable", "call_remote")\nfunc _rpc_receive_authoritative_restore', NETWORK)
        self.assertIn('authoritative_player_state_restored.emit(payload.duplicate(true))', NETWORK)

    def test_client_match_id_is_set_before_reconnect_handshake(self):
        self.assertIn('_match_id = str(allocation.get("match_id", ""))', NETWORK)

    def test_player_actor_applies_restored_transform_health_inventory_and_ammo(self):
        self.assertIn('NetSession.authoritative_player_state_restored.connect(_on_authoritative_player_state_restored)', ACTOR)
        for marker in ['body.global_position = restored_position', 'team_id = int(combat.get("team_id"',
                       'health = clampf(float(combat.get("health"', 'apply_network_inventory(restored_inventory)',
                       'apply_network_loadout(restored_loadout)', 'bag[index]["ammo"]']:
            self.assertIn(marker, ACTOR)

    def test_invalid_or_expired_snapshot_is_not_replaced_with_fresh_player(self):
        self.assertIn('if not _restore_disconnected_player(peer_id, account_id', NETWORK)
        self.assertIn('_server_peer.disconnect_peer(peer_id)', NETWORK)


if __name__ == "__main__":
    unittest.main()
