"""Single bounded consumer. A future succeeds only after the pool context commits."""
import asyncio
import logging
from types import SimpleNamespace
from . import hklib as hk
from .timing import mark, trace
from .ledger import prepare,keys_for,CUSTODY_SQL,EVENT_TYPES
from .pipeline import BatchCache,master


async def submit(state,batch,received,leaves):
    future = asyncio.get_running_loop().create_future()
    job = SimpleNamespace(leaves=leaves,batch=batch,received=received,future=future,profile=trace.get(),
                          uid=batch['batch_id'].lower(),accepted=False)
    await state.inbox.put(job)
    return await future


def record(group,phase):
    for job in group:
        trace.set(job.profile)
        mark(phase)
    trace.set(None)


async def persist(state,group):
    record(group,'queue')
    async with state.db.connection() as c:
        record(group,'pool')
        ids = sorted({j.uid for j in group})
        # Separate statements keep the post-lock snapshot under READ COMMITTED.
        async with c.pipeline():
            await c.execute('SELECT pg_advisory_xact_lock(hashtextextended(id,31)) FROM unnest(%s::text[]) t(id)',(ids,))
            existing = await c.execute('SELECT batch_id FROM custody WHERE batch_id=ANY(%s::uuid[])',(ids,))
        seen = {str(x[0]) for x in await existing.fetchall()}
        pending = []
        for job in group:
            if job.uid not in seen:
                pending.append(job)
                seen.add(job.uid)
        record(group,'replay_sql')
        if not pending:
            return
        cache = BatchCache(state.settings.hmac_key)
        for job in pending:
            job.subjects = [cache.pseudo(e['subject_id']) for e in job.batch['logs']]
        record(group,'subjects')
        keys = await keys_for(c,[s for j in pending for s in j.subjects],master(state.settings))
        record(group,'keys')
        for job in pending:
            trace.set(job.profile)
            mark('before_prepare')
            prepare(job,keys,cache)
            trace.set(None)
            await asyncio.sleep(0)
        record(group,'after_prepare')
        async with c.cursor() as cur:
            async with cur.copy('COPY events FROM STDIN (FORMAT BINARY)') as cp:
                cp.set_types(EVENT_TYPES)
                for job in pending:
                    for row in job.hot_rows:
                        await cp.write_row(row)
            record(group,'events')
            # Group writes with no dependency on the head before serializing the chain.
            async with c.pipeline():
                await cur.executemany('INSERT INTO batch_directory(batch_id,hints,ids,src,dst) VALUES (%s,%s,%s,%s,%s)',
                                      [(j.uid,*j.directory) for j in pending])
                record(group,'index_enqueue')
                await cur.executemany('INSERT INTO spool(batch_id,body) VALUES(%s,%s)',[(j.uid,j.body) for j in pending])
                await c.execute("""INSERT INTO deliveries(node,batch_id) SELECT node,bid FROM unnest(%s::uuid[]) b(bid)
                                CROSS JOIN unnest(ARRAY['n1','n2','n3']) t(node)""",([j.uid for j in pending],))
                record(group,'outbox_enqueue')
                await c.execute('SELECT pg_advisory_xact_lock(20261)')
                head = await c.execute('SELECT current_hash FROM custody ORDER BY seq DESC LIMIT 1')
            record(group,'pipeline_sync')
            last = await head.fetchone()
            prev = last[0] if last else hk.GENESIS_HASH
            links = []
            for job in pending:
                current = hk.custody_hash(prev,*job.fields)
                links.append((*job.fields,prev,current,job.fields[0],state.settings.generator_key_fingerprint,
                              len(job.subjects),job.received,*job.proof))
                prev = current
            await cur.executemany(CUSTODY_SQL,links)
            record(group,'custody')
    record(group,'commit')
    for job in pending:
        job.accepted = True
        for kind in job.redactions:
            state.m.secret_redactions.labels(kind).inc()


async def writer(state):
    while True:
        group = [await state.inbox.get()]
        while len(group)<6 and not state.inbox.empty():
            group.append(state.inbox.get_nowait())
        failed = True
        try:
            await persist(state,group)
            failed = False
        except Exception as exc:
            logging.error('ingestion transaction %s %s',type(exc).__name__,getattr(exc,'sqlstate',None))
        finally:
            trace.set(None)
            for job in group:
                if not job.future.done():
                    if failed:
                        job.future.set_exception(RuntimeError('transaction failed'))
                    else:
                        job.future.set_result(job.accepted)
                state.inbox.task_done()
            del group,job



async def reject_writer(state):
    """Queue contains only the five allowed proof fields and notification handles."""
    while True:
        items = [await state.refusals.get()]
        while len(items)<24 and not state.refusals.empty():
            items.append(state.refusals.get_nowait())
        failed = True
        try:
            async with state.db.connection() as c:
                async with c.cursor() as cur:
                    columns = tuple(map(list, zip(*(row for row,_ in items))))
                    await cur.execute(
                        'INSERT INTO rejections(at,batch_id,sender_pseudo,cause,http_code) '
                        'SELECT * FROM unnest(%s::timestamptz[],%s::text[],%s::text[],%s::text[],%s::int[])',
                        columns)
            failed = False
        except Exception as exc:
            logging.error('rejection transaction %s',type(exc).__name__)
        finally:
            for _,future in items:
                if not future.done():
                    if failed:
                        future.set_exception(RuntimeError('rejection unavailable'))
                    else:
                        future.set_result(None)
                state.refusals.task_done()
