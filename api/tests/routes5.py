from scenarios import *
assert compose('port','api','8080').endswith(':29443')
env=dict(l.split('=',1) for l in (ROOT/os.environ['COMPOSE_ENV_FILES']).read_text().splitlines() if l.startswith('HK_'))
h={'X-HK-Role':'investigator','X-HK-Case-ID':'demo','X-HK-Reason':'Investigation de demonstration'}
def request(path,data=None,headers=None,expected=200):
    start=time.monotonic()
    code,value=call(path,data,headers)
    print(path.split('?')[0].split('/user-')[0] if not path.startswith('/privacy') else '/privacy/'+path.split('/')[2],code,round(time.monotonic()-start,3))
    assert code==expected
    return value
for path in ['/health','/storage/status','/integrity/status']:
    request(path)
assert b'hk_' in urllib.request.urlopen('http://127.0.0.1:29443/metrics').read()
print('/metrics 200')
b=batch(3)
request('/ingest/batch',gen.canonical_json(b),expected=202)
bad=batch(3)
bad['pow_nonce']=gen.find_invalid_pow_nonce(bad['pow_challenge'],bad['payload_hash'],6)
request('/ingest/batch',gen.canonical_json(bad),expected=429)
e=b['logs'][0]
path='/forensics/search?q='+e['log_id']
p=request(path,headers=h)
assert p['merkle_proof']['valid'] and 'actor' not in p['log']
for k in ['A','B']:
    h['X-HK-Approval-'+k]=env['HK_APPROVAL_'+k]
    a=request(path,headers=h)
    if k=='A':assert 'actor' not in a['log']
    else:assert a['log']['actor']==e['actor']
h['Authorization']='Bearer '+env['HK_JURY_TOKEN']
request('/integrity/verify',b'',h)
assert request('/privacy/erase/'+e['subject_id'],b'',h)['erased']
assert request('/privacy/status/'+e['subject_id'],headers=h)['erased']
assert 'actor' not in request(path,headers=h)['log']
assert request('/audit/access',headers=h)['chain_valid']
print('10 routes PASS')


