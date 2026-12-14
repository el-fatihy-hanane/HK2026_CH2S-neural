"""Inside the isolated API. Compare all fresh refused IDs to SQL and all object versions."""
from app.main import Settings
from app.init_storage import HOSTS,client
import psycopg
with psycopg.connect(Settings().db_dsn) as c:
    denied={x for x, in c.execute("select batch_id from rejections where cause!='replay' and batch_id is not null")}
    print(c.execute("select cause,count(*) from rejections group by cause").fetchall())
    assert denied
    for t in ['events','custody','batch_directory','spool','deliveries']:
        assert not c.execute('select 1 from '+t+' where batch_id::text=any(%s) limit 1',(list(denied),)).fetchone()
    for n,h in HOSTS.items():
        keys=[o.object_name for o in client(h).list_objects('logs',recursive=True,include_version=True)]
        assert not any(b in k for b in denied for k in keys)
        print(n,len(keys),'versions',len(denied),'rejected ids absent')
    print('PASS')

