import tempfile
import unittest
from pathlib import Path
from backend.fleet.cloud_provider import CloudProvisioner

SPEC = {"region": "global-west", "server_class": "match-standard", "image_id": "game-build-210", "cpu": 4, "memory_mb": 8192, "max_human_players": 48}

class FakeProvider:
    def __init__(self): self.created=[]; self.state="running"
    def create_instance(self, spec, *, idempotency_key):
        self.created.append((spec, idempotency_key)); return {"instance_id": "instance-123"}
    def get_instance(self, instance_id): return {"state": self.state}

class CloudProviderTests(unittest.TestCase):
    def make(self, enabled=True):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.provider=FakeProvider()
        return CloudProvisioner(self.provider, Path(self.tmp.name)/"cloud.sqlite", enabled=enabled, clock=lambda: 100.0)
    def test_disabled_by_default(self):
        p=self.make(False); self.assertEqual(p.provision(SPEC,"req-1")[0],503); self.assertEqual(self.provider.created,[])
    def test_valid_provision_request(self):
        p=self.make(); code,data=p.provision(SPEC,"req-1"); self.assertEqual(code,202); self.assertEqual(data["instance_id"],"instance-123")
    def test_idempotent_replay_does_not_create_twice(self):
        p=self.make(); p.provision(SPEC,"req-1"); code,data=p.provision(SPEC,"req-1"); self.assertEqual(code,200); self.assertTrue(data["idempotent_replay"]); self.assertEqual(len(self.provider.created),1)
    def test_idempotency_key_cannot_change_region(self):
        p=self.make(); p.provision(SPEC,"req-1"); other=dict(SPEC,region="global-east"); self.assertEqual(p.provision(other,"req-1")[0],409)
    def test_idempotency_key_cannot_change_any_spec_field(self):
        p=self.make(); p.provision(SPEC,"req-1")
        for changed in (dict(SPEC, server_class="match-premium"), dict(SPEC, image_id="game-build-211"), dict(SPEC, cpu=8), dict(SPEC, memory_mb=16384), dict(SPEC, max_human_players=64)):
            code, data = p.provision(changed, "req-1")
            self.assertEqual(code, 409)
            self.assertEqual(data["error"], "idempotency_key_conflict")
        self.assertEqual(len(self.provider.created), 1)

    def test_legacy_request_without_spec_hash_fails_closed(self):
        import sqlite3, hashlib
        p=self.make()
        with sqlite3.connect(p.path) as db:
            db.execute("INSERT INTO cloud_provision_requests (request_key,region,state,provider_instance_id,created_at,updated_at,detail_code) VALUES(?,?,?,?,?,?,?)",
                       (hashlib.sha256(b"legacy-req").hexdigest(), SPEC["region"], "provisioning", "instance-old", 1, 1, "legacy"))
        code, data = p.provision(SPEC, "legacy-req")
        self.assertEqual(code, 409)
        self.assertEqual(data["error"], "idempotency_key_spec_unverifiable")
        self.assertEqual(self.provider.created, [])
    def test_rejects_extra_spec_fields(self):
        p=self.make(); self.assertEqual(p.provision(dict(SPEC,api_key="secret"),"req-1")[0],400)
    def test_rejects_invalid_resource_limits(self):
        p=self.make(); self.assertEqual(p.provision(dict(SPEC,cpu=0),"req-1")[0],400)
    def test_status_persists_without_secrets(self):
        p=self.make(); p.provision(SPEC,"req-1"); code,data=p.get_status("req-1"); self.assertEqual(code,200); self.assertNotIn("token",str(data).lower()); self.assertEqual(data["status"],"provisioning")
    def test_refresh_provider_state(self):
        p=self.make(); p.provision(SPEC,"req-1"); code,data=p.refresh_status("req-1"); self.assertEqual(code,200); self.assertEqual(data["status"],"running")
    def test_provider_failure_is_sanitized(self):
        p=self.make(); self.provider.create_instance=lambda *a,**k: (_ for _ in ()).throw(RuntimeError("secret credential")); code,data=p.provision(SPEC,"req-1"); self.assertEqual(code,502); self.assertNotIn("secret",str(data))
    def test_unknown_status(self):
        p=self.make(); self.assertEqual(p.get_status("missing")[0],404)

if __name__ == "__main__": unittest.main()
