"""Synthetic batches only, dedicated Compose project, timing includes Docker exec."""
from scenarios import *
from profile_local import sql
def check(group,mode):
    code='ids='+repr([x['batch_id'] for x in group])+'\nmode='+repr(mode)+'\n'+r"""
from app.init_storage import HOSTS,client
from app.main import Settings
from app.storage import read,put
import time,json,hashlib,psycopg
from app import hklib as hk
clients={n:client(h) for n,h in HOSTS.items() if mode!='down' or n!='n2'}
with psycopg.connect(Settings().db_dsn,autocommit=True) as c:
    t=time.monotonic()
    for bid in ids:
        while True:
            storage,sha,root=c.execute('select storage,object_sha,merkle_root from custody where batch_id=%s',(bid,)).fetchone()
            if set(clients)<=storage.keys():break
            assert time.monotonic()-t<110
            time.sleep(.1)
        assert c.execute('select count(*) from events where batch_id=%s',(bid,)).fetchone()[0]==5
        if mode=='down':
            assert c.execute("select node from deliveries where batch_id=%s",(bid,)).fetchall()==[('n2',)]
        else:
            assert not c.execute("select 1 from spool where batch_id=%s",(bid,)).fetchone()
        ref=manifest=None
        for n,m in clients.items():
            data=read(m,storage[n]['key'])
            assert (ref is None or data==ref) and hk.sha256_hex(data)==sha
            ref=data
            if n!='n1':
                raw=read(m,'manifests/'+bid+'.json')
                assert manifest is None or raw==manifest
                manifest=raw
                doc=json.loads(raw)
                assert hk.merkle_root(list(map(bytes.fromhex,doc['leaves'])))==root==doc['merkle_root'] and doc['object_sha256']==sha
        if mode=='damage':
            path=storage['n1']['key']
            m=clients['n1']
            bad=bytes([ref[0]^1])+ref[1:]
            put(m,path+'.sha256',hk.sha256_hex(bad).encode())
            start=c.execute('select clock_timestamp()').fetchone()[0]
            put(m,path,bad)
            while True:
                row=c.execute("select detected_at,resolved_at from integrity_incidents where batch_id=%s and status='restored' and found_sha256=%s",(bid,hk.sha256_hex(bad))).fetchone()
                if row:break
                assert time.monotonic()-t<40
                time.sleep(.1)
            assert read(m,path)==ref
            print('detected,restored seconds',*[(d-start).total_seconds() for d in row])
            assert c.execute("select 1 from audit_log where action='restore' and details->>'source'='n2' and at>=%s",(start,)).fetchone()
            assert (row[0]-start).total_seconds()<15
    print(mode,len(ids),'verified')
"""
    try:print(inside(code))
    except subprocess.CalledProcessError as e:
        print(e.stderr[-400:])
        raise
if __name__=='__main__':
    assert compose('port','api','8080').endswith(':29443')
    assert call('/health')[1]['status']=='healthy'

    b=batch()
    t=time.monotonic()
    assert post(b)==202
    check([b],'complete')
    print('replication incl client',time.monotonic()-t)
    check([b],'damage')
    group=[batch() for i in range(9)]
    try:
        compose('stop','cold-n2')
        t=time.monotonic()
        codes=[post(x) for x in group]
        print(codes)
        assert codes==[202]*9
        check(group,'down')
        time.sleep(5)
        subprocess.run([sys.executable,'api/tests/panels.py','lab','C','F'],check=True)
        print('panels after stop',time.monotonic()-t)
    finally:
        t=time.monotonic()
        compose('start','cold-n2')
    check(group,'complete')
    print('catch up incl restart',time.monotonic()-t)
    assert time.monotonic()-t<120

