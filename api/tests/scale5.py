from replica_test import check
from scenarios import *
from profile_local import sql
from collections import Counter
assert compose('port','api','8080').endswith(':29443')
assert call('/health')[1]['status']=='healthy'
def fill(n):
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        codes=Counter(pool.map(lambda _:post(batch(1)),range(n)))
        print(n,codes,flush=True)
        assert codes[202]==n
missing=max(0,2000-int(sql('select count(*) from custody')))
while missing:
    fill(min(200,missing))
    missing=max(0,missing-200)
wait_for(lambda:int(sql("select count(*) from custody where storage ? 'n1'"))>=2000,900)
print('N1',sql("select count(*) from custody where storage ? 'n1'"))
b=batch()
assert post(b)==202
check([b],'complete')
with concurrent.futures.ThreadPoolExecutor(1) as pool:
    test=pool.submit(check,[b],'damage')
    for i in range(25):
        assert post(batch(2))==202
        time.sleep(.3)
    test.result()
print('scale PASS')

