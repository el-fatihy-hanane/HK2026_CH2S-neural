"""Pinned S3 versions for the last 60 lots of 500. No secret or log body printed."""
from app.init_storage import HOSTS,client
from app.main import Settings
from app.storage import read
from app import hklib as hk
import psycopg,json,statistics,time
with psycopg.connect(Settings().db_dsn) as c:
    jobs=c.execute("select original_id,storage,object_sha,received_at,merkle_root from custody where event_count=500 order by seq desc limit 60").fetchall()
assert len(jobs)==60
for n,host in HOSTS.items():
    m=client(host)
    delays=[]
    sizes=[]
    start=time.monotonic()
    for bid,storage,sha,received,root in jobs:
        info=storage[n]
        st=m.stat_object('logs',info['key'],version_id=info['version_id'])
        assert hk.sha256_hex(read(m,info['key'],info['version_id']))==sha
        sizes.append(st.size)
        dt=st.last_modified
        if n!='n1':
            path='manifests/'+bid+'.json'
            st=m.stat_object('logs',path,version_id=info['manifest_version'])
            manifest=json.loads(read(m,path,info['manifest_version']))
            assert manifest['object_sha256']==sha and manifest['merkle_root']==root
            dt=max(dt,st.last_modified)
        delays.append((dt-received).total_seconds())
    print(n,len(delays),'mean bytes',int(statistics.mean(sizes)),'median/max seconds',round(statistics.median(delays),3),round(max(delays),3),'at least 5s',sum(x>=5 for x in delays),'verification s',round(time.monotonic()-start,2))


