import asyncio
import io
import logging
import time
from datetime import datetime,timezone
from psycopg.types.json import Jsonb
from . import hklib as hk
from .ledger import one,rows,audit,verify_chain

BUCKET = 'logs'


def read(client,path,version=None):
    stream = client.get_object(BUCKET,path,version_id=version)
    try:
        return stream.read()
    finally:
        stream.close()
        stream.release_conn()


def put(client,path,data):
    return client.put_object(BUCKET,path,io.BytesIO(data),len(data),content_type='application/json').version_id


def ensure(client,path,data,cold):
    from minio.error import S3Error
    try:
        version = client.stat_object(BUCKET,path).version_id
    except S3Error as exc:
        if exc.code not in ('NoSuchKey','NoSuchObject','NotFound'):
            raise
        version = put(client,path,data)
    if not version or read(client,path,version)!=data:
        raise ValueError('archive mismatch')
    if cold:
        lock = client.get_object_retention(BUCKET,path,version_id=version)
        if lock.mode!='COMPLIANCE' or not lock.retain_until_date:
            raise ValueError('unlocked')
    return version


def deliver(state,node,job):
    batch,body,expected,leaves,root,payload = job
    if hk.sha256_hex(body)!=expected:
        raise ValueError('spool')
    client = state.minio[node]
    path = f'batches/{batch}.json'
    version = ensure(client,path,body,node!='n1')
    info = dict(key=path,version_id=version,sha256=expected)
    if node!='n1':
        manifest = hk.canonical_json(dict(batch_id=batch,leaves=leaves,merkle_root=root,
                                         payload_hash=payload,object_sha256=expected))
        info['manifest_version'] = ensure(client,f'manifests/{batch}.json',manifest,True)
    return info


async def backlog(state,node):
    async with state.db.connection() as c:
        n,lag = await one(c,"""SELECT count(*),coalesce(extract(epoch FROM clock_timestamp()-min(queued)),0)
            FROM deliveries JOIN spool USING(batch_id) WHERE node=%s""",(node,))
    lag = max(0,float(lag))
    state.m.replication_pending.labels(node).set(n*(1 if node=='n1' else 2))
    state.m.replication_lag.labels(node).set(lag)
    return lag


READY = """WITH pending AS MATERIALIZED (
    SELECT batch_id FROM deliveries WHERE node=%s AND eligible_at<=statement_timestamp()
    ORDER BY eligible_at,batch_id LIMIT 6)
    SELECT original_id,body,object_sha,leaves,merkle_root,payload_hash
    FROM pending JOIN spool USING(batch_id) JOIN custody USING(batch_id)"""
RETRY = """UPDATE deliveries SET eligible_at=clock_timestamp()+interval '5 seconds'
           WHERE node=%s AND batch_id=%s"""


async def replicate(state,node):
    delay = .1
    next_report = 0
    while True:
        try:
            if time.monotonic()>=next_report:
                await backlog(state,node)
                next_report = time.monotonic()+1
            # No spool payloads or thread-pool fan-out while a node is down.
            if state.probes and state.probes[list(state.minio).index(node)]['status']!='healthy':
                await asyncio.sleep(1)
                continue
            async with state.db.connection() as c:
                jobs = await (await c.execute(READY,(node,),binary=True)).fetchall()
            if not jobs:
                await asyncio.sleep(.12)
                continue
            results = await asyncio.gather(*(asyncio.to_thread(deliver,state,node,j) for j in jobs),return_exceptions=True)
            # Same order on all replicas. Acknowledge only verified versions.
            good,failed = [],[]
            for job,info in sorted(zip(jobs,results),key=lambda pair:pair[0][0]):
                if isinstance(info,Exception):
                    failed.append((node,job[0]))
                else:
                    good.append((Jsonb({node:info}),job[0]))
            async with state.db.connection() as c, c.cursor() as cur:
                # Separate statements keep the fresh snapshot after waiting on custody locks.
                async with c.pipeline():
                    if failed:
                        await cur.executemany(RETRY,failed)
                    if good:
                        ids = [x[1] for x in good]
                        await cur.executemany('UPDATE custody SET storage=storage || %s WHERE batch_id=%s',good)
                        await c.execute('DELETE FROM deliveries WHERE batch_id=ANY(%s::uuid[]) AND node=%s',(ids,node))
                        await c.execute('DELETE FROM spool s WHERE batch_id=ANY(%s::uuid[]) AND NOT EXISTS (SELECT FROM deliveries d WHERE d.batch_id=s.batch_id)',(ids,))
            state.m.replication_writes.labels(node,'failed').inc(len(failed))
            state.m.replication_writes.labels(node,'ok').inc(len(good)*(1 if node=='n1' else 2))
            if all(isinstance(x,Exception) for x in results):
                raise RuntimeError('retry')
            delay = .1
        except Exception as exc:
            logging.warning('replication %s %s',node,type(exc).__name__)
            await asyncio.sleep(delay)
            delay = min(delay*2,4)


