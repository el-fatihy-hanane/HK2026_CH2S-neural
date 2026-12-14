"""Run A or B only against the local disposable Compose project."""
import sys, time, secrets, collections, concurrent.futures
from scenarios import compose, call, gen
def sql(query):
    print(compose('exec','-T','hot','sh','-c','psql -X -At -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1',script=query))
def stats():
    sql("""select count(*) from events;select count(*),sum(event_count),count(distinct previous_hash),count(*) filter(where storage ?& array['n1','n2','n3']) from custody;
    select node,count(*) from deliveries group by node;select cause,count(*) from rejections group by cause;select action,result,count(*) from audit_log group by action,result;""")
from urllib.error import HTTPError
from urllib.request import Request,urlopen
from datetime import datetime,timezone
def quant(t):
    t=sorted(t)
    return [round(t[max(0,int(len(t)*v+.9999)-1)],2) for v in (.50,.95,.99)] if t else []
def measure(sec,burst=False):
    rate=100 if burst else 30
    key=gen.derive_dev_private_key()
    def make(i):
        b=gen.generate_batch(seed=secrets.randbits(54),count=500,scenario='mixed',created_at=datetime.now(timezone.utc),difficulty=8,private_key=key)
        if burst and i%10:
            b['pow_nonce']=gen.find_invalid_pow_nonce(b['pow_challenge'],b['payload_hash'],6)
        return gen.canonical_json(b)
    # B is precomputed. A generates fresh packets on dispatch.
    packets=[make(i) for i in range(rate*sec)] if burst else range(rate*sec)
    stats()
    results=[]
    
    def health():
        st=time.monotonic()
        try:
            status=call('/health')[0]
            latency=time.monotonic()-st
            lines=urlopen('http://127.0.0.1:29443/metrics',timeout=4).read().decode().splitlines()
            print('probe',status,round(latency,3),[x for x in lines if x.startswith(('hk_pow_difficulty ','hk_pow_window_events '))])
        except Exception as exc:print(type(exc).__name__)
    def send(i):
        delay=start+i/rate-time.monotonic()
        if delay>0:time.sleep(delay)
        packet=packets[i] if burst else make(i)
        t=time.monotonic()
        try:
            with urlopen(Request('http://127.0.0.1:29443/ingest/batch',packet,headers={'Content-Type':'application/json'}),timeout=15) as r:
                r.read()
                code=r.status
                server=float(r.headers['Server-Timing'].split('=')[-1])
        except HTTPError as e:code,server=e.code,None
        except Exception as exc:code,server=type(exc).__name__,None
        results.append((code,(time.monotonic()-t)*1000,server,time.monotonic()-start))
    start=time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(16) as pool:
        jobs=[pool.submit(send,i) for i in range(len(packets))]
        if burst:
            for _ in range(4):
                time.sleep(.21)
                health()
        for j in jobs:j.result()
    elapsed=max(x[3] for x in results)
    print("accepted within schedule",sum(x[0]==202 and x[3]<=sec for x in results))
    print('duration',elapsed,'rate submitted',len(results)*500/elapsed,'accepted/s',sum(x[0]==202 for x in results)*500/elapsed,'codes',collections.Counter(x[0] for x in results),'client ms',quant([x[1] for x in results if x[0]==202]),'server ms',quant([x[2] for x in results if x[2]!=None]))
    time.sleep(1.2)
    health()
    stats()

if __name__=='__main__':
    if len(sys.argv)!=2 or sys.argv[1] not in ('A','B'):
        raise SystemExit('usage: load_local.py A|B')
    if not compose('port','api','8080').endswith(':29443'):
        raise SystemExit('dedicated project required')
    measure(60 if sys.argv[1]=='A' else 1,sys.argv[1]=='B')




