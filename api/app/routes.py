from .timing import mark, begin, finish, trace
import asyncio
from pydantic_core import from_json
import time
from datetime import datetime,timezone
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from . import hklib as hk
from .pipeline import UUID,validate,Window
from .ledger import one,audit
from .writer import submit,writer,reject_writer
from .storage import inventory,backlog,verify
from .access import jury

router = APIRouter()
window = Window()
CODES = dict(structure=422,pow=429,hash=422,key=403,signature=403,clock=422,replay=409)


def update(m,n=0):
    bits = window.add(n)
    m.pow_window_events.set(window.count)
    m.pow_difficulty.set(bits)
    return bits


def parse(raw):
    try:
        b = from_json(raw,allow_inf_nan=False,cache_strings='keys')
        return b if isinstance(b,dict) else {}
    except (ValueError,RecursionError,UnicodeError):
        return {}


@router.post('/ingest/batch')
async def ingest(request:Request):
    state = request.app.state
    m,s = state.m,state.settings
    begin()
    size = request.headers.get('content-length','')
    gate = state.gate if size.isdecimal() and len(size)<9 and int(size)<=512*1024 else state.large_gate
    async with gate:
        mark('admission')
        raw = bytearray()
        async for chunk in request.stream():
            if len(raw)+len(chunk)>36*1024**2:
                raw.clear()
                break
            raw.extend(chunk)
        mark('receive')
        start = time.perf_counter()
        if (profile := trace.get()):
            profile[2]['body_complete_s'] = start
        at = datetime.now(timezone.utc)
        b = parse(raw)
        del raw
        mark('parse')
        n = len(b['logs']) if isinstance(b.get('logs'),list) else 0
        bits = update(m,n)
        m.logs_received.inc(n)
        mark('window')
        leaves = []
        async with state.validation:
            cause = await asyncio.to_thread(validate,b,bits,s.generator_key_fingerprint,at,leaves)
        mark('thread_return')
        if cause!='structure':
            m.pow_validations.labels('rejected' if cause=='pow' else 'accepted').inc()
        source = b.get('source_module')
        if not isinstance(source,str):
            source = ''
        if not cause:
            mark('account')
            if not await submit(state,b,at,leaves):
                cause = 'replay'
        if cause:
            bid = b.get('batch_id')
            if not isinstance(bid,str) or not UUID.fullmatch(bid):
                bid = None
            ip = request.client.host if request.client else ''
            sender = hk.pseudonym(s.hmac_key,source+'|'+ip)
            done = asyncio.get_running_loop().create_future()
            await state.refusals.put(((at,bid,sender,cause,CODES[cause]),done))
            await done
            m.rejections.labels(cause).inc()
            m.batches.labels('rejected').inc()
            mark('reject_sql')
            finish(CODES[cause])
            return JSONResponse({'cause':cause},CODES[cause])
        elapsed = time.perf_counter()-start
        m.ingestion_seconds.observe(elapsed)
        m.batches.labels('accepted').inc()
        m.logs_accepted.inc(n)
        response = JSONResponse({'batch_id':b['batch_id']},202,headers={'Server-Timing':f'ingest;dur={elapsed*1000:.3f}'})


        finish(202)
        return response


@router.get('/storage/status')
async def storage_status(request:Request):
    state = request.app.state
    async def report(node):
        lag = await backlog(state,node)
        try:
            if state.probes and state.probes[list(state.minio).index(node)]['status']!='healthy':
                raise ConnectionError
            data = await asyncio.wait_for(asyncio.to_thread(inventory,state.minio[node],node!='n1'),3)
            state.snapshot[node] = data
        except Exception:
            data = {**state.snapshot.get(node,dict(object_count=0,size_bytes=0)), 'healthy':False}
        return dict(**data,replication_lag_seconds=lag)
    nodes = await asyncio.gather(*(report(n) for n in state.minio))
    return dict(timestamp=datetime.now(timezone.utc),nodes=dict(zip(state.minio,nodes)))


@router.get('/integrity/status')
async def integrity_status(request:Request):
    state = request.app.state
    async with state.db.connection() as c:
        total,pending = await one(c,'SELECT count(*),count(*) FILTER(WHERE resolved_at IS NULL) FROM integrity_incidents')
    return dict(last_verification=state.last,incidents=total,open_incidents=pending)


@router.post('/integrity/verify')
async def integrity_verify(request:Request):
    state = request.app.state
    if not jury(request.headers,state.settings):
        async with state.db.connection() as c:
            await audit(c,state,'verify','denied')
        return JSONResponse({'detail':'denied'},403)
    return await verify(state)




