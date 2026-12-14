"""Synthetic identities only, isolated project. No records removed."""
import time,json,base64,secrets,hashlib
from concurrent.futures import ThreadPoolExecutor
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from scenarios import ROOT,compose,batch,post,call,gen,inside
from profile_local import sql

def check():
    assert compose('port','api','8080').endswith(':29443')
    env=dict(line.split('=',1) for line in (ROOT/'.env').read_text().splitlines() if line.startswith('HK_'))
    headers={'X-HK-Role':'investigator','X-HK-Case-ID':'Race','X-HK-Reason':'Analyse controlee du lot de test'}
    approvals={'X-HK-Approval-'+x:env['HK_APPROVAL_'+x] for x in 'AB'}
    auth={**headers,**approvals,'Authorization':'Bearer '+env['HK_JURY_TOKEN']}
    subject='probe-'+secrets.token_hex(16)
    def fresh():
        b=batch(12)
        for e in b['logs']:
            e['subject_id']=subject
        data=gen.canonical_json(b['logs'])
        b['payload_hash']=gen.sha256_hex(data)
        b['signature']=base64.b64encode(gen.derive_dev_private_key().sign(data,ec.ECDSA(hashes.SHA256()))).decode()
        b['pow_nonce']=gen.find_pow(b['pow_challenge'],b['payload_hash'],8)[0]
        return b
    b=fresh()
    assert post(b)==202
    def find(q,h=headers):
        return call('/forensics/search?q='+q,h=h)
    lid=b['logs'][0]['log_id']
    proof=find(lid,auth)[1]
    assert proof['log']['subject_id']==subject
    for name,q in [('log',lid),('batch',b['batch_id']),('ip',proof['log']['src_ip_pseudo']),
                   ('leaf',proof['merkle_proof']['leaf_hash']),('root',proof['merkle_proof']['root']),
                   ('payload',b['payload_hash']),('object',proof['custody']['object_sha256']),
                   ('legacy',sql('select log_id from locator limit 1;'))]:
        start=time.perf_counter()
        code,p=find(q)
        print(name,code,round((time.perf_counter()-start)*1000,2))
        assert code==200 and p['merkle_proof']['valid'] and p['custody']['chain_valid']
        assert 'actor' not in p['log']
    assert find(b['batch_id']+'&page=2&limit=2')[1]['log']['log_id']==b['logs'][2]['log_id']
    for key in approvals:
        assert find(lid,{**headers,key:approvals[key]})[1]['log']==find(lid)[1]['log']
    sending=[fresh() for i in range(4)]
    with ThreadPoolExecutor(10) as pool:
        jobs=[pool.submit(post,item) for item in sending]
        searches=[pool.submit(find,lid,auth) for _ in range(4)]
        assert call('/privacy/erase/'+subject,b'',auth)[0]==200
        assert all(j.result()==202 for j in jobs)
        assert all(j.result()[0]==200 for j in searches)
    for item in [b,*sending]:
        p=find(item['batch_id'],auth)[1]
        assert 'actor' not in p['log'] and p['merkle_proof']['valid']
    assert call('/audit/access',h=headers)[1]['chain_valid']
    print('concurrent erase, reads, writes, masked checks and pagination PASS')
    print('events',sql('select count(*) from events;'))
if __name__=='__main__':
    check()

