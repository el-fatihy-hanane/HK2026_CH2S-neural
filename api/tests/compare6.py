"""Alternate old/new serialization and protocol on identical synthetic rows, in lab only."""
from app.main import Settings
from app import hklib
from app.pipeline import canonical_event
from app.routes import parse
from contextlib import nullcontext
from datetime import datetime,timezone
from app.ledger import prepare
from app.pipeline import BatchCache
from types import SimpleNamespace
from statistics import median
import psycopg,time,os,uuid,asyncio
async def compare(packet):
    b=parse(packet)
    assert len(b['logs'])==500
    canonical=hklib.canonical_json(b['logs'])
    for fun in [hklib.canonical_json,canonical_event]:
        times=[]
        for i in range(40):
            t=time.thread_time()
            encoded=b'['+b','.join(map(fun,b['logs']))+b']'
            times.append((time.thread_time()-t)*1000)
            assert encoded==canonical
        print(fun.__name__,median(times),'CPU ms')
    s=Settings()
    cache=BatchCache(s.hmac_key)
    subjects=[cache.pseudo(e['subject_id']) for e in b['logs']]
    job=SimpleNamespace(batch=b,subjects=subjects,received=datetime.now(timezone.utc))
    prepare(job,{v:os.urandom(32) for v in subjects},cache)
    times={False:[],True:[]}
    async with await psycopg.AsyncConnection.connect(s.db_dsn) as c:
        await c.execute('create schema if not exists diag6')
        for table in ('batch_directory','spool','deliveries'):
            await c.execute('create table if not exists diag6.'+table+' (like public.'+table+' including defaults including indexes)')
        await c.commit()
        await c.execute("alter table diag6.deliveries alter column eligible_at set default clock_timestamp()")
        await c.commit()
        for use in [False,True,True,False]*6:
            ids=[str(uuid.uuid4()) for _ in range(4)]
            async with c.cursor() as cur:
                t=time.monotonic()
                async with (c.pipeline() if use else nullcontext()):
                    await cur.executemany('INSERT INTO diag6.batch_directory(batch_id,hints,ids,src,dst) VALUES (%s,%s,%s,%s,%s)',[(x,*job.directory) for x in ids])
                    await cur.executemany('INSERT INTO diag6.spool(batch_id,body) VALUES(%s,%s)',[(x,job.body) for x in ids])
                    await c.execute("""INSERT INTO diag6.deliveries(node,batch_id) SELECT node,bid FROM unnest(%s::uuid[]) b(bid)
                                CROSS JOIN unnest(ARRAY['n1','n2','n3']) t(node)""",(ids,))
                t1=time.monotonic()
                await c.commit()
                times[use].append(((t1-t)*1000,(time.monotonic()-t1)*1000))
        for k,v in times.items():print('pipeline',k,'median SQL and commit ms',*[round(median(z),3) for z in zip(*v)])




