import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

class GodotGameplayReplicationContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.script = (ROOT / "systems/network/gameplay_replication.gd").read_text()
        cls.project = (ROOT / "project.godot").read_text()
        cls.session = (ROOT / "systems/network/network_session.gd").read_text()

    def test_autoload_registered(self):
        self.assertIn('GameplayReplication="*res://systems/network/gameplay_replication.gd"', self.project)

    def test_consumes_authoritative_state_signal(self):
        self.assertIn('NetSession.remote_snapshot_received.connect(_on_remote_snapshot_received)', self.script)

    def test_submits_through_existing_server_validated_api(self):
        self.assertIn('NetSession.submit_local_state(position, yaw, pitch, alive, aiming, stance)', self.script)
        self.assertIn('MAX_AUTH_MOVE_SPEED', self.session)
        self.assertIn('func _rpc_submit_state', self.session)

    def test_interpolation_is_bounded(self):
        self.assertIn('BASE_INTERPOLATION_DELAY := 0.085', self.script)
        self.assertIn('MAX_INTERPOLATION_DELAY := 0.20', self.script)
        self.assertIn('MIN_INTERPOLATION_DELAY := 0.075', self.script)
        self.assertIn('NetSession.network_jitter_ms', self.script)
        self.assertIn('MAX_EXTRAPOLATION := 0.045', self.script)
        self.assertIn('MAX_SNAPSHOTS_PER_PEER := 8', self.script)
        self.assertIn('MAX_BUFFERED_PEERS := 64', self.script)

    def test_bounded_velocity_extrapolation_and_teleport_reset(self):
        self.assertIn('MAX_EXTRAPOLATION_SPEED := 14.0', self.script)
        self.assertIn('MAX_EXTRAPOLATION := 0.045', self.script)
        self.assertIn('TELEPORT_RESET_DISTANCE := 35.0', self.script)
        self.assertIn('_last_velocity[peer_id] = displacement / maxf(elapsed, 0.001)', self.script)

    def test_game_uses_interpolated_remote_pose_for_rendering(self):
        game = (ROOT / 'scripts/core/game.gd').read_text()
        self.assertIn('GameplayReplication.remote_pose_updated.connect(_on_remote_pose_updated)', game)
        self.assertIn('func _on_remote_pose_updated', game)
        self.assertNotIn('remote.body.global_position = state["position"]', game)

    def test_buffer_removes_disconnected_peers(self):
        self.assertIn('if not active_peer_ids.has(int(buffered_id))', self.script)
        self.assertIn('_last_velocity.erase(buffered_id)', self.script)

    def test_no_client_side_damage_authority(self):
        self.assertIn('never decides hits,', self.script)
        self.assertIn('health, inventory, damage, or match results.', self.script)
        self.assertIn('func request_authoritative_shot', self.session)

    def test_uses_server_state_stream_not_client_supplied_remote_state(self):
        self.assertIn('@rpc("authority", "unreliable", "call_remote")', self.session)
        self.assertIn('_rpc_receive_states.rpc(packet, _server_snapshot_sequence, server_time_ms)', self.session)

if __name__ == '__main__':
    unittest.main()
