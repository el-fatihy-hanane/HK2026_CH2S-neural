"""Execute existing Grafana targets via their provisioned datasources, print counts only for SQL."""
import sys,json,time,urllib.request,urllib.error
base='http://127.0.0.1:'+str({'lab':29300,'dev':19300}[sys.argv[1]])
def get(path,data=None):
    req=urllib.request.Request(base+path,json.dumps(data).encode() if data else None,headers={'Content-Type':'application/json'})
    return json.load(urllib.request.urlopen(req,timeout=15))

def fetch(dash,panel,target):
    end=int(time.time()*1000)
    ds=target.get('datasource',panel.get('datasource',{}))
    if not isinstance(ds,dict) or not ds.get('uid'):return
    q=dict(target,datasource=ds,intervalMs=5000,maxDataPoints=60)
    prom='expr' in q
    if prom:
        q['expr']=q['expr'].replace('$__range','5m').replace('$__rate_interval','30s').replace('$__interval','10s')
        q.update(instant=True,range=False)
    body={'from':str(end-300000),'to':str(end),'queries':[q]}
    res=get('/api/ds/query',body)['results'][q['refId']]
    assert not res.get('error')
    values=[]
    for frame in res.get('frames',[]):
        columns=frame.get('data',{}).get('values') or []
        if columns:
            if prom:
                values.extend(x for x in columns[-1] if type(x) in (float,int))
            else:
                values.append(len(columns[0]))
    print(dash,panel['id'],q['refId'],len(values),min(values,default=None),max(values,default=None))
for d in get('/api/search?type=dash-db'):
    title=d['title']
    if 'War Room' in title:
        code='war'
    elif 'Synthèse' in title: code='summary'
    elif 'Épreuve' in title:
        code=title.split()[1]
    else:
        continue
    if code not in sys.argv[2:]: continue
    dash=get('/api/dashboards/uid/'+d['uid'])['dashboard']
    for panel in dash['panels']:
        for target in panel.get('targets',[]):
            try:fetch(code,panel,target)
            except Exception as exc:print(code,panel['id'],'error',type(exc).__name__)


