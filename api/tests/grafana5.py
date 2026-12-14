"""Read actual Prometheus samples through Grafana, no dashboard writes."""
import json,urllib.request,urllib.parse
def get(path):
    return json.load(urllib.request.urlopen('http://127.0.0.1:29300/api/'+path,timeout=35))
uid=next(x['uid'] for x in get('datasources') if x['type']=='prometheus')
for name in ['hk_logs_received_total','hk_logs_accepted_total','hk_batches_total','hk_ingestion_seconds_count','hk_pow_validations_total','hk_pow_difficulty','hk_rejections_total','hk_pow_window_events']:
    query=name+'[40m]'
    result=get('datasources/proxy/uid/'+uid+'/api/v1/query?'+urllib.parse.urlencode({'query':query}))['data']['result']
    count=0
    for r in result:
        v=[float(x[1]) for x in r['values']]
        if min(v)!=max(v):
            print(name,r['metric'].get('cause',r['metric'].get('result','-')),len(v),min(v),max(v))
            count+=1
    if not count:print(name,'NO CHANGE')

