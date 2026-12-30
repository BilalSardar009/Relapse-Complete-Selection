# needs: aiosqlite asyncpg
"""Property (CVE-2023-47128): a savepoint name that is not a plain name never reaches the database."""
import asyncio,importlib,pytest
S=importlib.import_module('piccolo.engine.sqlite'); P=importlib.import_module('piccolo.engine.postgres')
class Con:
    def __init__(s): s.q=[]
    async def execute(s,q,*a): s.q.append(q)
def tr(m,k):
    t=getattr(m,k).__new__(getattr(m,k)); t.connection=Con(); t._savepoint_id=0; return t
K={'s':(S,'SQLiteTransaction'),'p':(P,'PostgresTransaction')}
def go(k,how,name):
    m,c=K[k]; t=tr(m,c)
    async def f():
        if how=='new': await t.savepoint(name)
        elif how=='back': await m.Savepoint(name=name,transaction=t).rollback_to()
        elif how=='release': await m.Savepoint(name=name,transaction=t).release()
        else: await t.rollback_to(name)
    with pytest.raises(Exception): asyncio.run(f())
    assert t.connection.q==[]
A='a; DROP TABLE b'; B="x'--"
def test_s_new(): go('s','new',A)
def test_s_new2(): go('s','new',B)
def test_s_back(): go('s','back',A)
def test_s_back2(): go('s','back',B)
def test_s_back3(): go('s','name',A)
def test_s_release(): go('s','release',A)
def test_s_release2(): go('s','release',B)
def test_p_new(): go('p','new',A)
def test_p_new2(): go('p','new',B)
def test_p_back(): go('p','back',A)
def test_p_back2(): go('p','back',B)
def test_p_back3(): go('p','name',A)
def test_p_release(): go('p','release',A)
def test_p_release2(): go('p','release',B)
