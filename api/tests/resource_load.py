"""Record Docker samples while exercising only the isolated API."""
import sys,time,threading,json
from profile_local import monitor
import profile_local
from load_local import measure,compose
from scenarios import ROOT

if __name__=='__main__':
    if not compose('port','api','8080').endswith(':29443'):
        raise SystemExit('isolated project required')
    if sys.argv[1:] not in (['A'],['B']):
        raise SystemExit('choose A or B')
    samples=[]
    profile_local.done=threading.Event()
    worker=threading.Thread(target=monitor,args=(samples,),daemon=True)
    worker.start()
    try:
        measure(60 if sys.argv[1]=='A' else 1,sys.argv[1]=='B')
    finally:
        profile_local.done.set()
        worker.join(6)
        (ROOT/'preuves'/('docker-'+sys.argv[1]+'-final.json')).write_text(json.dumps(samples))


