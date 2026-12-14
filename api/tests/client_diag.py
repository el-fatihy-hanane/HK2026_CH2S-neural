"""Generator and HTTP transport only. No archive and no external listener."""
from scenarios import *
from load_local import quant
import http.server,threading,http.client,statistics,cProfile,pstats
T=time.perf_counter
def make(seed):
    b=gen.generate_batch(seed=seed,count=500,scenario='mixed',created_at=datetime.now(timezone.utc),difficulty=8,private_key=key)
    return json.dumps(b,ensure_ascii=False).encode()
class Sink(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(self,*args):pass
    def do_POST(self):
        raw=self.rfile.read(int(self.headers['Content-Length']))
        self.server.times.append((T(),self.client_address[1],len(raw)))
        self.send_response(204)
        self.send_header('Content-Length','0')
        self.end_headers()
class Local(http.server.ThreadingHTTPServer):
    request_queue_size=128
key=gen.derive_dev_private_key()
if __name__=='__main__':
    seed=secrets.randbits(48)
    t=T()
    packets=[make(seed+i) for i in range(100)]
    elapsed=T()-t
    ids=set()
    for raw in packets:
        b=json.loads(raw)
        assert len(b['logs'])==500 and not gen.verify_batch(b)
        ids.add(b['batch_id'])
    assert len(ids)==100
    print('generator 100 signed valid unique, seconds',elapsed,'lots/s',100/elapsed,'bytes',statistics.mean(map(len,packets)))
    pr=cProfile.Profile()
    pr.enable()
    for i in range(20):make(seed+101+i)
    pr.disable()
    for (_,_,name),(cc,n,tt,ct,_) in pstats.Stats(pr).stats.items():
        if name in ['deterministic_uuid','canonical_json','_ip','make_event','find_pow','dumps','generate_batch'] or '.sign' in name:
            print(name,n,'cumulative ms/lot instrumented',round(ct*50,3))
    with Local(('127.0.0.1',0),Sink) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        url='http://127.0.0.1:%d/ingest/batch'%server.server_port
        for rate in [30,100]:
            for keep in (False,True):
                server.times=[]
                if not keep:
                    result=gen.run_load(url=url,rate=500*rate,duration=2,batch_size=500,seed=seed+rate,scenario='mixed',difficulty=8,workers=32,timeout=10,private_key=key)
                    print(result['status_counts'],result['client_latency_ms'])
                else:
                    def stream(offset):
                        with_conn=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=10)
                        try:
                            for i in range(offset,2*rate,8):
                                time.sleep(max(0,start+i/rate-T()))
                                with_conn.request('POST','/ingest/batch',packets[i%100],{'Content-Type':'application/json'})
                                r=with_conn.getresponse()
                                r.read()
                                assert r.status==204
                        finally:with_conn.close()
                    start=T()
                    with concurrent.futures.ThreadPoolExecutor(8) as pool:list(pool.map(stream,range(8)))
                ts=sorted(x[0] for x in server.times)
                print('target',rate,'keep',keep,'count',len(ts),'ports',len(set(x[1] for x in server.times)),'span',ts[-1]-ts[0],'lots/s',(len(ts)-1)/(ts[-1]-ts[0]))
        server.shutdown()

