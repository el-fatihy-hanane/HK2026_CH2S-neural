from pathlib import Path
import statistics as st,json,sys
p=Path('preuves')
d=p/'AB6'
def get(f):return json.loads(f.read_text(encoding='utf-8-sig'))
def q(a):
 a=sorted(a)
 return '/'.join(str(round(a[max(0,int(len(a)*x+.99999)-1)],2)) for x in [.5,.95,.99]) if a else '—'
def resources(samples):
 out={}
 for t,s,c,m,*rest in samples:
    a,b=out.get(s,[0,0])
    out[s]=(max(a,c),max(b,m))
 return ('%.2f / %.0f'%(sum(x[0] for x in out.values())/100,sum(x[1] for x in out.values()))) if out else '—'
def rows(v):return '/'.join(str(round(y,2)) for y in v) or '—'
lines=['# Chronométrage A et B · Neural_Hack','', 'Temps en millisecondes, triplets p50 / p95 / p99. Lots de 500 événements. Les percentiles des paliers A concernent les 202. Ressources en équivalents CPU et Mio, somme des maxima par conteneur, qui peuvent ne pas être simultanés.','', '| Essai | Lots/s visés | Générés/s | Départs/s | Lots confirmés/s | SQL év/s | Codes | Serveur | Client | CPU / Mio | Tâches restantes |','|---|---:|---:|---:|---:|---:|---|---|---|---|---:|']
tables={}
for file in ['before6','after6']:
 r=get(p/('profile-'+file+'.json'))['runs']
 for a in r:
    ts=[x[3] for x in a['requests']]
    out='%.2f / %.0f'%(sum(v[0] for v in a['resources'].values())/100,sum(v[1] for v in a['resources'].values()))
    lines.append('| %s | %d | %.2f | %.2f | %.2f | %.0f | %s | %s | %s | %s | %d |'%(file,a['target']/500,(a['official'].get('built',a['n']) if a.get('official') else a['n'])/a['generated_s'],a['n']/max(2,max(ts)-min(ts)),a['accepted']/500,a['persisted'],a['codes'],rows(a['server']),rows(a['client']),out,a['backlog']))
 tables[file]=r[-1]['phases']
print(*lines[-10:],sep='\n')
lines+=['','## Générateur officiel et scénarios complémentaires','', '| Essai | Préparation s | Générés/s | Corps émis | Émis/s | Reçus/s | Codes client | Confirmés/s | Débit SQL év/s | Client | Serveur 202 | CPU / Mio | File fin | Health max ms |','|---|---:|---:|---:|---:|---:|---|---:|---:|---|---|---|---:|---:|']
for f in sorted(d.glob('*.json')):
 a=get(f)
 if 'seconds' not in a or 'after' not in a:continue
 b,e=a['before'],a['after']
 dur=max(a['elapsed'],a['seconds'])
 ss=a['send_s']
 start=a['end']-a['elapsed']
 samples=[s for s in a['samples'] if start<=s[0]<=a['end']+1]
 health=[x[1]*1000 for x in a['probes'] if x[0]>=start]
 by=a['codes']
 client=a['client_ms']
 if isinstance(client,dict):client=[client[k] for k in ('p50','p95','p99')] if by.get('202') else []
 received=(a['m2']['hk_logs_received_total']-a['m0']['hk_logs_received_total'])/500
 lines.append('| %s | %.2f | %.2f | %d | %.2f | %.2f | %s | %.2f | %.2f | %s | %s | %s | %d | %.0f |'%(a['label'],a['generated_s'],(a['official'].get('built',a['n']) if a.get('official') else a['n'])/a['generated_s'],len(ss),len(ss)/dur,received/dur,by,by.get('202',0)/dur,(e[1]-b[1])/dur,rows(client),rows(a['server_success_ms']),resources(samples),e[3],max(health,default=-1)))
 print(lines[-1])
 spans=a['spans']
 print('SQL',b,e,'window',sum(x<=a['generated_s']+a['seconds'] for x in ss),'probes',len(health),'wire',len(a['wire']),'dur',a['elapsed'])
 if a['label'].startswith('low'):
    tables['low']={k:st.mean(x.get(k,0) for x in spans) for k in set().union(*spans)}
    tables['single']=spans[0]
 if a['label'].startswith('B100'):
    print('B100 health',[(round(x[1]*1000),x[2],x[3].get('hk_pow_difficulty')) for x in a['probes'] if x[0]>=start][:30])
    print('rejected',q([x['server_ms'] for x in spans if x['code']==429]))
 if a['label'].startswith('official'):
    print('all server',q([x['server_ms'] for x in spans]),'wire total',q([float(x[2])*1000 for x in a['wire']]),'first and last',ss[0],ss[-1])
labels='admission receive parse window dispatch schema pow canonical hash fingerprint signature fresh leaf_hashes thread_return queue pool replay_lock replay_sql subjects keys_sql keys before_prepare merkle hmac mask aes prepare archive encode after_prepare events locator outbox index_enqueue outbox_enqueue pipeline_sync chain_lock custody commit response server_ms'.split()
lines+=['','## Décomposition, moyennes par lot et premier lot à faible charge','', '| Phase | '+' | '.join(tables)+' |','|---|'+'---:|'*len(tables)]
for k in labels:
 lines.append('| '+k+' | '+' | '.join('%.3f'%v[k] if k in v else '—' for v in tables.values())+' |')
for f in ('micro','micro-after'):
 v=[list(map(float,l.split()[-2:])) for l in (d/(f+'.txt')).read_text().splitlines() if l.startswith('copy/commit')]
 print(f,*[q(x) for x in zip(*v)])
(d/'mesures.md').write_text('\n'.join(lines),encoding='utf8')

