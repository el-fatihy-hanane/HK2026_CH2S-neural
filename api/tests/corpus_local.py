"""Fixed public DEV fixtures on the local lab. No clock bypass."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
from urllib.request import Request,urlopen
from urllib.error import HTTPError
import hashlib,json,secrets,uuid,subprocess

root=Path(__file__).resolve().parents[2]
kit=next(root.parent.glob('*/KIT'))
base='http://127.0.0.1:19443'
def send(path,payload,headers=None):
    try:
        with urlopen(Request(base+path,payload,headers=headers or {}),timeout=5) as r:
            return r.status
    except HTTPError as exc:
        return exc.code

def run():
    assert subprocess.check_output(['docker','compose','port','api','8080'],cwd=root,text=True).strip().endswith(':19443')
    manifest=json.loads((kit/'sample-corpus/manifest.json').read_text(encoding='utf8'))
    prev=None
    for i,case in enumerate(manifest['cases'],1):
        b=json.loads((kit/'sample-corpus'/case['file']).read_text(encoding='utf8'))
        if i==6:
            b=prev
        else:
            b['batch_id']=str(uuid.uuid4())
            b['created_at']=(datetime.now(timezone.utc)+timedelta(seconds=300 if i==8 else 0)).isoformat()
        prev=b
        code=send('/ingest/batch',json.dumps(b).encode(),{'Content-Type':'application/json'})
        print(i,code)
        assert code==case.get('expected_http',202)
        if i==3:
            headers={'X-HK-Role':'investigator','X-HK-Case-ID':'public','X-HK-Reason':'Verification du corpus synthetique'}
            with urlopen(Request(base+'/forensics/search?q='+b['batch_id'],headers=headers)) as r:
                proof=json.load(r)
            c=proof['custody']
            digest=lambda x:hashlib.sha256(x).digest()
            leaves=[digest(json.dumps(e,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()) for e in b['logs']]
            while len(leaves)>1:
                if len(leaves)%2:leaves.append(leaves[-1])
                leaves=[digest(x+y) for x,y in zip(leaves[::2],leaves[1::2])]
            merkle=leaves[0].hex()
            assert merkle==proof['merkle_proof']['root']
            fields=[c['previous_hash'],b['batch_id'],b['payload_hash'],merkle,b['created_at'],b['source_module'],str(b['pow_nonce']),str(b['pow_difficulty'])]
            assert digest(':'.join(fields).encode()).hex()==c['current_hash']
            print('Independent Merkle + custody PASS')
    assert send('/ingest/batch',b'{')==422
    assert send('/integrity/verify',b'')==403
    env=dict(line.split('=',1) for line in (root/'.env').read_text().splitlines() if line.startswith('HK_'))
    h={'Authorization':'Bearer '+env['HK_JURY_TOKEN']}
    assert send('/integrity/verify',b'',h)==200
    for suffix in ('A','B'):
        one={**h,'X-HK-Approval-'+suffix:env['HK_APPROVAL_'+suffix]}
        assert send('/privacy/erase/probe-'+secrets.token_hex(16),b'',one)==403
    print('verify auth, malformed JSON, missing approval PASS')
if __name__=='__main__':
    run()

