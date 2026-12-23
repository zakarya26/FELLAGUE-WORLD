import tempfile, unittest
from pathlib import Path
from backend.fleet.live_match_auto_recovery import LiveMatchAutoRecovery

class Health:
    def __init__(self, rows): self.rows=rows
    def snapshot(self): return self.rows
class Recovery:
    def __init__(self, result=(200, {"recovered":True})): self.calls=[]; self.result=result
    def recover(self, **kw): self.calls.append(kw); return self.result

class AutoRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.now=[1000.0]
        self.health=Health([{"server_id":"srv-a","region":"region-a","status":"stale","last_seen":900.0}])
        self.recovery=Recovery()
        self.matches=lambda sid:[{"match_id":"match-1"}]
        self.c=LiveMatchAutoRecovery(Path(self.tmp.name)/"auto.db",self.health,self.recovery,
            list_active_matches=self.matches,clock=lambda:self.now[0],retry_cooldown_seconds=20)
    def tearDown(self): self.tmp.cleanup()
    def test_stale_match_dispatches_same_region_recovery(self):
        r=self.c.evaluate(); self.assertEqual(r["dispatched"],1)
        self.assertEqual(self.recovery.calls[0]["region"],"region-a")
    def test_success_is_idempotent(self):
        self.c.evaluate(); self.c.evaluate(); self.assertEqual(len(self.recovery.calls),1)
    def test_healthy_server_is_not_recovered(self):
        self.health.rows[0]["status"]="healthy"; self.c.evaluate(); self.assertEqual(self.recovery.calls,[])
    def test_degraded_not_recovered_by_default(self):
        self.health.rows[0]["status"]="degraded"; self.c.evaluate(); self.assertEqual(self.recovery.calls,[])
    def test_optional_degraded_policy(self):
        self.health.rows[0]["status"]="degraded"
        c=LiveMatchAutoRecovery(Path(self.tmp.name)/"other.db",self.health,self.recovery,
            list_active_matches=self.matches,clock=lambda:self.now[0],degraded_recovery_enabled=True)
        self.assertEqual(c.evaluate()["dispatched"],1)
    def test_retryable_failure_respects_cooldown(self):
        self.recovery.result=(503,{"error":"adapter_down","retryable":True})
        self.c.evaluate(); self.c.evaluate(); self.assertEqual(len(self.recovery.calls),1)
        self.now[0]+=21; self.c.evaluate(); self.assertEqual(len(self.recovery.calls),2)
    def test_region_identity_is_passed_unchanged(self):
        self.c.evaluate(); self.assertEqual(self.recovery.calls[0]["region"],"region-a")
    def test_no_match_lookup_adapter_is_safe(self):
        c=LiveMatchAutoRecovery(Path(self.tmp.name)/"none.db",self.health,self.recovery,clock=lambda:self.now[0])
        self.assertEqual(c.evaluate()["errors"][0]["error"],"match_lookup_adapter_unavailable")
    def test_lookup_failure_does_not_dispatch(self):
        c=LiveMatchAutoRecovery(Path(self.tmp.name)/"fail.db",self.health,self.recovery,
            list_active_matches=lambda _: (_ for _ in ()).throw(RuntimeError()),clock=lambda:self.now[0])
        self.assertEqual(c.evaluate()["errors"][0]["error"],"match_lookup_failed")
    def test_invalid_match_rows_skipped(self):
        c=LiveMatchAutoRecovery(Path(self.tmp.name)/"bad.db",self.health,self.recovery,
            list_active_matches=lambda _:[{},None],clock=lambda:self.now[0])
        self.assertEqual(c.evaluate()["skipped"],2)
    def test_blocked_recovery_is_not_marked_success(self):
        self.recovery.result=(409,{"error":"cross_region_recovery_forbidden"})
        self.c.evaluate(); self.assertEqual(self.c.attempts()[0]["state"],"blocked")
    def test_attempts_persist_across_instances(self):
        self.c.evaluate()
        c=LiveMatchAutoRecovery(Path(self.tmp.name)/"auto.db",self.health,self.recovery,
            list_active_matches=self.matches,clock=lambda:self.now[0])
        self.assertEqual(c.attempts()[0]["state"],"recovered")

if __name__=='__main__': unittest.main()
