"""Batch-level prefilter. Every candidate is checked against exact values."""
from .ledger import rows


def offsets(value):
    n = int(value.replace('-','')[:14],16)
    return (n & 16383, n >> 14 & 16383, n >> 28 & 16383, n >> 42)


def encode(index):
    bits = bytearray(2048)
    ids,src,dst = [],[],[]
    for _,_,log_id,a,b,leaf in index:
        ids.append(log_id.lower())
        src.append(a)
        dst.append(b)
        for value in (log_id,a,b,leaf):
            for bit in offsets(value):
                bits[bit>>3] |= 1 << (bit & 7)
    return bytes(bits),ids,src,dst


async def lookup(c,q,limit,page):
    q=q.lower()
    # Materialize exact historical matches before ORDER BY. Otherwise Postgres
    # can walk the entire primary key looking for the first absent UUID.
    if len(q)==36:
        old='SELECT batch_id,pos FROM locator WHERE log_id=%(q)s::uuid'
        exact='array_positions(d.ids,%(q)s::text)'
        direct='SELECT batch_id,event_count FROM custody WHERE batch_id=%(q)s::uuid'
    elif len(q)==16:
        return await ip_page(c,q,limit,page)
    else:
        old='SELECT batch_id,pos FROM locator WHERE leaf=%(q)s'
        exact='array_positions((SELECT leaves FROM custody WHERE batch_id=d.batch_id),%(q)s)'
        direct="""SELECT batch_id,event_count FROM custody WHERE payload_hash=%(q)s
                  OR merkle_root=%(q)s OR current_hash=%(q)s OR object_sha=%(q)s"""
    # Branches and column names above are constants. All external values are bound.
    query=f"""WITH historical AS MATERIALIZED ({old}),
        candidates AS MATERIALIZED (
            SELECT batch_id FROM batch_directory WHERE
            get_bit(hints,%(a)s)=1 AND get_bit(hints,%(b)s)=1 AND
            get_bit(hints,%(c)s)=1 AND get_bit(hints,%(d)s)=1),
        hits AS (
            SELECT * FROM historical
            UNION SELECT d.batch_id,unnest({exact})-1 FROM candidates
                JOIN batch_directory d USING(batch_id)
            UNION SELECT batch_id,generate_series(0,event_count-1) FROM ({direct}) x)
        SELECT batch_id,pos FROM hits ORDER BY batch_id,pos LIMIT %(lim)s OFFSET %(off)s"""
    args=dict(zip('abcd',offsets(q)),q=q,lim=limit,off=(page-1)*limit)
    return await rows(c,query,args)



async def ip_page(c,q,limit,page):
    # Each stream contributes at most K positions to the first K distinct pairs.
    # array_positions emits ascending offsets. Split directions to handle self traffic.
    k=page*limit
    params=dict(zip('abcd',offsets(q)),q=q,k=k,limit=limit,offset=k-limit)
    streams=[]
    for col in ('src','dst'):
        streams.append(f'''(SELECT batch_id,unnest(array_positions({col},%(q)s))-1 AS pos
            FROM batch_directory
            WHERE get_bit(hints,%(a)s)=1 AND get_bit(hints,%(b)s)=1
              AND get_bit(hints,%(c)s)=1 AND get_bit(hints,%(d)s)=1
            ORDER BY batch_id LIMIT %(k)s)''')
    current=await rows(c,' UNION '.join(streams)+' ORDER BY batch_id,pos LIMIT %(k)s',params)
    # New directory first, then historical locator. No accepted batch uses both.
    if len(current)<k:
        old=await rows(c,'''WITH exact AS MATERIALIZED (
                   SELECT batch_id,pos FROM locator WHERE src=%(q)s OR dst=%(q)s)
                   SELECT batch_id,pos FROM exact ORDER BY batch_id,pos LIMIT %(k)s''',params)
        current.extend(old)
    return current[k-limit:k]
