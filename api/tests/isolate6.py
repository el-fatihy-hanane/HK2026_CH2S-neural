"""Run in the isolated API only. Benchmark table is logged and contains synthetic protected rows."""
from app.main import Settings
from app import timing,hklib
from app.ledger import prepare, EVENT_TYPES
from app.routes import parse
from app.pipeline import BatchCache,validate
from types import SimpleNamespace
import time,statistics,json,os,psycopg
from datetime import datetime,timezone
def run(packet):
    s=Settings()
    keys={}
    spans=[]
    for _ in range(26):
        timing.begin()
        t=time.thread_time()
        b=parse(packet)
        timing.mark('parse')
        leaves=[]
        assert len(b['logs'])==500 and validate(b,8,s.generator_key_fingerprint,leaves=leaves) is None
        cache=BatchCache(s.hmac_key)
        subjects=[cache.pseudo(x['subject_id']) for x in b['logs']]
        for sub in set(subjects):
            if sub not in keys:keys[sub]=os.urandom(32)
        job=SimpleNamespace(batch=b,leaves=leaves,subjects=subjects,received=datetime.now(timezone.utc))
        timing.mark('subjects')
        prepare(job,keys,cache)
        spans.append(dict(timing.trace.get()[2],totalCPU=1000*(time.thread_time()-t)))
    print('means ms',json.dumps({k:round(statistics.mean(z[k] for z in spans[1:]),4) for k in spans[0] if not k.endswith('.cpu')}))
    with psycopg.connect(s.db_dsn) as c:
        assert c.execute("show fsync").fetchone()[0]=='on' and c.execute("show synchronous_commit").fetchone()[0]=='on'
        c.execute("create schema if not exists diag6")
        c.execute("create table if not exists diag6.protected (like public.events including indexes)")
        c.commit()
        for i in range(10):
            t=time.monotonic()
            with c.cursor() as cur:
                with cur.copy('copy diag6.protected from stdin (format binary)') as cp:
                    cp.set_types(EVENT_TYPES)
                    for row in job.hot_rows:
                        cp.write_row(row)
            t1=time.monotonic()
            c.commit()
            print('copy/commit ms',round(1000*(t1-t),3),round(1000*(time.monotonic()-t1),3))

