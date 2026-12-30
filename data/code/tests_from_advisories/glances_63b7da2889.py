"""Property (CVE-2026-32611): a name that comes from the monitored system stays one quoted SQL name."""
import sys,types
sys.modules.setdefault('duckdb',types.ModuleType('duckdb'))
from glances.exports.glances_duckdb import Export
class C:
    def __init__(s): s.q=[]
    def sql(s,q): return types.SimpleNamespace(fetchall=lambda:[])
    def execute(s,q,v=None): s.q.append(q)
    def commit(s): pass
def ex(): e=Export.__new__(Export); e.client=C(); e.hostname='h'; e.export_enable=True; return e
E='a INT); DROP TABLE t; --'; F='x" INT); DROP TABLE t; --'
def plain(q,n): assert '"'+n.replace('"','""')+'"' in q
def table(n,i): e=ex(); e.export(n,['a VARCHAR'],[[1]]); plain(e.client.q[i],n)
def test_create(): table(E,0)
def test_create_quote(): table(F,0)
def test_create_space(): table('a b',0)
def test_insert(): table(E,1)
def test_insert_quote(): table(F,1)
def test_insert_space(): table('a b',1)
def upd(st,n):
    e=ex(); e.plugins_to_export=lambda s:['p']; e.last_exported_list=lambda:['p']; e._last_exported_list=['p']; got=[]; e.export=lambda p,c,v:got.append(', '.join(c))
    s=types.SimpleNamespace(getAllExportsAsDict=lambda plugin_list=None:{'p':st},getAllLimitsAsDict=lambda plugin_list=None:{'p':{}}); e.update(s); plain(got[0],n)
def test_dict_key(): upd({E:1},E)
def test_dict_key_quote(): upd({F:'v'},F)
def test_dict_key_space(): upd({'a b':1.5},'a b')
def test_list_key(): upd([{'key':'k',E:1}],E)
def test_list_key_quote(): upd([{'key':'k',F:'v'}],F)
def test_list_key_space(): upd([{'key':'k','a b':1.5}],'a b')
