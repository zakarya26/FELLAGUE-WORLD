import tempfile
import unittest
from pathlib import Path
from backend.fleet.fleet_admin_api import AdminAuditStore, FleetAdminService

TOKEN = "test-admin-token-that-is-at-least-32-bytes-long"

class Center:
    def snapshot(self): return {"region_count": 1, "server_count": 2}

class Adapter:
    def __init__(self): self.calls=[]; self.confirm=True
    def pause_server(self, **kw): self.calls.append(("pause_server", kw)); return self.confirm
    def resume_server(self, **kw): self.calls.append(("resume_server", kw)); return self.confirm
    def drain_server(self, **kw): self.calls.append(("drain_server", kw)); return self.confirm
    def restart_server(self, **kw): self.calls.append(("restart_server", kw)); return self.confirm

class FleetAdminTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.adapter=Adapter(); self.audit=AdminAuditStore(Path(self.tmp.name)/"audit.sqlite")
        self.service=FleetAdminService(Center(),self.adapter,TOKEN,self.audit,clock=lambda:123)
        self.auth="Bearer "+TOKEN
        self.payload={"action":"pause_server","region":"r1","server_id":"s1"}

    def test_authenticated_snapshot(self):
        self.assertEqual(self.service.snapshot(self.auth)[0],200)
        self.assertEqual(self.service.snapshot("Bearer wrong")[0],401)

    def test_short_token_rejected(self):
        with self.assertRaises(ValueError): FleetAdminService(Center(),self.adapter,"short",self.audit)

    def test_allowlisted_action_confirmed_and_audited(self):
        status, body=self.service.perform_action(self.auth,"ops@example",self.payload)
        self.assertEqual(status,202); self.assertEqual(body["status"],"accepted")
        self.assertEqual(len(self.adapter.calls),1)
        self.assertEqual(self.service.audit_log(self.auth)[1]["events"][0]["outcome"],"accepted")

    def test_unauthorized_action_does_not_call_adapter(self):
        self.assertEqual(self.service.perform_action("", "ops", self.payload)[0],401)
        self.assertEqual(self.adapter.calls,[])

    def test_rejects_arbitrary_action_and_extra_fields(self):
        bad=dict(self.payload,action="run_shell")
        self.assertEqual(self.service.perform_action(self.auth,"ops",bad)[0],400)
        extra=dict(self.payload,command="rm -rf")
        self.assertEqual(self.service.perform_action(self.auth,"ops",extra)[0],400)
        self.assertEqual(self.adapter.calls,[])

    def test_rejects_invalid_admin_and_target(self):
        self.assertEqual(self.service.perform_action(self.auth,"bad id",self.payload)[0],400)
        bad=dict(self.payload,server_id="")
        self.assertEqual(self.service.perform_action(self.auth,"ops",bad)[0],400)

    def test_adapter_must_confirm(self):
        self.adapter.confirm=False
        self.assertEqual(self.service.perform_action(self.auth,"ops",self.payload)[0],409)
        self.assertEqual(self.service.audit_log(self.auth)[1]["events"][0]["outcome"],"rejected")

    def test_missing_adapter_action_is_not_claimed_success(self):
        class Empty: pass
        service=FleetAdminService(Center(),Empty(),TOKEN,self.audit)
        self.assertEqual(service.perform_action(self.auth,"ops",self.payload)[0],503)

    def test_adapter_exception_is_sanitized(self):
        class Broken:
            def pause_server(self, **kw): raise RuntimeError("secret detail")
        service=FleetAdminService(Center(),Broken(),TOKEN,self.audit)
        status, body=service.perform_action(self.auth,"ops",self.payload)
        self.assertEqual(status,502); self.assertNotIn("secret detail",str(body))

    def test_audit_is_persistent_and_token_never_appears(self):
        self.service.perform_action(self.auth,"ops",self.payload)
        audit_text=(Path(self.tmp.name)/"audit.sqlite").read_bytes()
        self.assertNotIn(TOKEN.encode(),audit_text)
        reopened=AdminAuditStore(Path(self.tmp.name)/"audit.sqlite")
        self.assertEqual(len(reopened.recent()),1)

    def test_audit_endpoint_requires_auth(self):
        self.assertEqual(self.service.audit_log("bad")[0],401)
        self.assertEqual(self.service.audit_log(self.auth)[0],200)

if __name__ == "__main__": unittest.main()
