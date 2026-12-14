"""Opt-in synthetic integration checks. Requires a new, isolated Compose project."""
import argparse
import concurrent.futures
import json
import os
import secrets
import subprocess
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime,timezone,timedelta

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(next(ROOT.parent.glob('*/KIT'))/'generator-dev'))
import hk2026_generator as gen


def call(path,data=None,h=None):
    req = urllib.request.Request('http://127.0.0.1:29443'+path,data,headers={'Content-Type':'application/json',**(h or {})})
    try:
        with urllib.request.urlopen(req,timeout=120 if path=="/integrity/verify" else 10) as res:
            return res.status,json.load(res)
    except urllib.error.HTTPError as err:
        return err.code,None


def compose(*args,script=None):
    return subprocess.run(['docker','compose','-p','hk2026-neural-final',*args],input=script,
        text=True,cwd=ROOT,check=True,capture_output=True).stdout.strip()


def inside(script):
    return compose('exec','-T','api','python','-',script=script)


def batch(n=5,scenario='normal',offset=0,key=None):
    return gen.generate_batch(seed=secrets.randbits(54),count=n,scenario=scenario,difficulty=8,
        created_at=datetime.now(timezone.utc)+timedelta(seconds=offset),private_key=key or gen.derive_dev_private_key())


def post(b):
    return call('/ingest/batch',gen.canonical_json(b))[0]


def wait_for(fn,seconds):
    start = time.monotonic()
    while time.monotonic()-start<seconds:
        try:
            if fn():
                print('elapsed seconds',round(time.monotonic()-start,3))
                return
        except OSError:
            pass
        time.sleep(.3)
    raise TimeoutError


def check_db(b,mode):
    return inside(f"bid={b['batch_id']!r}\nmode={mode!r}\nn={len(b['logs'])}\n"+r'''
from app.main import Settings
from app.init_storage import client, HOSTS
from app.storage import read,put
import psycopg,json,hashlib
from app import hklib as hk
with psycopg.connect(Settings().db_dsn) as c:
    count = c.execute("SELECT count(*) FROM events WHERE batch_id=%s",(bid,)).fetchone()[0]
    row = c.execute("SELECT storage,object_sha FROM custody WHERE batch_id=%s",(bid,)).fetchone()
    if mode=='reject':
        assert not row and not count
        assert c.execute("SELECT count(*) FROM rejections WHERE batch_id=%s",(bid,)).fetchone()[0]
        for host in HOSTS.values():
            assert not list(client(host).list_objects("logs",prefix='batches/'+bid))
        print('ok')
    elif mode=='down':
        assert count==n and c.execute("SELECT 1 FROM deliveries WHERE node='n2' AND batch_id=%s",(bid,)).fetchone()
        print('ok')
    elif row and len(row[0])==3:
        assert count==n
        obj=None
        for node,host in HOSTS.items():
            m=client(host)
            info=row[0][node]
            data=read(m,info['key'])
            if hashlib.sha256(data).hexdigest()!=row[1]:
                raise SystemExit(0)
            assert b'HKDEV-' not in data and (obj is None or obj==data)
            obj=data
            if node!='n1':
                assert m.get_object_retention('logs',info['key'],version_id=info['version_id']).mode=='COMPLIANCE'
                manifest=json.loads(read(m,'manifests/'+bid+'.json'))
                assert manifest['object_sha256']==row[1]
                assert hk.merkle_root(list(map(bytes.fromhex,manifest['leaves'])))==manifest['merkle_root']
        if mode=='damage':
            path=row[0]['n1']['key']
            bad=bytes([obj[0]^1])+obj[1:]
            put(client(HOSTS['n1']),path+'.sha256',hashlib.sha256(bad).hexdigest().encode())
            put(client(HOSTS['n1']),path,bad)
        if mode=='repaired':
            assert c.execute("SELECT 1 FROM integrity_incidents WHERE batch_id=%s AND status='restored'",(bid,)).fetchone()
        print('ok')
''')


