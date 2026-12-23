import importlib.util
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).parents[2]
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
clans = load("clans_for_wars", ROOT / "backend/fleet/clan_service.py")
wars = load("clan_wars", ROOT / "backend/fleet/clan_wars.py")

class ClanWarsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.db = Path(self.tmp.name) / "game.sqlite3"
        self.clans = clans.ClanService(self.db); self.secret = b"S" * 32
        self.wars = wars.ClanWarsService(self.db, self.secret)
        self.a = "account_leader_01"; self.b = "account_leader_02"; self.member = "account_member_01"
        self.ca = self.clans.create_clan(self.a, "Northern Wolves", "NW", 100)[1]["clan_id"]
        self.cb = self.clans.create_clan(self.b, "Desert Falcons", "DF", 100)[1]["clan_id"]
    def tearDown(self): self.tmp.cleanup()
    def challenge(self): return self.wars.create_challenge(self.a, self.ca, self.cb, 200)[1]["war_id"]
    def accept(self, war): return self.wars.accept_challenge(self.b, war, 201)
    def test_leader_only_challenge_and_acceptance(self):
        war = self.challenge(); self.assertEqual(self.wars.accept_challenge(self.member, war)[0], 403); self.assertEqual(self.accept(war)[0], 200)
    def test_non_leader_cannot_challenge(self): self.assertEqual(self.wars.create_challenge(self.member, self.ca, self.cb)[0], 403)
    def test_self_challenge_rejected(self): self.assertEqual(self.wars.create_challenge(self.a, self.ca, self.ca)[0], 400)
    def test_duplicate_active_pair_rejected(self):
        self.challenge(); self.assertEqual(self.wars.create_challenge(self.a, self.ca, self.cb)[0], 409)
    def test_unaccepted_war_cannot_receive_result(self):
        war = self.challenge(); p = {"match_id":"match_000001","war_id":war,"challenger_score":5,"opponent_score":2,"played_at":300}
        self.assertEqual(self.wars.record_match_result(p, wars.sign_match_result(p,self.secret))[0], 409)
    def test_signed_result_updates_global_standings_once(self):
        war=self.challenge(); self.accept(war); p={"match_id":"match_000001","war_id":war,"challenger_score":5,"opponent_score":2,"played_at":300}; sig=wars.sign_match_result(p,self.secret)
        self.assertEqual(self.wars.record_match_result(p,sig)[0],201); self.assertEqual(self.wars.record_match_result(p,sig)[0],409)
        entries=self.wars.leaderboard()[1]["entries"]; self.assertEqual(entries[0]["clan_id"],self.ca); self.assertEqual(entries[0]["points"],3)
    def test_invalid_signature_rejected(self):
        war=self.challenge(); self.accept(war); p={"match_id":"match_000001","war_id":war,"challenger_score":1,"opponent_score":1,"played_at":300}
        self.assertEqual(self.wars.record_match_result(p,"0"*64)[0],403)
    def test_draw_awards_one_point_each(self):
        war=self.challenge(); self.accept(war); p={"match_id":"match_000002","war_id":war,"challenger_score":2,"opponent_score":2,"played_at":300}
        self.wars.record_match_result(p,wars.sign_match_result(p,self.secret)); self.assertEqual([x["points"] for x in self.wars.leaderboard()[1]["entries"]],[1,1])
    def test_result_payload_validation(self): self.assertEqual(self.wars.record_match_result({},"x")[0],400)
    def test_leader_can_cancel_pending_war(self):
        war=self.challenge(); self.assertEqual(self.wars.cancel_challenge(self.a,war)[0],200)
    def test_cannot_complete_empty_war(self):
        war=self.challenge(); self.accept(war); self.assertEqual(self.wars.complete_war(self.a,war)[0],409)
    def test_complete_after_authoritative_result(self):
        war=self.challenge(); self.accept(war); p={"match_id":"match_000003","war_id":war,"challenger_score":0,"opponent_score":1,"played_at":300}; self.wars.record_match_result(p,wars.sign_match_result(p,self.secret)); self.assertEqual(self.wars.complete_war(self.a,war)[0],200)
    def test_bad_secret_rejected(self):
        with self.assertRaises(ValueError): wars.ClanWarsService(self.db,b"short")

if __name__ == "__main__": unittest.main()
