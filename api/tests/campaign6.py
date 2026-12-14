"""Diagnostic exclusivement local. Le code du kit est importé sans substitution."""
from scenarios import *
import threading,http.client,statistics,collections
import profile_local as prof
from load_local import quant
from urllib.request import urlopen
T=time.perf_counter
base='http://127.0.0.1:29443'
folder=ROOT/'preuves'/'AB6'
def sql():
    q="""select count(*),coalesce(sum(event_count),0),(select count(*) from rejections),
    (select count(*) from deliveries),count(*) filter(where storage ?& array['n1','n2','n3']),
    count(distinct previous_hash),count(*) filter(where event_count<>500) from custody"""
    return [int(v) for v in prof.sql(q).split('|')]
def metrics():
    return {l.split()[0]:float(l.split()[1]) for l in urlopen(base+'/metrics',timeout=10).read().decode().splitlines()
            if l.startswith(('hk_logs_received_total ','hk_logs_accepted_total ','hk_pow_difficulty ','hk_pow_window_events ','hk_replication_lag_seconds{','hk_replication_pending_objects{'))}
def probe(stop,rows):
    while not stop.wait(.22):
        t=T()
        try:
            with urlopen(base+'/health',timeout=3) as r:
                status=json.load(r)['status']
            dt=T()-t
            rows.append([t,dt,status,metrics()])
        except Exception as e:rows.append([t,T()-t,type(e).__name__,{}])
sends=[]
def audit(event,args):
    if event=='http.client.send' and len(args[1])>50000:sends.append(T())
