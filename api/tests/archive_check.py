"""Run only against the qualification project, from the team directory."""
from scenarios import *
from profile_local import sql
assert compose('port','api','8080').endswith(':29443')
b=batch(30,'secret_leak')
assert post(b)==202
bid=b['batch_id']
wait_for(lambda:sql(f"select count(*) from spool where batch_id='{bid}'")=='0',30)
values=list(set(e[k] for e in b['logs'] for k in ('subject_id','actor','src_ip','dst_ip')))
values+=['HKDEV-','BEGIN PRIVATE KEY','BEGIN RSA PRIVATE KEY']
logs=compose('logs','--no-color')
assert not any(v in logs for v in values)
print('logs clean',len(values))
code=f"bid={bid!r}\nvalues={values!r}\n"+r'''
from app.init_storage import HOSTS,client
from app.storage import read,put
from app.main import Settings
from minio.error import S3Error
import psycopg,hashlib,json,uuid
with psycopg.connect(Settings().db_dsn) as c:
    for t in ('events','batch_directory','custody'):
        for row, in c.execute('select row_to_json(t)::text from '+t+' t where batch_id=%s',(bid,)):
            assert not any(v in row for v in values)
    sha,root=c.execute('select object_sha,merkle_root from custody where batch_id=%s',(bid,)).fetchone()
    print('SQL clean',sha,root)
    for name,host in HOSTS.items():
        m=client(host)
        assert m.get_bucket_versioning('logs').status=='Enabled'
        for path in ['batches/'+bid+'.json']+(['manifests/'+bid+'.json'] if name!='n1' else []):
            data=read(m,path)
            assert not any(v.encode() in data for v in values)
            if path.startswith('batches'):assert hashlib.sha256(data).hexdigest()==sha
            else:assert json.loads(data)['merkle_root']==root
            if name!='n1':
                st=m.stat_object('logs',path)
                lock=m.get_object_retention('logs',path,version_id=st.version_id)
                days=(lock.retain_until_date-st.last_modified).total_seconds()/86400
                assert lock.mode=='COMPLIANCE' and abs(days-365)<.001
                print(name,path.split('/')[0],lock.mode,round(days,4))
        if name!='n1':
            probe='test-only/'+str(uuid.uuid4())
            version=put(m,probe,b'synthetic lock probe')
            try:m.remove_object('logs',probe,version_id=version)
            except S3Error as exc:
                assert exc.code in ('AccessDenied','InvalidRequest','ObjectLocked')
                print(name,exc.code)
            else:raise AssertionError('unprotected')
            assert read(m,probe,version)==b'synthetic lock probe'
'''
try:print(inside(code))
except subprocess.CalledProcessError as e:
    print(e.stderr[-600:])
    raise
assert check_db(b,'all')=='ok'
print('PASS',bid)
