import importlib.util
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("instant_replay", ROOT / "backend/fleet/instant_replay.py")
module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
SECRET = b"trusted-match-event-secret-0123456789-abcdef"

class InstantReplayTests(unittest.TestCase):
    def setUp(self): self.service = module.InstantReplayIndex(SECRET, 2, 2)
    def batch(self, seq, stamp):
        p = {"match_id":"match_0001", "sequence":seq, "captured_at":stamp, "events":[]}
        return self.service.ingest_batch(p, module.sign_payload(p, SECRET))
    def request(self, seq=2, stamp=12, hid="highlight_01"):
        p = {"match_id":"match_0001", "highlight_id":hid, "trigger_sequence":seq,
             "trigger_at":stamp, "label":"Double elimination"}
        return self.service.request_clip(p, module.sign_payload(p, SECRET))
    def test_waits_for_post_roll_then_builds_manifest(self):
        self.batch(0, 8); self.batch(1, 10); self.batch(2, 12)
        code, result = self.request()
        self.assertEqual(code, 202); self.assertEqual(result["status"], "pending")
        self.batch(3, 14)
        code, clip = self.service.get_clip("match_0001", "highlight_01")
        self.assertEqual(code, 200); self.assertEqual(clip["status"], "ready")
        self.assertEqual([x["sequence"] for x in clip["batch_refs"]], [1,2,3])
        self.assertEqual(len(clip["manifest_hash"]), 64)
    def test_rejects_bad_signature(self):
        p = {"match_id":"match_0001", "sequence":0, "captured_at":8, "events":[]}
        self.assertEqual(self.service.ingest_batch(p, "0"*64)[0], 403)
    def test_rejects_sequence_gap(self):
        self.assertEqual(self.batch(1, 8)[0], 409)
    def test_duplicate_highlight_rejected(self):
        for i,t in enumerate((8,10,12)): self.batch(i,t)
        self.request(); self.assertEqual(self.request()[0], 409)
    def test_rejects_unapproved_label(self):
        p = {"match_id":"match_0001", "highlight_id":"highlight_01", "trigger_sequence":0,
             "trigger_at":8, "label":"private coordinates"}
        self.assertEqual(self.service.request_clip(p, module.sign_payload(p, SECRET))[0], 400)
    def test_expired_pre_roll_is_not_published(self):
        for i,t in enumerate((100,102)): self.batch(i,t)
        code, result = self.request(seq=0, stamp=100)
        self.assertEqual(code, 202); self.assertEqual(result["status"], "expired_pre_roll")

if __name__ == "__main__": unittest.main()
