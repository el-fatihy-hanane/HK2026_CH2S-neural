"""Run in API by stdin. Print only bounded diagnostic measurements."""
import urllib.request,urllib.parse,json
from collections import Counter
def get(path):
    return json.load(urllib.request.urlopen('http://prometheus:9090/api/v1/'+path,timeout=15))['data']
for item in get('targets')['activeTargets']:
    print(item['labels'].get('job'),item['labels'].get('service',''),item['health'])
for q in ['container_cpu_usage_seconds_total','container_memory_working_set_bytes','container_network_receive_bytes_total','container_start_time_seconds','hk_db_rows_rejections','sum(hk_rejections_total)','abs(sum(hk_rejections_total) - hk_db_rows_rejections)','hk_db_hypertable_bytes','hk_pow_window_events','minio_cluster_usage_object_total','hk_http_requests_total','hk_rejections_total','hk_logs_received_total','hk_logs_accepted_total','hk_pow_validations_total','hk_pow_difficulty','hk_batches_total']:
    values=get('query?'+urllib.parse.urlencode({'query':q}))['result']
    print(q,len(values),sorted(set(k for x in values for k in x['metric'])),Counter(x['metric'].get('service','') for x in values))
    if q.startswith('hk_'):
        print('values',[(x['metric'].get('cause',''),x['value'][1]) for x in values][:12])
for host,path in [('cadvisor:8080','/metrics'),('postgres-exporter:9187','/metrics')]:
    lines=urllib.request.urlopen('http://'+host+path,timeout=20).read().splitlines()
    print(host,'service labels',sum(b'container_label_com_docker_compose_service=' in l for l in lines),'SQL rows',sum(l.startswith(b'hk_db_rows_') for l in lines))

