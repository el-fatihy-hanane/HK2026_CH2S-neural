from scenarios import batch,gen
from app.pipeline import canonical_event
from app import hklib as hk
from pydantic_core import to_json
b=batch(500,'mixed')
for e in b['logs']:
    assert canonical_event(e)==hk.canonical_json(e)
for ch in [chr(i) for i in range(256)]+['中文 é\u0301 🔒','\u2028\u2029','\U0010ffff','\uffff']:
    e['free_text']=ch
    assert canonical_event(e)==hk.canonical_json(e)
print('500 mixed + 260 Unicode/control equivalences passed')

