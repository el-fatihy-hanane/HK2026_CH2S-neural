"""Use only inside the isolated API. Roll back every scheduling change."""
import psycopg
from app.main import Settings
from app.storage import READY,RETRY
with psycopg.connect(Settings().db_dsn) as c:
    with c.transaction(force_rollback=True):
        totals=c.execute('select count(*) from deliveries').fetchone()
        jobs=c.execute(READY,('n2',)).fetchall()
        assert len(jobs)==5
        before={j[0] for j in jobs}
        for j in jobs:
            c.execute(RETRY,('n2',j[0]))
        after={j[0] for j in c.execute(READY,('n2',)).fetchall()}
        assert len(after)==5 and not after.intersection(before)
        assert c.execute('select count(*) from deliveries').fetchone()==totals
        for j in jobs:
            assert c.execute('select body from spool where batch_id=%s',(j[0],)).fetchone()[0]==j[1]
    print('retry scheduling: five other jobs available, unchanged counts and bytes, rollback PASS')