def trusted(state,storage,expected,nodes):
    for node in nodes:
        if node not in storage:
            continue
        try:
            info = storage[node]
            data = read(state.minio[node],info['key'],info['version_id'])
            if hk.sha256_hex(data)==expected:
                return data,node
        except Exception:
            continue
    raise ValueError('no verified version')


async def inspect_object(state,job):
    batch,storage,expected = job
    path = storage['n1']['key']
    client = state.minio['n1']
    try:
        found = hk.sha256_hex(await asyncio.to_thread(read,client,path))
        state.m.integrity_objects_verified.inc()
    except Exception as exc:
        if getattr(exc,'code','') not in ('NoSuchKey','NoSuchObject'):
            return False
        found = None
    if found==expected:
        return batch
    async with state.db.connection() as c:
        incident = await one(c,"""INSERT INTO integrity_incidents(batch_id,node,object_key,expected_sha256,found_sha256)
              VALUES(%s,'n1',%s,%s,%s) ON CONFLICT DO NOTHING RETURNING id""",(batch,path,expected,found))
        if incident:
            state.m.integrity_incidents.inc()
            await audit(c,state,'integrity_incident','success',incident=incident[0],batch=batch)
        await c.execute("UPDATE custody SET integrity_status='corrupt',last_verified_at=now() WHERE batch_id=%s",(batch,))
    try:
        body,source = await asyncio.to_thread(trusted,state,storage,expected,('n2','n3'))
        version = await asyncio.to_thread(put,client,path,body)
        if await asyncio.to_thread(read,client,path)!=body:
            raise ValueError
    except Exception:
        return False
    async with state.db.connection() as c:
        await c.execute("""UPDATE custody SET storage=jsonb_set(storage,'{n1,version_id}',to_jsonb(%s::text)),
            integrity_status='restored',last_verified_at=now() WHERE batch_id=%s""",(version,batch))
        await c.execute("UPDATE integrity_incidents SET resolved_at=now(),status='restored' WHERE batch_id=%s AND resolved_at IS NULL",(batch,))
        await audit(c,state,'restore','success',batch=batch,source=source)
    state.m.restorations.labels(source,'n1').inc()
    return True


async def verify(state):
    async with state.verify_lock:
        start = time.monotonic()
        async with state.db.connection() as c:
            jobs = await rows(c,"""SELECT original_id,storage,object_sha FROM custody
                WHERE storage ? 'n1' ORDER BY last_verified_at NULLS FIRST LIMIT 400""")
        count = 0
        for i in range(0,len(jobs),16):
            async with state.slice_lock:
                results = await asyncio.gather(*(inspect_object(state,j) for j in jobs[i:i+16]))
                count += sum(bool(r) for r in results)
                good = [r for r in results if isinstance(r,str)]
                if good:
                    async with state.db.connection() as c:
                        await c.execute("""UPDATE custody SET last_verified_at=clock_timestamp(),
                            integrity_status=CASE WHEN integrity_status='restored' THEN 'restored' ELSE 'valid' END
                            WHERE batch_id=ANY(%s::uuid[])""",(good,))
                        closed = await rows(c,"""UPDATE integrity_incidents SET resolved_at=now(),status='restored'
                            WHERE batch_id=ANY(%s::uuid[]) AND resolved_at IS NULL RETURNING id""",(good,))
                        for incident, in closed:
                            await audit(c,state,'restore','success',incident=incident,source='rechecked')
        if count:
            state.last = datetime.now(timezone.utc)
            state.m.integrity_last_verification.set(state.last.timestamp())
        state.m.integrity_verification_seconds.observe(time.monotonic()-start)
        return dict(checked_ok=count,selected=len(jobs))