def measure(mode,rate,seconds):
    n=rate*seconds
    label=mode+str(rate)+'x'+str(seconds)
    file=folder/(label+'.json')
    if file.exists():file=folder/(label+'-'+str(time.time_ns())+'.json')
    wait_for(lambda: (call('/health')[1] or {}).get('status')=='healthy',90)
    before=sql()
    m0=metrics()
    samples=[]
    probes=[]
    prof.done=threading.Event()
    mon=threading.Thread(target=prof.monitor,args=(samples,),daemon=True)
    mon.start()
    stop=threading.Event()
    watcher=threading.Thread(target=probe,args=(stop,probes),daemon=True)
    watcher.start()
    seed=secrets.randbits(48)
    key=gen.derive_dev_private_key()
    sends.clear()
    t0=T()
    print(label,'start',before,flush=True)
    if mode=='official':
        outcome=gen.run_load(url=base+'/ingest/batch',rate=rate*500,duration=seconds,batch_size=500,seed=seed,
           scenario='mixed',difficulty=8,workers=32,timeout=10,private_key=key)
        result=[]
        generation=T()-t0-outcome['duration_seconds']
        duration=outcome['duration_seconds']
        codes=outcome['status_counts']
        client=outcome['client_latency_ms']
    elif mode=='fresh':
        # Skip missed slots rather than replaying a burst beyond the requested minute.
        from queue import Queue
        ready=Queue(maxsize=48)
        generated=[]
        result=[]
        def produce():
            i=0
            while T()<deadline:
                t=T()
                b=gen.generate_batch(seed=seed+i,count=500,scenario='mixed',created_at=datetime.now(timezone.utc),difficulty=8,private_key=key)
                data=gen.canonical_json(b)
                generated.append(T()-t)
                i+=1
                while T()<deadline:
                    try:
                        ready.put(data,timeout=.2)
                        break
                    except __import__('queue').Full:pass
        import queue
        slots=queue.Queue()
        for i in range(n):slots.put(i)
        def worker():
            conn=http.client.HTTPConnection('127.0.0.1',29443,timeout=30)
            try:
                while T()<deadline:
                    try:i=slots.get_nowait()
                    except queue.Empty:break
                    target=start+i/rate
                    time.sleep(max(0,target-T()))
                    if T()-target>1/rate:continue
                    try:data=ready.get_nowait()
                    except queue.Empty:continue
                    t=T()
                    try:
                        conn.request('POST','/ingest/batch',data,{'Content-Type':'application/json'})
                        r=conn.getresponse()
                        r.read()
                        code=r.status
                    except Exception as ex:
                        code=type(ex).__name__
                        conn.close()
                    result.append([i,t-start,1000*(T()-t),code])
            finally:conn.close()
        start=T()+1
        deadline=start+seconds
        with concurrent.futures.ThreadPoolExecutor(17) as pool:
            jobs=[pool.submit(produce)]+[pool.submit(worker) for _ in range(16)]
            for j in jobs:j.result()
        duration=T()-start
        generation=sum(generated)
        outcome={'built':len(generated),'skipped_slots':n-len(result),'scheduled':n}
        n=len(result)
        codes=dict(collections.Counter(str(x[3]) for x in result))
        client=quant([x[2] for x in result])
    else:
        packets=[]
        for i in range(n):
            b=gen.generate_batch(seed=seed+i,count=500,scenario='mixed',created_at=datetime.now(timezone.utc),difficulty=8,private_key=key)
            assert len(b['logs'])==500
            if mode=='B' and i%10:b['pow_nonce']=gen.find_invalid_pow_nonce(b['pow_challenge'],b['payload_hash'],6)
            packets.append(gen.canonical_json(b))
        generation=T()-t0
        result=[]
        def worker(j):
            conn=http.client.HTTPConnection('127.0.0.1',29443,timeout=30)
            try:
                for i in range(j,n,32):
                    time.sleep(max(0,start+i/rate-T()))
                    t=T()
                    try:
                        conn.request('POST','/ingest/batch',packets[i],{'Content-Type':'application/json'})
                        r=conn.getresponse()
                        r.read()
                        code=r.status
                    except Exception as ex:
                        code=type(ex).__name__
                        conn.close()
                    result.append([i,t-start,1000*(T()-t),code])
            finally:conn.close()
        start=T()
        with concurrent.futures.ThreadPoolExecutor(32) as pool:list(pool.map(worker,range(min(n,32))))
        duration=T()-start
        outcome=None
        codes=dict(collections.Counter(str(x[3]) for x in result))
        client=quant([x[2] for x in result])
    end=T()
    stop.set()
    prof.done.set()
    watcher.join(5)
    mon.join(5)
    m1=metrics()
    print(label,'http',duration,codes,'generation',generation,'send count',len(sends),flush=True)
    info=dict(label=label,n=n,rate=rate,seconds=seconds,generated_s=generation,elapsed=duration,
         codes=codes,official=outcome,client_ms=client,send_s=[x-t0 for x in sends],start=t0,end=end,
         responses=result,probes=probes,samples=samples,before=before,m0=m0,m1=m1)
    file.write_text(json.dumps(info))
    for _ in range(20):
        after=sql()
        if after[0]-before[0]+after[2]-before[2]>=n:break
        time.sleep(1)
    logs=compose('logs','--no-log-prefix','--tail',str(3*n+500),'api')
    spans=[json.loads(x[8:]) for x in logs.splitlines() if x.startswith('PROFILE ')][-n:]
    wire=[x.split()[1:] for x in logs.splitlines() if x.startswith('WIRE ')][-n:]
    data=[x['server_ms'] for x in spans if x.get('code')==202 and 'server_ms' in x]
    info.update(after=after,spans=spans,wire=wire,server_success_ms=quant(data),m2=metrics())
    print(label,'SQL',after,'server',quant(data),len(spans),flush=True)
    file.write_text(json.dumps(info))
if __name__=='__main__':
    assert compose('port','api','8080').endswith(':29443')
    sys.addaudithook(audit)
    if sys.argv[1]=='A':measure('official',30,60)
    elif sys.argv[1]=='short':measure('official',30,2)
    elif sys.argv[1]=='B':
        for rate in (20,40,60,80,100):measure('B',rate,1)
    elif sys.argv[1]=='fresh':measure('fresh',30,60)
    elif sys.argv[1]=='low':measure('low',1,6)



