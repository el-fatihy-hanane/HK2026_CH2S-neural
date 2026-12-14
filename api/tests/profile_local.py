"""Fixed loopback only. Use with the isolated project and profile override."""
import json,sys,time,subprocess,threading,statistics,concurrent.futures,re
from collections import Counter
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from scenarios import batch,compose,gen,ROOT
from load_local import quant

def sql(s):
    return compose('exec','-T','hot','sh','-c','psql -XAtq -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"',script=s)

def snap():
    row=sql("""select coalesce(sum(event_count),0),count(event_count),(select count(*) from deliveries),wal_bytes,wal_write_time,
      wal_sync_time,checkpoints_req,checkpoint_sync_time,blk_read_time,blk_write_time
      from (select event_count from custody union all select null) input cross join pg_stat_wal cross join pg_stat_bgwriter cross join pg_stat_database
      where datname=current_database() group by 4,5,6,7,8,9,10;""")
    return list(map(float,row.split('|')))

def monitor(samples):
    with subprocess.Popen(['docker','stats','--format','{{.Name}}|{{.CPUPerc}}|{{.MemUsage}}|{{.BlockIO}}|{{.NetIO}}'],stdout=subprocess.PIPE,text=True) as proc:
        for line in proc.stdout:
            if done.is_set():
                proc.terminate()
                break
            if 'hk2026-neural-final-' in line:
                name,cpu,mem,disk,net=line.split('hk2026-neural-final-')[1].strip().split('|')
                mem=mem.split()[0]
                m=re.match(r'([\d.]+)([MGKk]iB)',mem)
                if m:
                    samples.append([time.monotonic(),name,float(cpu.rstrip('%')),float(m[1])*1024**('kmg'.index(m[2][0].lower())-1),disk,net])

def run(rate,seconds,workers):
    n=rate*seconds//500
    before=time.perf_counter()
    packets=[gen.canonical_json(batch(500,'mixed')) for _ in range(n)]
    generated=time.perf_counter()-before
    first=snap()
    start=time.monotonic()
    def send(i):
        time.sleep(max(0,start+i*500/rate-time.monotonic()))
        t=time.monotonic()
        try:
            req=Request('http://127.0.0.1:29443/ingest/batch',packets[i],headers={'Content-Type':'application/json'})
            with urlopen(req,timeout=30) as r:
                r.read()
                return r.status,(time.monotonic()-t)*1000,float(r.headers['Server-Timing'].split('=')[-1]),t
        except HTTPError as exc:return exc.code,0,0,t
        except Exception as exc:return type(exc).__name__,(time.monotonic()-t)*1000,None,t
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        results=list(pool.map(send,range(n)))
    stop=time.monotonic()
    elapsed=max(seconds,stop-start)
    time.sleep(1.1)
    last=snap()
    codes=Counter(x[0] for x in results)
    ok=[x for x in results if x[0]==202]
    logs=compose('logs','--no-log-prefix','--tail',str(n*3+50),'api')
    spans=[json.loads(x[8:]) for x in logs.splitlines() if x.startswith('PROFILE ') and '"code": 202' in x]
    spans=spans[-len(ok):] if ok else []
    phases={k:round(statistics.mean(x.get(k,0) for x in spans),3) for k in sorted(set().union(*spans)) if not k.endswith('.cpu') and k not in ('code','body_complete_s')} if spans else {}
    resources={}
    for t,name,cpu,mem,disk,net in samples:
        if start<=t<=stop+1:
            val=resources.setdefault(name,[0,0])
            resources[name]=[max(val[0],cpu),max(val[1],mem)]
    print(rate,elapsed,codes,quant([x[2] for x in ok]),flush=True)
    return dict(target=rate,n=n,workers=workers,duration=elapsed,generated_s=generated,
        sent=n*500/elapsed,accepted=len(ok)*500/elapsed,persisted=(last[0]-first[0])/elapsed,
        codes=dict(codes),client=quant([x[1] for x in ok]),server=quant([x[2] for x in ok]),
        requests=results,profiles=spans,backlog=last[2],delta=[round(y-x,3) for x,y in zip(first,last)],phases=phases,resources=resources)

if __name__=='__main__':
    if not compose('port','api','8080').endswith(':29443'):raise SystemExit('wrong project')
    label=sys.argv[1]
    if not re.fullmatch('[a-z0-9_-]+',label):raise ValueError
    samples=[]
    done=threading.Event()
    thread=threading.Thread(target=monitor,args=(samples,),daemon=True)
    thread.start()
    dest=ROOT/'preuves'/('profile-'+label+'.json')
    data={'runs':[],'samples':samples}
    try:
        for r in sys.argv[4:] or [1000,3000,5000,10000,15000]:
            data['runs'].append(run(int(r),int(sys.argv[2]),int(sys.argv[3])))
            dest.write_text(json.dumps(data,indent=1))
    finally:
        done.set()
        thread.join(6)






