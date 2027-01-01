import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class GodotCharacterAnimationHitboxSyncV3082ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.session = (ROOT / "systems/network/network_session.gd").read_text()
        cls.replication = (ROOT / "systems/network/gameplay_replication.gd").read_text()
        cls.actor = (ROOT / "systems/character/player/actor.gd").read_text()
        cls.game = (ROOT / "scripts/core/game.gd").read_text()

    def test_server_history_records_animation_and_hitbox_pose_fields(self):
        history = self.session[self.session.index("func _record_server_position_sample"):self.session.index("func _historical_player_state")]
        for field in ("aiming", "horizontal_speed", "vertical_speed", "locomotion_state", "hitbox_height_scale"):
            self.assertIn(f'"{field}"', history)

    def test_stance_transition_is_server_derived_and_blended(self):
        self.assertIn("const STANCE_HITBOX_TRANSITION_SECONDS := 0.18", self.session)
        self.assertIn("var transition_alpha := clampf((now - transition_started) / STANCE_HITBOX_TRANSITION_SECONDS", self.session)
        self.assertIn('state["hitbox_height_scale"] = hitbox_height_scale', self.session)

    def test_invalid_stance_is_rejected_instead_of_clamped_to_another_pose(self):
        submit = self.session[self.session.index("func _rpc_submit_state"):self.session.index("## Projectile trajectory")]
        self.assertIn("stance < 0 or stance > 2", submit)

    def test_hit_validation_uses_historical_interpolated_posture(self):
        self.assertIn('float(historical_target.get("hitbox_height_scale", -1.0))', self.session)
        self.assertIn("clampf(historical_height_scale, 0.40, 1.05)", self.session)

    def test_server_snapshot_contains_only_coarse_authoritative_animation_state(self):
        self.assertIn('int(state.get("stance", 0)), bool(state.get("aiming", false)), int(state.get("locomotion_state", 0))', self.session)
        self.assertIn('"horizontal_speed": clampf(float(values[10])', self.session)
        self.assertIn('"vertical_speed": clampf(float(values[11])', self.session)
        self.assertNotIn("animation_clip", self.session)

    def test_client_interpolates_animation_state_and_emits_signal(self):
        self.assertIn("signal remote_animation_state_updated", self.replication)
        self.assertIn('"stance": int(a.stance) if weight < 0.5 else int(b.stance)', self.replication)
        self.assertIn('"horizontal_speed": lerpf(float(a.horizontal_speed), float(b.horizontal_speed), weight)', self.replication)
        self.assertIn("remote_animation_state_updated.emit", self.replication)

    def test_remote_actor_uses_server_pose_without_accepting_clip_names(self):
        self.assertIn("func apply_network_animation_state", self.actor)
        self.assertIn("body.play_character_animation(clip, 0.12)", self.actor)
        self.assertNotIn("remote_animation_clip", self.actor)
        self.assertIn("GameplayReplication.remote_animation_state_updated.connect(_on_remote_animation_state_updated)", self.game)
        self.assertIn("remote.apply_network_animation_state", self.game)

    def test_retargeted_crouch_and_stop_clips_follow_remote_movement_state(self):
        method = self.actor[self.actor.index("func apply_network_animation_state"):self.actor.index("func _physics_process", self.actor.index("func apply_network_animation_state"))]
        self.assertIn('&"Pistol_Kneeling_Idle"', method)
        self.assertIn('&"Rifle_Run_To_Stop"', method)
        self.assertIn("_network_stop_until_msec", method)

    def test_remote_death_plays_the_retargeted_death_clip_instead_of_hiding_the_model(self):
        pose_handler = self.game[self.game.index("func _on_remote_pose_updated"):self.game.index("func _on_remote_animation_state_updated")]
        self.assertIn("remote.body.visible = true", pose_handler)
        self.assertIn('remote._one_shot(&"Standing_Death_Forward")', pose_handler)
        animation_method = self.actor[self.actor.index("func apply_network_animation_state"):self.actor.index("func _physics_process", self.actor.index("func apply_network_animation_state"))]
        self.assertIn("or not alive", animation_method)

    def test_remote_animation_uses_loadout_pose_and_does_not_restart_same_clip(self):
        self.assertIn('String(current_def().get("pose", "Rifle_"))', self.actor)
        self.assertIn('if clip != _network_animation_clip:', self.actor)
        self.assertIn('if wanted_weapon != "" and wanted_slot < 0 and Weapons.DEFS.has(wanted_weapon)', self.actor)
        self.assertIn('remote.apply_network_loadout(remote_loadout)', self.game)

    def test_animation_application_waits_for_character_rig_readiness(self):
        method = self.actor[self.actor.index("func apply_network_animation_state"):self.actor.index("func _physics_process", self.actor.index("func apply_network_animation_state"))]
        self.assertIn('body.animation_player == null', method)


if __name__ == "__main__":
    unittest.main()