async def monitor(state):
    while True:
        start = time.monotonic()
        try:
            await verify(state)
        except Exception as exc:
            logging.warning('verify %s',type(exc).__name__)
        await asyncio.sleep(max(.1,min(9,state.settings.integrity_interval_s)-time.monotonic()+start))


async def chains(state):
    while True:
        try:
            for kind in ('audit','custody'):
                async with state.db.connection() as c:
                    state.m.chain_valid.labels(kind).set(int(await verify_chain(c,kind)))
        except Exception as exc:
            logging.warning('chains %s',type(exc).__name__)
        await asyncio.sleep(5)


def inventory(client,cold):
    count = size = versions = 0
    for item in client.list_objects(BUCKET,recursive=True,include_version=True):
        versions += 1
        if str(item.is_latest).lower()=='true' and not item.is_delete_marker:
            count += 1
            size += item.size
    return dict(healthy=True,object_count=count,size_bytes=size,version_count=versions,
                object_lock_mode=client.get_object_lock_config(BUCKET).mode if cold else None)




# MinIO notifications only prioritize a full byte check. The rotating scan stays active.
def listen(client,loop,queue,stop):
    from uuid import UUID
    def enqueue(uid):
        if not queue.full():
            queue.put_nowait(uid)
    while not stop.is_set():
        try:
            with client.listen_bucket_notification(BUCKET,prefix='batches/',suffix='.json',
                    events=('s3:ObjectCreated:*','s3:ObjectRemoved:*')) as events:
                for event in events:
                    if stop.is_set():
                        return
                    for rec in event['Records']:
                        key=rec['s3']['object']['key']
                        if key.startswith('batches/') and key.endswith('.json'):
                            loop.call_soon_threadsafe(enqueue,(str(UUID(key[8:-5])),rec['s3']['object'].get('versionId')))
        except Exception as exc:
            logging.warning('notification %s',type(exc).__name__)
        stop.wait(1)


async def priority(state):
    import threading
    from minio import Minio
    from urllib3 import PoolManager,Timeout
    s=state.settings
    client=Minio('warm-n1:9000',access_key=s.minio_user,secret_key=s.minio_password,
        secure=False,region='us-east-1',http_client=PoolManager(timeout=Timeout(connect=1,read=30),retries=False))
    queue=asyncio.Queue(2048)
    stop=threading.Event()
    threading.Thread(target=listen,args=(client,asyncio.get_running_loop(),queue,stop),daemon=True).start()
    try:
        while True:
            ids=dict([await queue.get()])
            await asyncio.sleep(.15)
            while not queue.empty() and len(ids)<64:
                uid,version=queue.get_nowait()
                ids[uid]=version
            try:
                async with state.db.connection() as c:
                    jobs=await rows(c,"""SELECT original_id,storage,object_sha FROM custody
                        WHERE batch_id=ANY(%s::uuid[]) AND storage ? 'n1'""",(list(ids),))
                for job in jobs:
                    # The pinned version was already read back and hashed before acknowledgement.
                    if ids.get(job[0].lower()) == job[1]['n1']['version_id']:
                        continue
                    async with state.slice_lock:
                        await inspect_object(state,job)
            except Exception as exc:
                logging.warning('priority %s',type(exc).__name__)
    finally:
        stop.set()
