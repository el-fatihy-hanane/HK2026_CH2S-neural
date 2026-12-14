"""Offline suite. Run from submission root with Python 3.12."""
import ast
import os
import sys
import json
import unittest
from types import SimpleNamespace
from datetime import datetime,timezone,timedelta
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric import ec

ROOT = Path(__file__).resolve().parents[2]
KIT = Path(os.environ['HK_KIT']) if 'HK_KIT' in os.environ else next(ROOT.parent.glob('*/KIT'))
sys.path[:0] = [str(ROOT/'api'),str(KIT/'generator-dev')]
import hk2026_generator as gen
from app import pipeline as p,hklib as hk

os.environ['HK_KIT_VECTORS'] = str(KIT/'test-vectors')
key = ec.generate_private_key(ec.SECP256R1())
fp = gen.public_key_fields(key)[1]
now = datetime.now(timezone.utc).replace(microsecond=0)


def sample(count=3,seed=45,scenario='mixed'):
    return gen.generate_batch(seed=seed,count=count,scenario=scenario,created_at=now,difficulty=8,private_key=key)


class Offline(unittest.TestCase):
    def test_vectors(self):
        # Execute the official assertions unchanged without the optional pytest runner.
        path = ROOT/'api/tests/test_hklib.py'
        tree = ast.parse(path.read_text(encoding='utf8'))
        tree.body = [n for n in tree.body if isinstance(n,ast.FunctionDef)]
        scope = dict(__file__=str(path),hklib=hk,os=os,Path=Path,json=json)
        exec(compile(tree,str(path),'exec'),scope)
        tests = [f for k,f in scope.items() if k.startswith('test_')]
        self.assertEqual(len(tests),5)
        for f in tests:
            with self.subTest(name=f.__name__):
                f()

    def test_structure(self):
        b = sample()
        for logs in ([],b['logs']*167,[{}],[dict(b['logs'][0],status=True)],[dict(b['logs'][0],extra=0)]):
            self.assertEqual(p.validate(dict(b,logs=logs),8,fp),'structure')
        for fields in (dict(extra=1),dict(pow_nonce=-1),dict(created_at='2026-01-01'),dict(signature='!')):
            self.assertFalse(p.structure(dict(b,**fields)))

    def test_order(self):
        b = sample()
        self.assertIsNone(p.validate(b,8,fp,now))
        bad = dict(b,payload_hash='0'*64)
        bad['pow_nonce'] = gen.find_invalid_pow_nonce(bad['pow_challenge'],bad['payload_hash'],6)
        self.assertEqual(p.validate(bad,6,''),'pow')
        bad['pow_nonce'] = gen.find_pow(bad['pow_challenge'],bad['payload_hash'],8)[0]
        self.assertEqual(p.validate(bad,8,''),'hash')
        bad = dict(b,signature='A'*88)
        self.assertEqual(p.validate(bad,8,''),'key')
        self.assertEqual(p.validate(bad,8,fp,now+timedelta(days=1)),'signature')
        for delta in (-121,-120,-119,119,120,121):
            self.assertEqual(p.validate(b,8,fp,now+timedelta(seconds=delta)),'clock' if abs(delta)>=120 else None)

    def test_window(self):
        w = p.Window()
        self.assertEqual([w.add(20000,0),w.add(1,.999),w.add(0,1),w.add(0,2)],[6,8,6,6])
        self.assertEqual(w.count,0)

    def test_proof(self):
        for n in (1,3,500):
            b = sample(n)
            self.assertIsNone(p.validate(b,8,fp,now))
            leaves = hk.merkle_leaves(b['logs'])
            proof = hk.merkle_proof(leaves,n-1)
            self.assertTrue(hk.verify_merkle_proof(leaves[-1].hex(),proof,hk.merkle_root(leaves)))
            self.assertFalse(hk.verify_merkle_proof('0'*64,proof,hk.merkle_root(leaves)))

    def test_clean(self):
        examples = {'password':['Pwd = "x"','PaSs Word : 123','https://user:pass@host','passwd=1'],
                    'token':['JWT x','Bearer y','refresh_token=x','eyJabc.abc.def'],
                    'cookie':['Cookie: sid=z','session_id=1'],'key':['api-key=2','BEGIN PRIVATE KEY']}
        for k,values in examples.items():
            for v in values:
                self.assertIn(k,p.markers(v))
        found = set()
        for path in KIT.glob('sample-corpus/*-batch.json'):
            for e in json.loads(path.read_text(encoding='utf8'))['logs']:
                dek = os.urandom(32)
                item,kinds = p.clean(e,'masked',dek,'batch','test')
                found.update(kinds)
                body = hk.canonical_json(item)
                for value in [e[x] for x in p.PERSONAL]+['HKDEV-']:
                    self.assertNotIn(value.encode(),body)
                aad = 'batch:'+e['log_id']
                blob = bytes.fromhex(item['sealed'])
                self.assertEqual(json.loads(p.unseal(dek,blob,aad))['subject_id'],e['subject_id'])
                for k,a in ((os.urandom(32),aad),(dek,'other')):
                    with self.assertRaises(Exception):
                        p.unseal(k,blob,a)
                self.assertNotIn('sealed',p.clean(e,'masked',None,'batch','test')[0])
        self.assertEqual(found,set(examples))

    def test_access(self):
        from app.access import denial,approved
        from app.routes import parse
        from app.main import app,metrics,_init_label_sets,generate_latest
        self.assertEqual(parse(b'{"bad":'),{})
        self.assertEqual(parse(br'{"x":"\ud800"}'),{})
        self.assertEqual(len([r for r in app.routes if r.path.startswith(('/health','/metrics','/ingest','/storage','/integrity','/audit','/privacy','/forensics'))]),10)
        _init_label_sets()
        output = generate_latest().decode()
        names = [name for path in KIT.glob('contracts/metrics-*.txt') for name in path.read_text().split()]
        self.assertEqual(len(names),29)
        for name in names:
            self.assertIn(name,output)
        s = SimpleNamespace(approval_a=os.urandom(8).hex(),approval_b=os.urandom(8).hex())
        h = {'x-hk-role':'investigator','x-hk-case-id':'1','x-hk-reason':'a'*20}
        q = {'q':'a'*16}
        for k in h:
            self.assertIsNotNone(denial({x:h[x] for x in h if x!=k},q,s))
        self.assertIsNone(denial(h,q,s))
        self.assertEqual(denial(h,dict(q,limit=101),s),'export')
        h['x-hk-approval-a'] = s.approval_a
        self.assertIsNone(denial(h,q,s))
        self.assertFalse(approved(h,s))
        h['x-hk-approval-b'] = s.approval_b
        self.assertTrue(approved(h,s))
        self.assertIsNone(denial(h,q,s))


if __name__=='__main__':
    unittest.main(verbosity=2)


