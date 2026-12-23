import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

replay = load("spectator_replay_for_broadcast", ROOT / "backend/fleet/spectator_replay.py")
broadcast = load("esports_broadcast", ROOT / "backend/fleet/esports_broadcast.py")
control_room = load("caster_control_room", ROOT / "backend/fleet/caster_control_room.py")
SECRET = b"broadcast-test-secret-0123456789-abcdef"
MATCH = "match_0001"


class EsportsBroadcastTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "broadcast.sqlite"
        self.matches = replay.SpectatorReplayService(self.db, SECRET, spectator_delay_seconds=30)
        self.matches.register_match(MATCH, created_at=100)
        self.service = broadcast.EsportsBroadcastService(self.db, SECRET, spectator_delay_seconds=30)

    def tearDown(self):
        self.tmp.cleanup()

    def publish(self, seq=0, stamp=110, kind="commentary", data=None):
        data = data or {"caster": "Caster", "language": "ar", "text": "مواجهة قوية"}
        payload = {"match_id": MATCH, "sequence": seq, "captured_at": stamp, "kind": kind, "data": data}
        return self.service.publish_event(payload, broadcast.sign_broadcast_payload(payload, SECRET))

    def test_signed_commentary_publish(self):
        self.assertEqual(self.publish()[0], 201)

    def test_bad_signature_rejected(self):
        payload = {"match_id": MATCH, "sequence": 0, "captured_at": 110, "kind": "commentary", "data": {"caster": "Caster", "language": "ar", "text": "hello"}}
        self.assertEqual(self.service.publish_event(payload, "0" * 64)[0], 403)

    def test_feed_obeys_server_delay(self):
        self.publish()
        self.assertEqual(self.service.get_public_feed(MATCH, now=139)[1]["events"], [])
        self.assertEqual(len(self.service.get_public_feed(MATCH, now=140)[1]["events"]), 1)

    def test_sequence_duplicate_and_gap_rejected(self):
        self.assertEqual(self.publish(seq=0)[0], 201)
        self.assertEqual(self.publish(seq=0)[0], 409)
        self.assertEqual(self.publish(seq=2)[0], 409)

    def test_timestamp_regression_rejected(self):
        self.assertEqual(self.publish(seq=0, stamp=120)[0], 201)
        self.assertEqual(self.publish(seq=1, stamp=119)[0], 409)

    def test_scoreboard_allowlist(self):
        data = {"teams": [{"team_id": "team_1", "team_name": "North", "score": 12, "players": [{"public_id": "player_1", "display_name": "Fella", "kills": 3, "assists": 1, "alive": True}]}]}
        self.assertEqual(self.publish(kind="scoreboard", data=data)[0], 201)

    def test_hidden_coordinates_are_rejected(self):
        data = {"caster": "Caster", "language": "en", "text": "Hello", "enemy_coordinates": [[12, 30]]}
        self.assertEqual(self.publish(kind="commentary", data=data)[0], 400)

    def test_unknown_kind_rejected(self):
        self.assertEqual(self.publish(kind="actor_snapshot", data={"actors": []})[0], 400)

    def test_non_live_match_rejects_writes(self):
        payload = {"match_id": MATCH, "completed_at": 120, "final_sequence": -1, "final_hash": "0" * 64}
        self.matches.finalize_match(payload, replay.sign_match_payload(payload, SECRET))
        self.assertEqual(self.publish()[0], 409)

    def test_event_before_match_start_rejected(self):
        self.assertEqual(self.publish(stamp=99)[0], 400)

    def test_chain_verifies(self):
        self.publish(seq=0)
        self.publish(seq=1, stamp=111)
        self.assertEqual(self.service.verify_chain(MATCH), (True, "ok"))

    def test_language_filter_keeps_non_commentary_events_and_advances_cursor(self):
        self.publish(seq=0, stamp=110, data={"caster": "Caster A", "language": "ar", "text": "مرحبا"})
        self.publish(seq=1, stamp=111, data={"caster": "Caster B", "language": "en", "text": "Hello"})
        self.publish(seq=2, stamp=112, kind="status", data={"label": "Final circle", "round": 4})
        code, feed = self.service.get_public_feed(MATCH, now=150, language="en", limit=2)
        self.assertEqual(code, 200)
        self.assertEqual([event["sequence"] for event in feed["events"]], [1])
        self.assertEqual(feed["next_sequence"], 1)
        code, next_feed = self.service.get_public_feed(MATCH, now=150, after_sequence=feed["next_sequence"], language="en")
        self.assertEqual(code, 200)
        self.assertEqual([event["kind"] for event in next_feed["events"]], ["status"])

    def test_invalid_language_filter_rejected(self):
        code, payload = self.service.get_public_feed(MATCH, now=150, language="de")
        self.assertEqual(code, 400)
        self.assertEqual(payload["error"], "unsupported_broadcast_language")

    def test_all_language_feed_preserves_all_commentators(self):
        self.publish(seq=0, stamp=110, data={"caster": "Arabic", "language": "ar", "text": "مرحبا"})
        self.publish(seq=1, stamp=111, data={"caster": "English", "language": "en", "text": "Hello"})
        code, feed = self.service.get_public_feed(MATCH, now=150)
        self.assertEqual(code, 200)
        self.assertEqual([event["data"]["caster"] for event in feed["events"]], ["Arabic", "English"])


    def test_control_room_disables_commentary_at_publish_boundary(self):
        controls = control_room.CasterControlRoomService(Path(self.tmp.name) / "control.sqlite")
        self.assertEqual(controls.apply_control(MATCH, "producer_1", "producer",
                         "set_commentary_enabled", False, now=105)[0], 200)
        guarded = broadcast.EsportsBroadcastService(self.db, SECRET, 30, control_room_service=controls)
        payload = {"match_id": MATCH, "sequence": 0, "captured_at": 110, "kind": "commentary",
                   "data": {"caster": "Caster", "language": "ar", "text": "مواجهة قوية"}}
        sig = broadcast.sign_broadcast_payload(payload, SECRET)
        self.assertEqual(guarded.publish_event(payload, sig),
                         (409, {"error": "commentary_disabled_by_control_room"}))

    def test_control_room_disables_highlights_but_keeps_scoreboard(self):
        controls = control_room.CasterControlRoomService(Path(self.tmp.name) / "control.sqlite")
        controls.apply_control(MATCH, "producer_1", "producer", "set_highlights_enabled", False, now=105)
        guarded = broadcast.EsportsBroadcastService(self.db, SECRET, 30, control_room_service=controls)
        highlight = {"match_id": MATCH, "sequence": 0, "captured_at": 110, "kind": "highlight",
                     "data": {"label": "Great play", "team_name": "North", "public_actor_id": "player_1"}}
        self.assertEqual(guarded.publish_event(highlight, broadcast.sign_broadcast_payload(highlight, SECRET))[0], 409)
        scoreboard = {"match_id": MATCH, "sequence": 0, "captured_at": 110, "kind": "scoreboard",
                      "data": {"teams": [{"team_id": "team_1", "team_name": "North", "score": 1, "players": []}]}}
        self.assertEqual(guarded.publish_event(scoreboard, broadcast.sign_broadcast_payload(scoreboard, SECRET))[0], 201)

    def test_broadcast_health_reports_empty_chain(self):
        code, health = self.service.get_broadcast_health(MATCH)
        self.assertEqual(code, 200)
        self.assertTrue(health["chain_valid"])
        self.assertEqual(health["chain_status"], "empty")
        self.assertEqual(health["event_count"], 0)
        self.assertEqual(health["last_sequence"], -1)

    def test_broadcast_health_reports_event_counts_and_head(self):
        self.publish(seq=0, stamp=110)
        self.publish(seq=1, stamp=111, kind="status", data={"label": "Round 2", "round": 2})
        code, health = self.service.get_broadcast_health(MATCH)
        self.assertEqual(code, 200)
        self.assertTrue(health["chain_valid"])
        self.assertEqual(health["event_count"], 2)
        self.assertEqual(health["event_counts"], {"commentary": 1, "status": 1})
        self.assertEqual(health["last_sequence"], 1)
        self.assertEqual(health["latest_event"], {"sequence": 1, "captured_at": 111})

    def test_broadcast_health_rejects_unknown_match(self):
        self.assertEqual(self.service.get_broadcast_health("missing_01")[0], 404)

    def test_broadcast_health_rejects_invalid_match_id(self):
        self.assertEqual(self.service.get_broadcast_health("bad")[0], 400)

    def test_completed_feed_releases_without_live_delay(self):
        self.publish(stamp=110)
        payload = {"match_id": MATCH, "completed_at": 120, "final_sequence": -1, "final_hash": "0" * 64}
        self.matches.finalize_match(payload, replay.sign_match_payload(payload, SECRET))
        code, feed = self.service.get_public_feed(MATCH, now=120)
        self.assertEqual(code, 200)
        self.assertEqual(feed["delay_seconds"], 0)
        self.assertEqual(len(feed["events"]), 1)


if __name__ == "__main__":
    unittest.main()
