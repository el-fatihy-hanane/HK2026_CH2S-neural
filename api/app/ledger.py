from .timing import mark, timed, reset_clock, begin, finish
import os
from datetime import datetime, timezone
from psycopg.types.json import Jsonb
from . import hklib as hk
from .pipeline import master, seal, unseal, timestamp, clean, BatchCache


async def one(c, sql, args=()):
    return await (await c.execute(sql,args)).fetchone()


async def rows(c, sql, args=()):
    return await (await c.execute(sql,args)).fetchall()


def digest(prev, at, action, role, case, reason, result, details):
    data = [at.astimezone(timezone.utc).isoformat(),action,role,case,reason,result,details]
    return hk.sha256_hex(prev.encode()+hk.canonical_json(data))


async def audit(c, state, action, result, headers=None, **details):
    h = headers or {}
    def mask(k):
        return hk.pseudonym(state.settings.hmac_key,h[k]) if h.get(k) else None
    role = 'investigator' if h.get('x-hk-role')=='investigator' else None
    await c.execute('SELECT pg_advisory_xact_lock(20262)')
    last = await one(c,'SELECT current_hash FROM audit_log ORDER BY seq DESC LIMIT 1')
    prev = last[0] if last else hk.GENESIS_HASH
    fields = (datetime.now(timezone.utc),action,role,mask('x-hk-case-id'),mask('x-hk-reason'),result)
    await c.execute('INSERT INTO audit_log(at,action,role,case_id,reason,result,details,previous_hash,current_hash) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                    (*fields,Jsonb(details),prev,digest(prev,*fields,details)))
    state.m.audit_entries.labels(action,result).inc()


async def verify_chain(c, kind):
    if kind=='custody':
        sql = """SELECT previous_hash,current_hash,original_id,payload_hash,merkle_root,
                 created_at,source_module,pow_nonce,pow_difficulty,batch_id FROM custody ORDER BY seq"""
    else:
        sql = 'SELECT previous_hash,current_hash,at,action,role,case_id,reason,result,details FROM audit_log ORDER BY seq'
    prev = hk.GENESIS_HASH
    async with c.cursor(name='chain_scan') as cur:
        await cur.execute(sql)
        async for old,current,*values in cur:
            if old!=prev:
                return False
            if kind=='custody':
                if str(values.pop())!=str(values[0]).lower():
                    return False
                prev = hk.custody_hash(old,*values)
            else:
                prev = digest(old,*values)
            if prev!=current:
                return False
    return True


async def keys_for(c, subjects, kek):
    ids = sorted(set(subjects))
    # Order overlapping sets identically. A tombstone always wins over a new key.
    known = dict(await rows(c,'SELECT subject_pseudo,wrapped_key FROM subject_keys WHERE subject_pseudo=ANY(%s) ORDER BY 1 FOR SHARE',(ids,)))
    missing = [s for s in ids if s not in known]
    if missing:
        wrapped = [seal(kek,os.urandom(32),s) for s in missing]
        await c.execute('INSERT INTO subject_keys(subject_pseudo,wrapped_key) SELECT * FROM unnest(%s::text[],%s::bytea[]) ON CONFLICT DO NOTHING',(missing,wrapped))
        known.update(await rows(c,'SELECT subject_pseudo,wrapped_key FROM subject_keys WHERE subject_pseudo=ANY(%s) ORDER BY 1 FOR SHARE',(missing,)))
    mark('keys_sql')
    return {s:unseal(kek,k,s) if k else None for s,k in known.items()}



def prepare(job,keys,cache):
    b,received = job.batch,job.received
    batch = b['batch_id']
    logs = b['logs']
    subjects = job.subjects
    secret = cache.secret
    counts = []
    leaves = getattr(job,'leaves',None) or hk.merkle_leaves(logs)
    root = hk.merkle_root(leaves)
    mark('merkle')
    hot, index, archive = [], [], []
    received_iso = received.isoformat()
    for i,(e,s,leaf) in enumerate(zip(logs,subjects,leaves)):
        item,kinds = clean(e,s,keys[s],batch,secret,cache)
        counts.extend(kinds)
        archive.append(item)
        src,dst = item['src_ip_pseudo'],item['dst_ip_pseudo']
        # All COPY columns are constrained identifiers, ISO dates, enums, generated
        # hashes or fixed markers. Never pass free-form text to this encoder.
        idx,hexleaf = str(i),leaf.hex()
        index.append((batch,idx,e['log_id'],src,dst,hexleaf))
        hot.append((received_iso,e['log_id'],batch,timestamp(e['timestamp']).isoformat(),e['source_type'],
                    item['source_node'],src,dst,s,item['actor_pseudo'],item['action'],str(e['status']),
                    e['event_type'],item['content'].replace('[SECRET:', '[REDACTED:'),idx,hexleaf))
    mark('prepare')
    body = hk.canonical_json(dict(batch_id=batch,logs=archive))
    mark('archive')
    from .directory import encode
    block = ''.join('\t'.join(row)+'\n' for row in hot)
    if block.count('\n')!=len(hot) or block.count('\t')!=len(hot)*15 or '\\' in block or '\r' in block:
        raise ValueError('invalid COPY field')
    job.redactions = counts
    job.body = body
    job.block = block.encode()
    job.directory = encode(index)
    job.fields = (batch,b['payload_hash'],root,b['created_at'],b['source_module'],b['pow_nonce'],b['pow_difficulty'])
    job.proof = (hk.sha256_hex(body),[x.hex() for x in leaves],hk.sha256_hex(b['pow_challenge'].encode()))
    mark('encode')


CUSTODY_SQL = """INSERT INTO custody(batch_id,payload_hash,merkle_root,created_at,source_module,pow_nonce,pow_difficulty,
        previous_hash,current_hash,original_id,key_fingerprint,event_count,signature_valid,received_at,object_sha,leaves,challenge_hash)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,true,%s,%s,%s,%s)"""
