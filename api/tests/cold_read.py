"""Run via stdin on qualification only. Simulate HOT expiration without deleting any data."""
import asyncio,psycopg
from contextlib import asynccontextmanager
from types import SimpleNamespace
from app.main import Settings,metrics
from app.init_storage import HOSTS,client
from app.access import search,erase
from app.ledger import one,verify_chain
from app.storage import read
from app import hklib as hk

async def run():
    s=Settings()
    async with await psycopg.AsyncConnection.connect(s.db_dsn) as c:
        @asynccontextmanager
        async def use():
            async with c.transaction():
                yield c
        st=SimpleNamespace(settings=s,m=metrics,db=SimpleNamespace(connection=use),minio={n:client(h) for n,h in HOSTS.items()})
        async with c.transaction(force_rollback=True):
            uid,bid,storage,sha=await one(c,"""select e.log_id::text,e.batch_id,u.storage,u.object_sha from events e
            join custody u using(batch_id) join subject_keys k using(subject_pseudo)
            where k.wrapped_key is not null and u.storage ?& array['n1','n2','n3']
            and not exists(select from spool where batch_id=e.batch_id) limit 1""")
            await c.execute('create temp table events (like public.events)')
            assert await one(c,'select count(*) from events')==(0,)
            req=SimpleNamespace(app=SimpleNamespace(state=st),query_params={'q':uid},headers={
                'x-hk-role':'investigator','x-hk-case-id':'cold','x-hk-reason':'Cold archive investigation',
                'authorization':'Bearer '+s.jury_token,'x-hk-approval-a':s.approval_a,'x-hk-approval-b':s.approval_b})
            clients=st.minio
            for node,m in clients.items():
                st.minio={node:m}
                p=await search(req)
                assert p['merkle_proof']['valid'] and p['log']['subject_id']
            await erase(p['log']['subject_id'],req)
            for node,m in clients.items():
                st.minio={node:m}
                a=await search(req)
                assert 'subject_id' not in a['log'] and a['merkle_proof']==p['merkle_proof']
                assert hk.sha256_hex(read(m,storage[node]['key']))==sha
            assert await verify_chain(c,'audit') and await verify_chain(c,'custody')
            print(bid,'HOT empty shadow, real spool absent, individual N1 N2 N3 reads before/after erase, SHA Merkle audit custody PASS, rollback')
asyncio.run(run())
