import asyncio
import hmac
import json
import re
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from . import hklib as hk
from .ledger import one,rows,audit,verify_chain
from .pipeline import UUID,master,unseal
from .storage import trusted
from .directory import lookup

router = APIRouter()


def equals(actual,expected):
    return bool(expected) and hmac.compare_digest(actual.encode(),expected.encode())


def jury(h,s):
    return bool(s.jury_token) and equals(h.get('authorization',''),'Bearer '+s.jury_token)


def approved(h,s):
    return equals(h.get('x-hk-approval-a',''),s.approval_a) & equals(h.get('x-hk-approval-b',''),s.approval_b)


def denial(h,p,s):
    if h.get('x-hk-role')!='investigator':
        return 'role'
    if not h.get('x-hk-case-id','').strip():
        return 'case'
    if not 20<=len(h.get('x-hk-reason','').strip())<=300:
        return 'reason'
    try:
        if set(p)-{'q','page','limit','decrypt'} or not 1<=int(p.get('limit',1))<=100 or not 1<=int(p.get('page',1))<=10:
            return 'export'
    except ValueError:
        return 'export'
    if not (UUID.fullmatch(p.get('q','')) or re.fullmatch('(?:[a-f0-9]{16}|[a-f0-9]{64})',p.get('q',''))):
        return 'export'


async def bundle(c,state,bid):
    row = await one(c,"""SELECT original_id,source_module,received_at,storage,signature_valid,
        integrity_status,merkle_root,leaves,object_sha,previous_hash,current_hash,payload_hash,
        created_at,pow_nonce,pow_difficulty,key_fingerprint FROM custody WHERE batch_id=%s""",(bid,))
    batch,source,at,storage,sig,status,root,leaves,expected,prev,current,payload,created,nonce,bits,fp = row
    pending = await one(c,'SELECT body FROM spool WHERE batch_id=%s',(bid,))
    if pending:
        data = pending[0]
    else:
        data,_ = await asyncio.to_thread(trusted,state,storage,expected,('n1','n2','n3'))
    if hk.sha256_hex(data)!=expected:
        raise ValueError
    custody = dict(batch_id=batch,source_module=source,received_at=at,storage_nodes=sorted(storage),
                   signature_valid=sig,integrity_status=status,previous_hash=prev,current_hash=current,
                   payload_hash=payload,created_at=created,pow_nonce=nonce,pow_difficulty=bits,
                   key_fingerprint=fp,object_sha256=expected)
    return custody,json.loads(data)['logs'],list(map(bytes.fromhex,leaves)),root


@router.get('/forensics/search')
async def search(request:Request):
    state,h,p = request.app.state,request.headers,request.query_params
    s = state.settings
    cause = denial(h,p,s)
    reveal = approved(h,s)
    async with state.db.connection() as c:
        if cause:
            await audit(c,state,'forensic_denied','denied',h,cause=cause)
            state.m.forensic_denials.labels(cause).inc()
            state.m.forensic_access.labels('denied').inc()
            return JSONResponse({'detail':'denied'},403)
        if not reveal and ('x-hk-approval-a' in h or 'x-hk-approval-b' in h or p.get('decrypt') in ('true','1')):
            await audit(c,state,'decrypt_request','denied',h,cause='approval')
            state.m.forensic_denials.labels('approval').inc()
        q = p['q']
        limit,page = int(p.get('limit',1)),int(p.get('page',1))
        hits = await lookup(c,q,limit,page)
        await audit(c,state,'forensic_search','allowed',h,query=hk.pseudonym(s.hmac_key,q),count=len(hits))
        if reveal:
            await audit(c,state,'decrypt_request','allowed',h)
        if limit>1:
            await audit(c,state,'export','allowed',h,count=len(hits))
    state.m.forensic_access.labels('allowed').inc()
    if not hits:
        return JSONResponse({'detail':'absent'},404)
    proofs = []
    async with state.db.connection() as c:
        valid = await verify_chain(c,'custody')
        state.m.chain_valid.labels('custody').set(int(valid))
        last = None
        opened = 0
        for bid,pos in hits:
            if bid!=last:
                custody,items,leaves,root = await bundle(c,state,bid)
                custody['chain_valid'] = valid
                last = bid
            leaf = leaves[pos].hex()
            item = items[pos].copy()
            if q.lower() not in (item['log_id'].lower(),str(bid),item['src_ip_pseudo'],item['dst_ip_pseudo'],
                                 leaf,root,custody['payload_hash'],custody['current_hash'],custody['object_sha256']):
                raise ValueError('directory mismatch')
            blob = item.pop('sealed',None)
            subject = item['subject_pseudo']
            if reveal and blob:
                key = await one(c,'SELECT wrapped_key FROM subject_keys WHERE subject_pseudo=%s FOR SHARE',(subject,))
                if key and key[0]:
                    dek = unseal(master(s),key[0],subject)
                    personal = unseal(dek,bytes.fromhex(blob),custody['batch_id']+':'+item['log_id'])
                    item.update(json.loads(personal))
                    item['content'] += ' '+personal.decode()
                    opened += 1
            siblings = hk.merkle_proof(leaves,pos)
            proof = dict(leaf_hash=leaf,siblings=siblings,root=root,
                         valid=hk.verify_merkle_proof(leaf,siblings,root))
            proofs.append(dict(query=q,log=item,merkle_proof=proof,custody=custody))
        if reveal:
            await audit(c,state,'decrypt','success' if opened else 'failed',h,count=opened)
    return {**proofs[0],'results':proofs,'page':page} if limit>1 else proofs[0]


