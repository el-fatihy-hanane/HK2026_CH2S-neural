"""Run in the isolated API via stdin. Roll back synthetic writes only.
The surrounding transaction deliberately never sends an HTTP response.
"""
import asyncio,base64,os,secrets,uuid,json
from contextlib import asynccontextmanager
from types import SimpleNamespace
from datetime import datetime,timezone
import psycopg
from cryptography.hazmat.primitives import serialization,hashes
from cryptography.hazmat.primitives.asymmetric import ec
from app import hklib as hk
from app.main import Settings,metrics
from app.pipeline import validate
from app.writer import persist
from app.access import search,erase
from app.ledger import one,verify_chain

async def run():
    key=ec.generate_private_key(ec.SECP256R1())
    encoded=base64.b64encode(key.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)).decode()
    for name in ('HK_MASTER_KEY','HK_HMAC_KEY','HK_JURY_TOKEN','HK_APPROVAL_A','HK_APPROVAL_B'):
        os.environ[name]=secrets.token_hex(32)
    os.environ.update(HK_GENERATOR_PUBLIC_KEY_B64=encoded,HK_GENERATOR_KEY_FINGERPRINT=hk.key_fingerprint(encoded))
    s=Settings()
    now=datetime.now(timezone.utc)
    uid=str(uuid.uuid4())
    subject='case-'+secrets.token_hex(10)
    event=dict(log_id=uid,timestamp=now.isoformat(),source_node='probe',source_type='http',
        src_ip='192.0.2.3',dst_ip='192.0.2.4',subject_id=subject,actor='visitor',action='GET',
        free_text='access_token='+secrets.token_hex(12),status=200,event_type='normal')
    logs=[event]
    payload=hk.payload_hash(logs)
    challenge=secrets.token_hex(16)
    nonce=next(i for i in range(100000) if hk.pow_ok(challenge,payload,i,8))
    signature=base64.b64encode(key.sign(hk.canonical_json(logs),ec.ECDSA(hashes.SHA256()))).decode()
    b=dict(logs=logs,batch_id=str(uuid.uuid4()),created_at=now.isoformat(),source_module='lab',
           signature=signature,public_key=encoded,payload_hash=payload,pow_nonce=nonce,pow_challenge=challenge,pow_difficulty=8)
    assert validate(b,8,s.generator_key_fingerprint) is None
    assert validate(b,8,'0'*64)=='key'
    async with await psycopg.AsyncConnection.connect(s.db_dsn) as c:
        @asynccontextmanager
        async def use():
            async with c.transaction():
                yield c
        st=SimpleNamespace(settings=s,m=metrics,db=SimpleNamespace(connection=use))
        req=SimpleNamespace(app=SimpleNamespace(state=st),query_params={'q':uid},headers={
            'x-hk-role':'investigator','x-hk-case-id':'fresh','x-hk-reason':'Fresh identity investigation',
            'authorization':'Bearer '+s.jury_token,'x-hk-approval-a':s.approval_a,'x-hk-approval-b':s.approval_b})
        async with c.transaction(force_rollback=True):
            job=SimpleNamespace(profile=None,uid=b['batch_id'],batch=b,received=now)
            await persist(st,[job])
            assert job.accepted
            row=await one(c,"SELECT body FROM spool WHERE batch_id=%s",(job.uid,))
            assert event['free_text'].encode() not in row[0] and subject.encode() not in row[0]
            # Shadow HOT with a session-only empty relation, preserving all original rows.
            await c.execute("CREATE TEMP TABLE events (LIKE public.events)")
            assert (await one(c,'SELECT count(*) FROM events'))[0]==0
            p=await search(req)
            assert p['log']['subject_id']==subject and p['merkle_proof']['valid']
            await erase(subject,req)
            p2=await search(req)
            assert 'subject_id' not in p2['log'] and p['merkle_proof']==p2['merkle_proof']
            assert await verify_chain(c,'audit') and await verify_chain(c,'custody')
        assert not await one(c,'SELECT batch_id FROM custody WHERE batch_id=%s',(job.uid,))
        print('fresh P256 + HK values, empty HOT shadow, spool, erase, audit, custody and rollback PASS')
asyncio.run(run())

