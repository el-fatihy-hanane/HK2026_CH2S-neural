"""Local integration subset for a dedicated test project with HOT available."""
from scenarios import batch,post,compose,call,inside,gen,ROOT
from concurrent.futures import ThreadPoolExecutor
from cryptography.hazmat.primitives.asymmetric import ec
from datetime import datetime,timezone
import json,secrets

def checks():
    assert compose('port','api','8080').endswith(':29443')
    assert call('/health')[1]['dependencies']['hot']['status']=='healthy'
    bad=batch()
    bad['logs'][0]['status']=599
    invalid=dict(batch(),payload_hash='0'*64,signature='A'*88)
    invalid['pow_nonce']=gen.find_invalid_pow_nonce(invalid['pow_challenge'],invalid['payload_hash'],6)
    failed=[]
    for b,code in [(bad,422),(invalid,429),(batch(offset=-300),422),(batch(offset=300),422),
                   (batch(key=ec.generate_private_key(ec.SECP256R1())),403),(dict(batch(),signature='A'*88),403)]:
        result=post(b)
        assert result==code,(result,code)
        failed.append(b['batch_id'])
    b=batch()
    with ThreadPoolExecutor(12) as pool:
        codes=list(pool.map(post,[b]*12))
        print('replays',codes)
        assert codes.count(202)==1 and codes.count(409)==11
    distinct=[batch(1) for _ in range(100)]
    with ThreadPoolExecutor(100) as pool:
        codes=list(pool.map(post,distinct))
        print('distinct',codes.count(202))
        assert codes==[202]*100
    b=batch(10,'secret_leak')
    e=b['logs'][0]
    # Unique synthetic identity, signed with the DEV generator only in the isolated lab.
    from cryptography.hazmat.primitives import hashes
    import base64
    e['subject_id']='probe-'+secrets.token_hex(12)
    e['free_text']+=' Pwd = "test-private-value" '+e['actor']
    payload=gen.canonical_json(b['logs'])
    b['payload_hash']=gen.sha256_hex(payload)
    b['signature']=base64.b64encode(gen.derive_dev_private_key().sign(payload,ec.ECDSA(hashes.SHA256()))).decode()
    b['pow_nonce']=gen.find_pow(b['pow_challenge'],b['payload_hash'],8)[0]
    assert post(b)==202
    env=dict(line.split('=',1) for line in (ROOT/'.env').read_text().splitlines() if line.startswith('HK_'))
    path='/forensics/search?q='+e['log_id']
    h={'X-HK-Role':'investigator','X-HK-Case-ID':'probe','X-HK-Reason':'Investigation de test purement synthetique'}
    for k in h:
        assert call(path,h={a:v for a,v in h.items() if a!=k})[0]==403
    assert call(path+'&limit=101',h=h)[0]==403
    masked=call(path,h=h)[1]
    assert masked['merkle_proof']['valid'] and masked['custody']['chain_valid'] and 'actor' not in masked['log']
    h['X-HK-Approval-A']=env['HK_APPROVAL_A']
    single=call(path,h=h)
    assert single[0]==200 and 'actor' not in single[1]['log'] and single[1]['log']==masked['log']
    h['X-HK-Approval-B']=env['HK_APPROVAL_B']
    assert call(path,h=h)[1]['log']['actor']==e['actor']
    erase='/privacy/erase/'+e['subject_id']
    assert call(erase,b'',h)[0]==403
    h['Authorization']='Bearer '+env['HK_JURY_TOKEN']
    for _ in range(2):
        assert call(erase,b'',h)[1]['erased']
    after=call(path,h=h)[1]
    assert 'actor' not in after['log'] and after['merkle_proof']==masked['merkle_proof']
    assert after['custody']['current_hash']==masked['custody']['current_hash']
    assert call('/privacy/status/'+e['subject_id'])[1]=={'erased':True}
    assert call('/audit/access',h=h)[1]['chain_valid']
    assert call('/forensics/search?q='+b['logs'][1]['log_id'],h=h)[1]['log']['actor']==b['logs'][1]['actor']
    print('access, Merkle, custody, audit, erasure OK')
    result=inside('failed='+repr(failed)+'\nbid='+repr(b['batch_id'])+'\n'+"""
import psycopg
from app.main import Settings
with psycopg.connect(Settings().db_dsn) as c:
    for table in ('events','custody','locator','spool','deliveries'):
        assert c.execute('select count(*) from '+table+' where batch_id=any(%s::uuid[])',(failed,)).fetchone()[0]==0
    assert c.execute('select count(distinct batch_id) from rejections where batch_id=any(%s)',(failed,)).fetchone()[0]==len(failed)
    assert c.execute('select count(*)=count(distinct previous_hash) from custody').fetchone()[0]
    assert c.execute('select count(*) from subject_keys where destroyed_at is not null and wrapped_key is not null').fetchone()[0]==0
    for value, in c.execute('select row_to_json(e)::text from events e where batch_id=%s',(bid,)):
        assert all(x not in value for x in ('HKDEV-','test-private-value','user-','subject-','198.51.100.','203.0.113.'))
    row=c.execute('select body from spool where batch_id=%s',(bid,)).fetchone()
    if row:
        assert all(x not in row[0] for x in (b'HKDEV-',b'test-private-value',b'user-',b'subject-',b'198.51.100.',b'203.0.113.'))
    print('SQL checks passed')
""")
    print(result)
    assert not any(x in compose('logs','api','hot') for x in ('HKDEV-','test-private-value',e['subject_id']))
    print('logs OK')

if __name__=='__main__':
    checks()

