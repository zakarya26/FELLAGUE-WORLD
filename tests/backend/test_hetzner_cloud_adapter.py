import json
import unittest
from backend.fleet.hetzner_cloud_adapter import HetznerCloudAdapter

class Response:
    def __init__(self, payload): self.payload=json.dumps(payload).encode()
    def __enter__(self): return self
    def __exit__(self,*args): pass
    def read(self, limit): return self.payload

class FakeHTTP:
    def __init__(self): self.calls=[]; self.servers=[]; self.next_id=12345; self.status='running'
    def __call__(self, req, timeout):
        self.calls.append(req)
        path=req.full_url.split('/v1',1)[1]
        if req.method=='GET' and path.startswith('/servers?'):
            return Response({'servers':self.servers})
        if req.method=='POST' and path=='/servers':
            payload=json.loads(req.data); server={'id':self.next_id,'status':'running','labels':payload['labels']}; self.servers=[server]
            return Response({'server':server})
        if req.method=='GET' and path=='/servers/12345':
            return Response({'server':{'id':12345,'status':self.status}})
        raise AssertionError((req.method,path))

class HetznerAdapterTests(unittest.TestCase):
    def setUp(self):
        self.http=FakeHTTP(); self.adapter=HetznerCloudAdapter('x'*32,server_type_map={'match-standard':'cpx31'},opener=self.http)
        self.spec={'region':'fsn1','server_class':'match-standard','image_id':'ubuntu-24.04','cpu':4,'memory_mb':8192,'max_human_players':48}
        self.key='a'*64
    def test_create_uses_https_and_allowlisted_type(self):
        result=self.adapter.create_instance(self.spec,idempotency_key=self.key)
        self.assertEqual(result,{'instance_id':'12345'})
        req=self.http.calls[-1]
        self.assertTrue(req.full_url.startswith('https://api.hetzner.cloud/'))
        payload=json.loads(req.data); self.assertEqual(payload['server_type'],'cpx31'); self.assertEqual(payload['labels']['fw_request'],self.key)
        self.assertNotIn('x'*32,req.full_url)
    def test_replay_finds_existing_label_before_create(self):
        self.adapter.create_instance(self.spec,idempotency_key=self.key)
        self.assertEqual(self.adapter.create_instance(self.spec,idempotency_key=self.key),{'instance_id':'12345'})
        self.assertEqual(sum(r.method=='POST' for r in self.http.calls),1)
    def test_status_mapping(self):
        self.assertEqual(self.adapter.get_instance('12345'),{'state':'running'})
        self.http.status='off'; self.assertEqual(self.adapter.get_instance('12345'),{'state':'stopped'})
    def test_unknown_server_class_rejected(self):
        with self.assertRaises(ValueError): self.adapter.create_instance(dict(self.spec,server_class='unmapped'),idempotency_key=self.key)
    def test_bad_token_rejected(self):
        with self.assertRaises(ValueError): HetznerCloudAdapter('short',server_type_map={'a':'b'})
    def test_bad_instance_id_rejected(self):
        with self.assertRaises(ValueError): self.adapter.get_instance('../1')

if __name__=='__main__': unittest.main()
