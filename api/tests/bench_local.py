"""CPU subset only. No HTTP, database or S3."""
import os
import time
import statistics
from check_local import sample,p,hk,fp,now
from app.routes import parse

body = hk.canonical_json(sample(500))
secret = os.urandom(24).hex()
key = os.urandom(32)
times = []
for i in range(101):
    start = time.perf_counter()
    b = parse(body)
    assert p.validate(b,8,fp,now) is None
    root = hk.merkle_root(hk.merkle_leaves(b['logs']))
    cache = p.BatchCache(secret)
    records = [p.clean(e,cache.pseudo(e['subject_id']),key,b['batch_id'],secret,cache)[0] for e in b['logs']]
    digest = hk.sha256_hex(hk.canonical_json(records))
    if i:
        times.append((time.perf_counter()-start)*1000)
print('500 events, 100 batches, ms p50/p95/p99',*[round(sorted(times)[n-1],2) for n in (50,95,99)])
print('events/s subset',round(500000/statistics.mean(times)))


