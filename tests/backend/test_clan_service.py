import importlib.util
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).parents[2] / "backend" / "fleet" / "clan_service.py"
spec = importlib.util.spec_from_file_location("fellague_clan_service", MODULE_PATH)
clans = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(clans)

class ClanServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = clans.ClanService(Path(self.temp.name) / "clans.sqlite3")
        self.leader = "account_leader_01"
        self.member = "account_member_01"
        self.other = "account_other_01"
        self.clan_id = self.store.create_clan(self.leader,"Northern Wolves","NW",now=1000)[1]["clan_id"]

    def tearDown(self): self.temp.cleanup()

    def test_create_clan_and_leader_membership(self):
        self.assertEqual(self.store.create_clan(self.leader,"Another Clan","AC",now=1000)[0],409)

    def test_rejects_invalid_name_and_tag(self):
        self.assertEqual(self.store.create_clan(self.other,"x","TOOLONG",now=1000)[0],400)

    def test_invite_join_and_single_use(self):
        status, invite = self.store.create_invite(self.leader,self.clan_id,now=1000)
        self.assertEqual(status,201)
        self.assertEqual(self.store.join_with_invite(self.member,invite["invite_token"],now=1001)[0],200)
        self.assertEqual(self.store.join_with_invite(self.other,invite["invite_token"],now=1002)[0],404)

    def test_expired_invite_rejected(self):
        _, invite = self.store.create_invite(self.leader,self.clan_id,now=1000)
        self.assertEqual(self.store.join_with_invite(self.member,invite["invite_token"],now=1000+clans.INVITE_TTL+1)[0],404)

    def test_member_cannot_issue_invite(self):
        _, invite = self.store.create_invite(self.leader,self.clan_id,now=1000)
        self.store.join_with_invite(self.member,invite["invite_token"],now=1001)
        self.assertEqual(self.store.create_invite(self.member,self.clan_id,now=1002)[0],403)

    def test_leader_can_promote_and_demote_officer(self):
        _, invite = self.store.create_invite(self.leader,self.clan_id,now=1000)
        self.store.join_with_invite(self.member,invite["invite_token"],now=1001)
        self.assertEqual(self.store.set_member_role(self.leader,self.member,self.clan_id,"officer")[0],200)
        self.assertEqual(self.store.set_member_role(self.leader,self.member,self.clan_id,"member")[0],200)

    def test_non_leader_cannot_change_roles(self):
        self.assertEqual(self.store.set_member_role(self.other,self.leader,self.clan_id,"member")[0],403)

    def test_leader_must_transfer_before_leaving_nonempty_clan(self):
        _, invite = self.store.create_invite(self.leader,self.clan_id,now=1000)
        self.store.join_with_invite(self.member,invite["invite_token"],now=1001)
        self.assertEqual(self.store.leave_clan(self.leader)[0],409)

    def test_solo_leader_leave_deletes_empty_clan(self):
        self.assertEqual(self.store.leave_clan(self.leader)[0],200)
        self.assertEqual(self.store.clan_leaderboard()[1]["entries"],[])

    def test_global_clan_leaderboard_and_limit_validation(self):
        status, result = self.store.clan_leaderboard()
        self.assertEqual(status,200)
        self.assertEqual(result["scope"],"global")
        self.assertEqual(result["entries"][0]["tag"],"NW")
        self.assertEqual(self.store.clan_leaderboard(0)[0],400)

if __name__ == "__main__": unittest.main()
