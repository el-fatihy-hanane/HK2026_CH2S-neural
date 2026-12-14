from profile_local import sql,compose
import json,sys,time
from urllib.request import urlopen
assert compose('port','api','8080').endswith(':29443')
stats={}
for svc in ['api','hot']:
 stats[svc]=dict(line.split() for line in compose('exec','-T',svc,'cat','/sys/fs/cgroup/cpu.stat').splitlines())
stats['sql']=sql("""select case when query ilike 'COPY events%' then 'copy' when query ilike '%last_verified_at%' then 'integrity'
when query ilike '%deliveries%' or query ilike '%storage=storage%' then 'replication'
when query ilike '%spool%' then 'spool' when query ilike '%batch_directory%' then 'index'
when query ilike '%rejections%' then 'rejections' when query ilike '%custody%' then 'custody'
when query ilike '%commit%' then 'commit' else 'other' end, sum(calls), round(sum(total_exec_time)::numeric,2),sum(wal_bytes)
from pg_stat_statements where dbid=(select oid from pg_database where datname=current_database()) group by 1 order by 1""").splitlines()
stats['db']=sql("select count(*),sum(event_count),(select count(*) from deliveries),count(*) filter(where storage ?& array['n1','n2','n3']) from custody")
stats['metrics']=[l for l in urlopen('http://127.0.0.1:29443/metrics').read().decode().splitlines() if l.startswith(('hk_logs_','hk_replication_','hk_integrity_')) and '_created' not in l]
stats['at']=time.time()
print(json.dumps(stats,indent=1))
