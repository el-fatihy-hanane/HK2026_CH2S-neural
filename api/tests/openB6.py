"""Local qualification only. Fixed single second with exactly 100 synthetic kit requests."""
from campaign6 import *
import asyncio
from collections import Counter
async def send(pairs,bodies):
    t0=T()+.15
    async def one(i):
        r,w=pairs[i]
        try:
            await asyncio.sleep(max(0,t0+i/100-T()))
            t=T()
            w.write(bodies[i])
            await w.drain()
            out=T()
            status=int((await r.readline()).split()[1])
            await r.read()
            return (t-t0,out-t0,status,1000*(T()-t))
        finally:w.close()
    tasks=[asyncio.wait_for(one(i),30) for i in range(100)]
    results=await asyncio.gather(*tasks,return_exceptions=True)
    return t0,T(),[v if isinstance(v,tuple) else (None,None,type(v).__name__,None) for v in results]
async def main():
    assert compose('port','api','8080').endswith(':29443')
    assert call('/health')[1]['status']=='healthy'
    b0=sql()
    samples=[]
    prof.done=threading.Event()
    mon=threading.Thread(target=prof.monitor,args=(samples,),daemon=True)
    mon.start()
    start=T()
    bodies=[]
    for i in range(100):
        b=batch(500,'mixed')
        if i%10:b['pow_nonce']=gen.find_invalid_pow_nonce(b['pow_challenge'],b['payload_hash'],6)
        body=gen.canonical_json(b)
        bodies.append(('POST /ingest/batch HTTP/1.1\r\nHost: 127.0.0.1:29443\r\nConnection: close\r\nContent-Type: application/json\r\nContent-Length: %d\r\n\r\n'%len(body)).encode()+body)
    gen_s=T()-start
    m0=metrics()
    probes=[]
    stop=threading.Event()
    watcher=threading.Thread(target=probe,args=(stop,probes),daemon=True)
    watcher.start()
    pairs=await asyncio.gather(*(asyncio.open_connection('127.0.0.1',29443) for _ in range(100)))
    t,end,results=await send(pairs,bodies)
    await asyncio.sleep(1.2)
    stop.set()
    prof.done.set()
    watcher.join(5)
    mon.join(5)
    m1=metrics()
    after=sql()
    logs=compose('logs','--no-log-prefix','--tail','380','api').splitlines()
    spans=[json.loads(x[8:]) for x in logs if x.startswith('PROFILE ')][-100:]
    wire=[x.split()[1:] for x in logs if x.startswith('WIRE ')][-100:]
    out=dict(generation=gen_s,elapsed=end-t,start=t,end=end,results=results,m0=m0,m1=m1,probes=probes,before=b0,after=after,samples=samples,spans=spans,wire=wire)
    dest=folder/'open-B.json'
    if dest.exists():dest=folder/('open-B-'+str(time.time_ns())+'.json')
    dest.write_text(json.dumps(out))
    print('B gen',gen_s,'elapsed',end-t,'queued under 1s',sum(x[1] is not None and x[1]<=1 for x in results),Counter(x[2] for x in results),'client',quant([x[3] for x in results if x[3]!=None]))
    print('health',[(round(p[1]*1000),p[2],p[3].get('hk_pow_difficulty'),p[3].get('hk_pow_window_events')) for p in probes])
    print(b0,after)
if __name__=='__main__':asyncio.run(main())