def run(case):
    assert compose('port','api','8080').endswith(':29443')
    assert call('/health')[1]['status']=='healthy'
    env = dict(line.split('=',1) for line in (ROOT/os.environ.get('COMPOSE_ENV_FILES','.env')).read_text(encoding='utf-8-sig').splitlines() if '=' in line and not line.startswith('#'))
    if case=='D':
        from cryptography.hazmat.primitives.asymmetric import ec
        for b,expected in [(batch(offset=-300),422),(batch(offset=300),422),
                           (batch(key=ec.generate_private_key(ec.SECP256R1())),403),
                           (dict(batch(),signature='A'*88),403)]:
            assert post(b)==expected
            assert check_db(b,'reject')=='ok'
        b=batch()
        with concurrent.futures.ThreadPoolExecutor(12) as pool:
            codes=list(pool.map(post,[b]*12))
            assert codes.count(202)==1 and codes.count(409)==11
            assert list(pool.map(post,[batch(1) for _ in range(100)]))==[202]*100
        assert inside('''import asyncio,psycopg
from app.main import Settings
from app.ledger import verify_chain
async def run():
    async with await psycopg.AsyncConnection.connect(Settings().db_dsn) as c:
        assert await verify_chain(c,'custody')
asyncio.run(run())
print("ok")''')=='ok'
    elif case=='F':
        group=[batch() for _ in range(8)]
        compose('stop','cold-n2')
        try:
            b=batch()
            assert [post(x) for x in group]==[202]*8
            assert post(b)==202 and check_db(b,'down')=='ok'
            time.sleep(6)
            subprocess.run([sys.executable,'api/tests/panels.py','lab','C','F'])
            compose('restart','api')
            wait_for(lambda:call('/health')[1]['status']=='degraded',45)
            assert check_db(b,'down')=='ok'
        finally:
            compose('start','cold-n2')
        wait_for(lambda:check_db(b,'all')=='ok',120)
        for x in group: assert check_db(x,'all')=='ok'
    elif case=='C':
        b=batch()
        assert post(b)==202
        wait_for(lambda:check_db(b,'all')=='ok',5)
        assert check_db(b,'damage')=='ok'
        wait_for(lambda:check_db(b,'repaired')=='ok',15)
    elif case=='G':
        b=batch(10,'secret_leak')
        assert post(b)==202
        wait_for(lambda:check_db(b,'all')=='ok',60)
        e=b['logs'][0]
        path='/forensics/search?q='+e['log_id']
        h={'X-HK-Role':'investigator','X-HK-Case-ID':'test','X-HK-Reason':'Analyse du lot synthetique'}
        for k in h:
            assert call(path,h={a:v for a,v in h.items() if a!=k})[0]==403
        assert call(path+'&limit=101',h=h)[0]==403
        masked=call(path,h=h)[1]
        assert masked['merkle_proof']['valid'] and 'actor' not in masked['log']
        h['X-HK-Approval-A']=env['HK_APPROVAL_A']
        single=call(path,h=h)
        assert single[0]==200 and 'actor' not in single[1]['log'] and single[1]['log']==masked['log']
        h['X-HK-Approval-B']=env['HK_APPROVAL_B']
        assert call(path,h=h)[1]['log']['actor']==e['actor']
        erase='/privacy/erase/'+e['subject_id']
        assert call(erase,b'',h)[0]==403
        h['Authorization']='Bearer '+env['HK_JURY_TOKEN']
        for _ in range(2):
            assert call(erase,b'',h)[1]['erased']
        after=call(path,h=h)[1]
        assert 'actor' not in after['log'] and after['merkle_proof']==masked['merkle_proof']
        assert call('/audit/access',h=h)[1]['chain_valid']
        assert check_db(b,'all')=='ok'
    print(case,'PASS')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('case',choices=list('DCFG'))
    run(parser.parse_args().case)