@router.post('/privacy/erase/{subject_id}')
async def erase(subject_id:str,request:Request):
    state,h = request.app.state,request.headers
    s = state.settings
    subject = hk.pseudonym(s.hmac_key,subject_id)
    async with state.db.connection() as c:
        if not jury(h,s) or not approved(h,s):
            await audit(c,state,'erase','denied',h,subject=subject)
            state.m.privacy_erasure.labels('failed').inc()
            return JSONResponse({'detail':'denied'},403)
        await c.execute('INSERT INTO subject_keys(subject_pseudo,destroyed_at) VALUES(%s,now()) ON CONFLICT DO NOTHING',(subject,))
        key, = await one(c,'SELECT wrapped_key FROM subject_keys WHERE subject_pseudo=%s FOR UPDATE',(subject,))
        if key:
            await c.execute('UPDATE subject_keys SET wrapped_key=NULL,destroyed_at=clock_timestamp() WHERE subject_pseudo=%s',(subject,))
        await audit(c,state,'erase','success',h,subject=subject,key_ref=hk.sha256_hex(key) if key else None)
    state.m.privacy_erasure.labels('success').inc()
    return {'erased':True}


@router.get('/privacy/status/{subject_id}')
async def status(subject_id:str,request:Request):
    state = request.app.state
    async with state.db.connection() as c:
        row = await one(c,'SELECT destroyed_at IS NOT NULL FROM subject_keys WHERE subject_pseudo=%s',
                        (hk.pseudonym(state.settings.hmac_key,subject_id),))
    return {'erased':bool(row and row[0])}


@router.get('/audit/access')
async def access(request:Request):
    state,h,p = request.app.state,request.headers,request.query_params
    async with state.db.connection() as c:
        if h.get('x-hk-role')!='investigator':
            await audit(c,state,'audit_read','denied',h)
            return JSONResponse({'detail':'denied'},403)
        try:
            limit,page = int(p.get('limit',50)),int(p.get('page',1))
            if not 1<=limit<=100 or not 1<=page<=10000:
                raise ValueError
        except ValueError:
            return JSONResponse({'detail':'pagination'},403)
        case = hk.pseudonym(state.settings.hmac_key,p['case_id']) if 'case_id' in p else None
        data = await rows(c,"""SELECT to_jsonb(a) FROM audit_log a WHERE action=coalesce(%s,action)
             AND result=coalesce(%s,result) AND (%s::text IS NULL OR case_id=%s)
             ORDER BY seq DESC LIMIT %s OFFSET %s""",(p.get('action'),p.get('result'),case,case,limit,(page-1)*limit))
        return dict(entries=[x[0] for x in data],page=page,chain_valid=await verify_chain(c,'audit'))

